"""Carry one server observation for comparison, never a cursor, prose or action target."""

import math
import re
from datetime import datetime

from backend.services.finn_v2_bot_snapshot import _identity
from backend.services.finn_v2_tool_adapters.display_source_moment import source_moment_provenance


def _verified_instant(clock):
    if not isinstance(clock, dict) or clock.get("zone_verified") is not True:
        return None
    raw = clock.get("utc")
    if not isinstance(raw, str) or len(raw) > 40:
        return None
    try:
        instant = datetime.fromisoformat(raw)
    except (ValueError, OverflowError):
        return None
    if instant.utcoffset() is None or instant.year not in range(1970, 9999):
        return None
    return instant


def _instant(clock):
    instant = _verified_instant(clock)
    if instant is None:
        return None
    return source_moment_provenance(instant, basis="prior_owner_read", zone_verified=True)["amsterdam"]


def _observation(snapshot, live):
    if not isinstance(snapshot, dict):
        return None
    environment = "live" if live else "paper"
    status = snapshot.get("operational_status")
    clock = _instant(snapshot.get("read_clock"))
    if (snapshot.get("source") != "bot_configs" or not clock
            or snapshot.get("environment") != environment or status not in ("active", "paused")):
        return None
    result = {"environment": environment, "operational_status": status,
              "configuration_read_at": clock, "executing_now": "not_attested"}
    fill = snapshot.get("last_execution")
    if (isinstance(fill, dict) and fill.get("source") == "bot_ledger.execute"
            and fill.get("coverage") == "linked_ledger_fill"
            and fill.get("environment") == environment and fill.get("side") in ("buy", "sell")
            and fill.get("fill_status") in ("filled", "partial")):
        result["ledger"] = {"side": fill["side"], "fill_status": fill["fill_status"],
                            "booking_at": _instant(fill.get("booking_clock"))}
    if "ledger" not in result:
        result["ledger_coverage"] = "no_attested_booking"
    return result


def _single(items):
    return items[0] if isinstance(items, list) and len(items) == 1 and isinstance(items[0], dict) else None


def _resolve(rows, owner, *, identity_only=False):
    """No first-row fallback. Only one parent, its strategy and its bot."""
    if len(rows) == 1 and rows[0].get("scope") == "read_saved_setup_inventory":
        data = rows[0]["data"]
        coverage = data.get("coverage")
        setup = _single(data.get("setups"))
        if (not setup or not isinstance(coverage, dict) or type(coverage.get("owner_user_id")) is not int
                or coverage["owner_user_id"] != owner or data.get("pair_unverified_setups")
                or data.get("complete") is not True):
            return None
        strategy = _single(setup.get("linked_strategies"))
        bot = _single(setup.get("linked_bots"))
        if (not strategy or not bot
                or (not identity_only and bot.get("observation_coverage") != "owner_statement")):
            return None
        pair = setup.get("pair")
        if any(child.get("pair_identity") != "verified" or child.get("own_market_pair") != pair
               for child in (strategy, bot)):
            return None
        snapshot = bot.get("bot_snapshot")
    else:
        indexed = {row["scope"]: row["data"] for row in rows}
        if len(indexed) != len(rows) or set(indexed) != {
            "read_active_setup", "read_linked_strategy", "read_linked_bot", "read_bot_status"
        }:
            return None
        setup, strategy = indexed["read_active_setup"], indexed["read_linked_strategy"]
        bot, status = indexed["read_linked_bot"], indexed["read_bot_status"]
        key = _identity(bot, bot.get("setup_id"))
        pair = setup.get("pair")
        if (not key or _identity(status, status.get("setup_id")) != key
                or bot.get("linked_plan_pair_status") != "verified"
                or type(strategy.get("setup_id")) is not int or strategy.get("setup_id") != key[1]
                or type(setup.get("setup_id")) is not int or setup.get("setup_id") != key[1]
                or any(row.get("pair_identity") != "verified" or row.get("pair") != pair
                       for row in (strategy, bot))
                or status.get("read_basis") != "owner_statement"
                or not any(row["scope"] == "read_bot_status" and row.get("source") == "bot_configs"
                           for row in rows)):
            return None
        from backend.services.finn_v2_read_time_projection import project_read_time_provenance
        if "read_at" in status and isinstance(status.get("read_at"), str):
            row = next(row for row in rows if row["scope"] == "read_bot_status")
            status = project_read_time_provenance({"results": [row]})["results"][0]["data"]
        snapshot = {"source": "bot_configs", "environment": "live" if key[4] else "paper",
                    **{k: status.get(k) for k in ("operational_status", "read_clock", "last_execution")}}
    key = _identity(bot, setup.get("setup_id"))
    if (not key or setup.get("pair_identity") != "verified"
            or not isinstance(pair, str) or not re.fullmatch(r"[A-Z0-9.:-]{1,20}/[A-Z0-9]{2,12}", pair)
            or not all(isinstance(value, str) for value in (setup.get("symbol"), setup.get("quote_currency")))
            or (setup.get("symbol"), setup.get("quote_currency")) != tuple(pair.split("/"))
            or any(type(value) is not int or value != expected for value, expected in (
                (strategy.get("strategy_id"), key[2]), (setup.get("market_id"), key[3]),
                (strategy.get("market_id"), key[3])))):
        return None
    binding = {"bot_id": key[0], "setup_id": key[1], "strategy_id": key[2], "market_id": key[3],
               "is_live": key[4], "pair": pair}
    if identity_only:
        return binding
    measured = _observation(snapshot, key[4])
    if not measured:
        return None
    # Positive projection only. Neither display strings, selector arguments,
    # credentials, free text nor IDs belong in the historical provider frame.
    rules = {}
    for field in ("timeframe", "setup_type", "dca_frequency", "dca_trigger_mode"):
        value = setup.get(field)
        if isinstance(value, str) and value in {
            "1m", "5m", "15m", "30m", "1H", "4H", "1D", "1W", "1M",
            "1h", "4h", "1d", "1w", "dca", "swing", "scalp", "daily", "weekly", "monthly",
            "calendar", "benchmark", "score", "score_only", "scheduled", "both",
        }:
            rules[field] = value
    sizing = {}
    if strategy.get("saved_amount_mode") in ("fixed", "curve"):
        sizing["saved_amount_mode"] = strategy["saved_amount_mode"]
    amount = strategy.get("base_amount")
    if (type(amount) in (float, int) and 0 < amount < 1e15 and math.isfinite(amount)
            and strategy.get("currency") == "EUR"):
        sizing.update(base_amount=amount, currency="EUR")
    return {**binding, "measured_at": _verified_instant(snapshot.get("read_clock")),
            "facts": {"pair": pair, "saved_setup": rules, "linked_strategy": sizing,
                      "previous_observation": measured}}


