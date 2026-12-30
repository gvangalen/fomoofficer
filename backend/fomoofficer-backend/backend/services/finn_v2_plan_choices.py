"""One-turn, read-only plan selection. Never infer a selection from prose."""
from collections import Counter
from collections.abc import Mapping
from hashlib import sha256
import json
import unicodedata

from backend.schemas.finn_v2_evidence_schema import InventoryReadCoverage, VerifiedPlanCounts

from backend.services.finn_v2_tool_adapters.setup_market_identity import attested_saved_setup_pair


def _identity(row):
    return {key: row.get(key) for key in ("setup_id", "name", "pair", "timeframe", "market_id")}


def _key(run_id, identity):
    # Correlation only. The previous owner run and a fresh owner read are authoritative.
    return sha256(json.dumps([run_id, identity], sort_keys=True).encode()).hexdigest()


def asks_for_selection(arguments):
    """One intended subject can still require an inventory lookup."""
    if arguments.get("setup_names") or arguments.get("strategy_name"):
        return False
    mode = arguments.get("answer_mode")
    # A list can be the model's first discovery of overlapping plans. Expose
    # navigation for those records too, without inferring intent from its prose.
    return mode in {"choose", "list"} or (
        mode is None and arguments.get("selection_scope") in {"single_subject", "unresolved"})


def offered_plans(trace, *, user_id, run_id):
    if not trace:
        return []
    call = trace[-1]
    if (call.get("name") != "get_saved_setup_inventory" or call.get("status") != "completed"
            or not asks_for_selection(call.get("arguments") or {})):
        return []
    return inventory_choices(call.get("result") or {}, user_id=user_id, run_id=run_id)


def inventory_choices(result, *, user_id, run_id):
    if not isinstance(result, dict) or not isinstance(result.get("results"), list):
        return []
    sources = [item for item in result["results"]
               if isinstance(item, dict) and item.get("scope") == "read_saved_setup_inventory"]
    if (result.get("status") != "completed" or len(sources) != 1
            or sources[0].get("status") != "completed"):
        return []
    data = sources[0].get("data")
    if not isinstance(data, dict):
        return []
    coverage = data.get("coverage") or {}
    rows = data.get("setups") or []
    # Exhaustiveness establishes a total, not the identity of a particular
    # returned parent. Never promote these controls into a coverage certificate.
    try:
        proof = InventoryReadCoverage.model_validate(coverage)
    except ValueError:
        return []
    pending = data.get("pair_unverified_setups", [])
    if (type(user_id) is not int or proof.owner_user_id != user_id or proof.run_id != run_id
            or proof.filters.setup_ids is not None or not isinstance(rows, list)
            or not isinstance(pending, list) or type(data.get("setup_count")) is not int
            or data["setup_count"] != len(rows) or not 1 <= len(rows) <= 200
            or len(rows) + len(pending) > min(proof.source_head_count, proof.query_limit)
            or any(data.get(field + "_filter") != getattr(proof.filters, field)
                   for field in ("asset", "quote_currency", "timeframe"))
            or any(not isinstance(row, dict) for row in rows + pending)):
        return []
    # A complete repository read can still include legacy plans without a
    # proven market (unfiltered reads keep those rows in the main collection).
    # Evidence can veto inconsistent input. It never proves an identity.
    if type(data.get("complete")) is not bool:
        return []
    verified = sum(row.get("pair_identity") == "verified" for row in rows)
    unresolved = len(rows) + len(pending) - verified
    if data["complete"] and (pending or not proof.heads_complete):
        return []
    if not data["complete"] or unresolved:
        try:
            subset = VerifiedPlanCounts.model_validate(data.get("verified_plan_counts"))
        except ValueError:
            return []
        if (subset.all_matches_known or subset.returned != verified
                or subset.unverified_pair_candidates != unresolved
                or data.get("pair_match_completeness") == "parent_identity_conflict"):
            return []
    ids = Counter(row["setup_id"] for row in rows + pending if type(row.get("setup_id")) is int)
    choices = []
    for row in rows:
        identity = _identity(row)
        key = identity["setup_id"]
        if (type(key) is not int or key <= 0 or ids[key] != 1 or row.get("pair_identity") != "verified"
                or any(row.get(k) is not None and (type(row[k]) is not int or row[k] != user_id)
                       for k in ("user_id", "owner_id", "owner_user_id"))
                or type(identity["market_id"]) is not int or identity["market_id"] <= 0
                or not isinstance(identity["pair"], str) or identity["pair"].count("/") != 1
                or not all(identity["pair"].split("/"))):
            continue
        asset, quote = identity["pair"].split("/")
        if (row.get("symbol") != asset or row.get("quote_currency") != quote
                or (proof.filters.asset and asset != proof.filters.asset)
                or (proof.filters.quote_currency and quote != proof.filters.quote_currency)
                or (proof.filters.timeframe and str(identity["timeframe"] or "").upper() != proof.filters.timeframe)):
            continue
        parts = [identity["name"], identity["pair"]]
        if identity["timeframe"]:
            parts.append(identity["timeframe"])
        if any(not isinstance(part, str) or not part.strip()
               or any(unicodedata.category(c).startswith("C") for c in part) for part in parts):
            continue
        label = " · ".join(part.strip() for part in parts)
        if len(label) > 240:
            continue
        choices.append({"label": label, "key": _key(run_id, identity)})
    # Do not present indistinguishable controls as an informed choice.
    labels = Counter(c["label"].casefold() for c in choices)
    distinct = [choice for choice in choices if labels[choice["label"].casefold()] == 1]
    # A sole verified candidate in an open set still needs an explicit
    # choice. A complete singleton does not need a disambiguation control.
    return distinct if len(distinct) >= 2 or unresolved or not proof.heads_complete else []