def preceding_plan(contract, *, owner, conversation, preceding_id):
    """A trusted terminal server call only. Never copy a native answer or a provider cursor."""
    if (type(owner) is not int or owner <= 0 or not conversation or not preceding_id or contract is None
            or type(contract.user_id) is not int or contract.user_id != owner
            or contract.conversation_id != conversation or contract.run_id != preceding_id):
        return None
    state = contract.state_json or {}
    if not isinstance(state, dict):
        return None
    response = state.get("terminal_response") or {}
    exchange = state.get("responses_exchange") or {}
    if not isinstance(response, dict) or not isinstance(exchange, dict):
        return None
    provenance = response.get("reasoning_provenance") or {}
    proof = exchange.get("model_owned_read_measurement")
    if (not isinstance(provenance, dict) or state.get("terminal_status") != "completed" or response.get("mode") != "READ"
            or response.get("proposal_id") is not None or response.get("confirmation_required") is not False
            or provenance.get("answer_boundary") != "model_owned_read_unverified"
            or not isinstance(proof, dict) or proof.get("measurement_only") is not True
            or type(proof.get("source_count")) is not int or proof["source_count"] < 1
            or exchange.get("run_id") != preceding_id or exchange.get("conversation_id") != conversation
            or not exchange.get("response_id") or response.get("content") != exchange.get("answer")
            or not isinstance(response.get("content"), str) or not response["content"].strip()
            or provenance.get("provider_response_id") != exchange["response_id"]):
        return None
    trace = exchange.get("tool_trace")
    if (not isinstance(trace, list) or not 1 <= len(trace) <= 3
            or proof["source_count"] < len(trace)):
        return None
    if len(trace) == 1:
        return _graph(trace[0], owner, preceding_id)
    return _corroborated_plan(trace, owner, preceding_id)


def _corroborated_plan(trace, owner, run_id):
    """Two independent owner reads of one subject, optionally with its history.

    Only the focused statement supplies the facts. A decision timeline is
    never a parent certificate, booking or current measurement.
    """
    if any(not isinstance(call, dict) or not isinstance(call.get("name"), str)
           for call in trace):
        return None
    by_name = {call["name"]: call for call in trace}
    sources = {"get_saved_setup_inventory", "get_active_plan_and_strategy"}
    if (len(trace) != len(by_name) or not sources <= by_name.keys()
            or by_name.keys() - sources - {"get_decision_history"}):
        return None
    focused = _graph(by_name["get_active_plan_and_strategy"], owner, run_id)
    inventory = _graph(by_name["get_saved_setup_inventory"], owner, run_id)
    if not focused or not inventory:
        return None
    if any(focused[field] != inventory[field] for field in (
            "setup_id", "strategy_id", "bot_id", "market_id", "is_live", "pair")):
        return None
    rules = focused["facts"]["saved_setup"]
    if (not rules.get("timeframe") or rules != inventory["facts"]["saved_setup"]
            or focused["facts"]["linked_strategy"] != inventory["facts"]["linked_strategy"]
            or focused["facts"]["previous_observation"]["operational_status"]
            != inventory["facts"]["previous_observation"]["operational_status"]):
        return None
    from backend.services.portfolio_overview_service import canonical_portfolio_selector
    for name, call in by_name.items():
        args, result = call.get("arguments"), call.get("result")
        if (call.get("status") != "completed" or not isinstance(args, dict)
                or args.get("selection_scope") not in (None, "single_subject")
                or (name != "get_decision_history" and args.get("selection_scope") != "single_subject")
                or (args.get("timeframe") is None and name != "get_decision_history")
                or args.get("timeframe") not in (None, rules["timeframe"])
                or not isinstance(result, dict) or result.get("status") != "completed"
                or result.get("tool", name) != name or result.get("operation_id") is not None
                or result.get("proposal_id") is not None or result.get("confirmation_required") is True
                or args.get("report_date") or args.get("environment") not in
                (None, "live" if focused["is_live"] else "paper")):
            return None
        if not isinstance(args.get("asset"), str) or not isinstance(args.get("quote_currency"), (str, type(None))):
            return None
        try:
            base, quote = canonical_portfolio_selector(args.get("asset"), args.get("quote_currency"))
        except (ValueError, TypeError):
            return None
        if not base or base != focused["pair"].split("/")[0] or (
                quote is not None and f"{base}/{quote}" != focused["pair"]):
            return None
        if name == "get_decision_history":
            rows = result.get("results")
            if (not isinstance(rows, list) or not rows or len(rows) > 64
                    or f"{base}/{quote}" != focused["pair"]
                    or not _bound_decisions(rows, focused)):
                return None
    return focused


def _bound_decisions(rows, parent):
    """ReviewHistoryData has typed event lists, not a root owner or plan ID.

    Do not promote generic reports, cash movements or scores to decision
    evidence. If history cannot be bound, omit comparison only. The new
    independent status read is still available.
    """
    if (len(rows) != 2 or not all(isinstance(row, dict) for row in rows)
            or any(row.get("status") != "completed" or row.get("availability") != "available"
                   or row.get("freshness") in {"expired", "stale"}
                   or not isinstance(row.get("data"), dict) or not row["data"] for row in rows)):
        return False
    by_scope = {row.get("scope"): row["data"] for row in rows if isinstance(row.get("scope"), str)}
    if set(by_scope) != {"read_review_history", "read_latest_report"}:
        return False
    # The companion report has no plan FK. Its scores and saved winners
    # can neither select a parent nor compensate for missing history.
    data = by_scope["read_review_history"]
    if (data.get("selected_feed_decision")
            or data.get("closed_trades") or data.get("weekly_reflection")
            or data.get("paper_fills")):
        return False
    evidence = []
    for field in ("recent_bot_decisions", "latest_bot_decisions", "referenced_bot_decisions"):
        records = data.get(field, [])
        if not isinstance(records, list) or len(records) > 64:
            return False
        evidence.extend(records)
    links = {"bot_id": "bot_id", "decision_setup_id": "setup_id",
             "decision_strategy_id": "strategy_id", "decision_market_id": "market_id"}
    for record in evidence:
        if (not isinstance(record, dict) or record.get("is_live") is not parent["is_live"]
                or record.get("pair") != parent["pair"] or record.get("bot_pair_bound") is not True
                or any(type(record.get(key)) is not int or record[key] != parent[field]
                       for key, field in links.items())):
            return False
    return bool(evidence)


def _unfiltered(coverage):
    """A filtered singleton cannot establish uniqueness of an owner label."""
    filters = coverage.get("filters")
    return (isinstance(filters, dict)
            and filters.keys() <= {"asset", "quote_currency", "timeframe", "setup_ids"}
            and all(value is None for value in filters.values()))