async def resolve_plan_choice(session, *, run, preceding, runs, selection):
    """Client sends only an offered key and its source run, never an entity ID."""
    from backend.infrastructure.repositories.setup_repository import SetupRepository

    if (not isinstance(selection, dict) or set(selection) != {"run_id", "key"}
            or not preceding or preceding.user_id != run.user_id
            or preceding.conversation_id != run.conversation_id
            or preceding.run_id != selection["run_id"] or preceding.run_id == run.id):
        return None
    prior = await runs.get_by_id_for_user(run_id=preceding.run_id, user_id=run.user_id)
    if (not prior or prior.id != preceding.run_id or prior.user_id != run.user_id
            or prior.conversation_id != run.conversation_id or prior.status != "completed"
            or not prior.message or prior.message == "[redacted by finn_v2_retention]"):
        return None
    response = prior.response_json or {}
    if response.get("mode") != "READ" or response.get("proposal_id") or response.get("confirmation_required"):
        return None
    offered = [item for item in response.get("plan_choices", []) if item["key"] == selection["key"]]
    if len(offered) != 1 or run.message != offered[0]["label"]:
        return None
    rows = await SetupRepository(session).get_user_setups(run.user_id)
    for row in rows:
        # Repository reads yield immutable SQLAlchemy RowMapping records.
        if not isinstance(row, Mapping) or type(row.get("id")) is not int:
            continue
        identity = _identity({**row, "setup_id": row["id"], "pair": attested_saved_setup_pair(row)})
        if (type(row.get("id")) is int and row["id"] > 0 and identity["pair"]
                and all(row.get(k) is None or (type(row[k]) is int and row[k] == run.user_id)
                        for k in ("user_id", "owner_id", "owner_user_id"))
                and _key(prior.id, identity) == selection["key"]):
            return {"original_question": prior.message, "selected_plan": identity}
    return None


def selection_read_allowed(name):
    """Only sources bound by saved ID, exact market, or trader profile.

    Owner-wide histories, portfolio and bot collections are not evidence
    for this one setup. New capabilities need a binding before use here.
    """
    from backend.services.finn_v2_responses_tool_catalog import MARKET_PAIR_READS
    return (name in {"get_saved_setup_inventory", "get_linked_strategies", "get_my_profile_and_risk_style"}
            or (name in MARKET_PAIR_READS and name not in {
                "get_setup_market_matches", "get_personal_asset_outlook"}))


def bind_plan_read(inputs, plan):
    """The provider selects the read tool, the clicked plan supplies its identity."""
    asset, quote = plan["pair"].split("/")
    expected = {"setup_id": plan["setup_id"], "setup_name": plan["name"],
                "asset": asset, "quote_currency": quote,
                "timeframe": plan["timeframe"]}
    if str(inputs.get("asset") or "").upper() == plan["pair"]:
        inputs = {**inputs, "asset": asset}
    if any(value is not None and str(value).strip().casefold() != str(expected[key]).strip().casefold()
           for key, value in inputs.items() if key in expected):
        return None
    if (inputs.get("reference") not in {None, "current_request"}
            or any(inputs.get(key) is not None for key in ("strategy_id", "bot_id"))):
        return None
    return {**{k: v for k, v in inputs.items() if k not in {"setup_name", "reference"}},
            "setup_id": plan["setup_id"], "_clicked_setup_id": plan["setup_id"],
            "asset": asset, "quote_currency": quote}