def _graph(call, owner, preceding_id):
    """The same proof for a completed server trace or this turn's real read."""
    if type(owner) is not int or owner <= 0 or not preceding_id or not isinstance(call, dict):
        return None
    result = call.get("result")
    if (not isinstance(call.get("arguments"), dict)
            or call.get("name") not in {"get_active_plan_and_strategy", "get_saved_setup_inventory"}
            or call.get("status") != "completed" or not isinstance(result, dict)
            or result.get("status") != "completed" or result.get("plan_choice_count")
            or (call.get("arguments") or {}).get("answer_mode") == "choose"):
        return None
    if (result.get("tool", call["name"]) != call["name"] or result.get("operation_id") is not None
            or result.get("confirmation_required") is True or result.get("proposal_id") is not None):
        return None
    results = result.get("results")
    if (not isinstance(results, list) or len(results) > 64
            or not all(isinstance(item, dict) and isinstance(item.get("scope"), str) for item in results)):
        return None
    scopes = {"read_active_setup", "read_linked_strategy", "read_linked_bot", "read_bot_status"}
    inventory = [item for item in results if item.get("scope") == "read_saved_setup_inventory"]
    focused = [item for item in results if item.get("scope") in scopes]
    rows = inventory + focused
    if not rows or any(item.get("status") != "completed" or not isinstance(item.get("data"), dict)
                       or item.get("availability") in ("partial", "forbidden", "unavailable")
                       or item.get("freshness") in ("expired", "stale") for item in results):
        return None
    if inventory:
        parent = _single(inventory)
        if not parent:
            return None
        coverage = parent["data"].get("coverage")
        if (not isinstance(coverage, dict) or coverage.get("run_id") != preceding_id
                or type(coverage.get("source_head_count")) is not int or not 1 <= coverage["source_head_count"] <= 200
                or not all(coverage.get(key) is True for key in
                           ("heads_complete", "strategies_complete", "bots_complete"))):
            return None
    if call["name"] == "get_saved_setup_inventory":
        args = call["arguments"]
        if (not inventory or focused or len(results) != 1
                or args.get("answer_mode") == "compare" or args.get("strategy_name")):
            return None
        names = args.get("setup_names")
        if names is not None and names != []:
            target = _single(parent["data"].get("setups"))
            if (not target or not isinstance(names, list) or len(names) != 1
                    or not _unfiltered(coverage)
                    or not isinstance(names[0], str) or not names[0].strip()
                    or not isinstance(target.get("name"), str)
                    or target["name"].strip().casefold() != names[0].strip().casefold()
                    or coverage["source_head_count"] != 1):
                return None
        return _resolve(inventory, owner)
    if call["arguments"].get("selection_scope") != "single_subject":
        return None
    primary = _resolve(focused, owner)
    # A name check fetches the complete inventory *without* snapshots.
    # This additional source certifies identity only, never status or terms.
    name = call["arguments"].get("setup_name")
    if not primary or any(row["scope"] in {"read_portfolio", "read_linked_strategies"} for row in results):
        return None
    if not inventory:
        return primary if name is None else None
    if not isinstance(name, str) or not name.strip():
        return None
    data = parent["data"]
    if not _unfiltered(coverage):
        return None
    options = data.get("setups")
    if (not isinstance(options, list) or not all(isinstance(row, dict) for row in options)
            or data.get("complete") is not True or data.get("pair_unverified_setups")
            or coverage.get("owner_user_id") != owner or coverage["source_head_count"] != len(options)):
        return None
    matches = [row for row in options if isinstance(row.get("name"), str)
               and row["name"].strip().casefold() == name.strip().casefold()]
    candidate = _single(matches)
    if not candidate or candidate.get("setup_id") != primary["setup_id"]:
        return None
    current_name = next(row["data"].get("name") for row in focused if row["scope"] == "read_active_setup")
    if current_name != candidate["name"]:
        return None
    corroboration = _resolve([{**parent, "data": {**data, "setups": [candidate]}}], owner, identity_only=True)
    if (not corroboration or any(primary[k] != corroboration[k] for k in (
            "bot_id", "setup_id", "strategy_id", "market_id", "is_live", "pair"))):
        return None
    return primary


def comparison_projection(observation, call, *, owner, run_id):
    """Join only to the independently read subject. No historical lookup or selector."""
    if not isinstance(observation, dict) or not isinstance(call, dict):
        return None
    result = call.get("result")
    if not isinstance(result, dict):
        return None
    try:
        current = _graph(call, owner, run_id)
    except (TypeError, ValueError, OverflowError, KeyError, AttributeError):
        return None
    if not current or any(observation.get(key) != current[key] for key in
                          ("bot_id", "setup_id", "strategy_id", "market_id", "is_live", "pair")):
        return None
    prior = observation["facts"]
    previous = prior["previous_observation"]
    measured = current["facts"]["previous_observation"]
    if (not isinstance(observation.get("measured_at"), datetime)
            or observation["measured_at"].utcoffset() is None
            or observation["measured_at"] >= current["measured_at"]):
        return None
    return {
        "source": "immediate_verified_plan_read", "same_graph": True,
        "pair": current["pair"],
        "previous_saved_setup": prior["saved_setup"],
        "previous_linked_strategy": prior["linked_strategy"],
        "previous_observation": previous,
        "current_observation": measured,
    }
