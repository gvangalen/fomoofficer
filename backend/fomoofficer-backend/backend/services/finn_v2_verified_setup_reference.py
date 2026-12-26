"""Resolve conversational setup references from owner-scoped, completed reads.

The model may describe a prior object, but only a completed FINN read can
establish its identity. Callers must re-read the returned ID for the owner.
"""

from __future__ import annotations

import re
from typing import Any, Mapping


_ORDINALS = {
    "eerste": 0, "tweede": 1, "derde": 2, "vierde": 3, "vijfde": 4,
    "zesde": 5, "zevende": 6, "achtste": 7, "negende": 8, "tiende": 9,
    "first": 0, "second": 1, "third": 2, "fourth": 3, "fifth": 4,
    "sixth": 5, "seventh": 6, "eighth": 7, "ninth": 8, "tenth": 9,
    "erste": 0, "zweite": 1, "dritte": 2, "vierte": 3, "fünfte": 4,
    "sechste": 5, "siebte": 6, "achte": 7, "neunte": 8, "zehnte": 9,
}
_CARDINALS = {
    "een": 0, "twee": 1, "drie": 2, "vier": 3, "vijf": 4,
    "zes": 5, "zeven": 6, "acht": 7, "negen": 8, "tien": 9,
    "one": 0, "two": 1, "three": 2, "four": 3, "five": 4,
    "six": 5, "seven": 6, "eight": 7, "nine": 8, "ten": 9,
    "eins": 0, "zwei": 1, "drei": 2, "vier": 3, "fünf": 4,
    "sechs": 5, "sieben": 6, "acht": 7, "neun": 8, "zehn": 9,
}


_SUBJECT_READ_NAMES = frozenset({
    "get_decision_history", "get_active_plan_and_strategy", "get_saved_setup_inventory",
    "get_previous_confirmed_strategy",
    "get_saved_setup", "get_saved_bots", "get_linked_strategies",
    "get_personal_coaching_context",
})


def read_subject_scope_from_trace(tool_trace: tuple[dict[str, Any], ...]) -> str:
    """Use the model's typed request scope, never tool presence or answer prose.

    The value only decides whether a single subject may be retained. It does
    not resolve a target, authorize a read, or alter the tool arguments.
    """
    scopes = []
    for call in tool_trace:
        if not isinstance(call, dict) or call.get("name") not in _SUBJECT_READ_NAMES:
            continue
        if call.get("status") != "completed":
            return "unresolved"
        arguments = call.get("arguments")
        scope = ("single_subject" if call.get("name") == "get_previous_confirmed_strategy"
                 else arguments.get("selection_scope") if isinstance(arguments, dict) else None)
        if scope not in {"single_subject", "collection", "collection_member"}:
            return "unresolved"
        scopes.append(scope)
    if not scopes:
        # A profile-only read did not attempt to select or change an actor.
        # This carries historical identity only; a later value needs a new
        # owner-graph read and the current request can always supersede it.
        return "unchanged"
    broad = any(scope in {"collection", "collection_member"} for scope in scopes)
    single = any(scope == "single_subject" for scope in scopes)
    if broad and single:
        return "unresolved"
    return "broad" if broad else "single_candidate"


def continued_setup_pair(message: str, previous: Mapping[str, Any] | None, *,
                         owner_id: int) -> str | None:
    """Recover a read target, never a chosen setup, from the immediate turn.

    The runtime loader verifies conversation ownership before building this
    projection. Require the matching owner and completed instrument evidence
    here too; a page default or the model's previous prose is not a target.
    """
    if not re.fullmatch(
        r"\s*(?:(?:en|dan|and|und)\s+)?(?:(?:toon|bespreek|show|explain|zeig)\s+)?"
        r"(?:je|mijn|de|die|deze|your|my|the|that|dein|mein|das)\s+"
        r"(?:opgeslagen\s+|saved\s+|gespeichertes?\s+)?(?:setup|plan)\s*[?.!]?\s*",
        message, re.I,
    ):
        return None
    previous = previous or {}
    if (previous.get("owner_user_id") != owner_id
            or previous.get("read_focus_is_immediate") is not True
            or previous.get("terminal_status") not in {"completed", "clarification_required"}):
        return None
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, positive_trading_pair_mentions
    prior = str(previous.get("user_message") or "")
    pairs = {value.upper() for value in re.findall(r"\b[A-Z][A-Z0-9]*/[A-Z]+\b", prior, re.I)}
    if len(pairs) != 1:
        return None
    expected = next(iter(pairs))
    asset, quote = expected.split("/", 1)
    if positive_trading_pair_mentions(prior) != {(asset, quote)}:
        return None
    if any(re.search(r"\b(?:niet|geen|not|no|nicht|kein\w*)\s*$", prior[:match.start()], re.I)
           for match in re.finditer(re.escape(expected), prior, re.I)):
        return None
    meta = DEFAULT_ASSET_CATALOG.get(asset) or {}
    if not meta or (quote not in {"EUR", "USDT"} if meta.get("asset_class") == "crypto"
                    else quote != meta.get("quote_currency")):
        return None
    for call in previous.get("tool_trace") or []:
        for item in (call.get("result") or {}).get("results") or []:
            if not isinstance(item, dict) or item.get("status") != "completed":
                continue
            data = item.get("data")
            if not isinstance(data, dict):
                continue
            rows = data.get("setups") if item.get("scope") == "read_saved_setup_inventory" else [data]
            if any(isinstance(row, dict) and str(row.get("pair") or row.get("trading_pair") or "").upper() == expected
                   for row in rows or []):
                return expected
    return None


def listed_setup_ordinal(message: str) -> int | None:
    """Interpret a list position, never an unanchored number as an object ID."""
    match = re.search(
        r"\b(?:(de|het|the|das|die)\s+([\wü]+)|"
        r"(nummer|nr\.?|number|no\.?|#)\s*([\wü]+)|"
        r"([1-9][0-9]?)\s*(?:e|de|ste|st|nd|rd|th))\b",
        message, re.I,
    )
    if not match:
        return None
    token = (match.group(2) or match.group(4) or match.group(5) or "").casefold()
    if token in _ORDINALS:
        return _ORDINALS[token]
    if match.group(3) and token in _CARDINALS:
        return _CARDINALS[token]
    number = re.match(r"\d+", token)
    return int(number.group()) - 1 if number else None


def verified_selected_setup(previous: Mapping[str, Any] | None) -> tuple[int, str] | None:
    """Return the last uniquely selected setup in verified read evidence."""
    if not previous or previous.get("terminal_status") not in {None, "completed", "clarification_required"}:
        return None
    if previous.get("terminal_status") == "clarification_required":
        subject = previous.get("verified_setup_subject") or {}
        if (isinstance(subject, dict) and subject.get("owner_id") == previous.get("owner_user_id")
                and type(subject.get("setup_id")) is int and subject["setup_id"] > 0
                and isinstance(subject.get("name"), str) and subject["name"].strip()
                and (subject.get("subject_origin") == "partial_current_owner"
                     or (subject.get("subject_origin") == "owner_graph_current"
                         and previous.get("run_id") in {
                             subject.get("source_run_id"), subject.get("carried_in_run_id")}
                         and subject.get("conversation_id") == previous.get("conversation_id")))):
            return subject["setup_id"], subject["name"]
        return None
    if previous.get("terminal_kind") in {
        "saved_setup_collection", "saved_confirmation_inventory", "cross_asset_rule_scope",
    }:
        return None
    # A held-position focus comes from the full account/parent graph, never
    # the last sibling setup read or a name listed as an alternative.
    if plan_source_request_kind(str(previous.get("user_message") or "")) == 'held_position':
        owner=previous.get("owner_user_id")
        stored=previous.get("verified_setup_subject") or {}
        if type(owner) is not int or owner<=0 or stored and stored.get("owner_id")!=owner:
            return None
        from backend.services.finn_v2_guided_read_scope import resolve_current_plan_sources, verified_plan_source_subject
        rows=tuple(row for call in previous.get("tool_trace") or []
            for row in (call.get("result") or {}).get("results") or [] if isinstance(row,dict))
        resolution=resolve_current_plan_sources(previous.get("user_message") or "",rows,previous.get("turn_contract") or {})
        certificate=verified_plan_source_subject(resolution,str(previous.get("answer") or ""),owner)
        return (certificate["setup_id"],certificate["name"]) if certificate else None
    subject = previous.get("verified_setup_subject") or {}
    if (
        isinstance(subject, dict)
        and isinstance(subject.get("owner_id"), int) and subject["owner_id"] > 0
        and subject.get("owner_id") == previous.get("owner_user_id")
        and (subject.get("subject_origin") != "owner_graph_current"
             or (previous.get("run_id") in {
                     subject.get("source_run_id"), subject.get("carried_in_run_id")}
                 and subject.get("conversation_id") == previous.get("conversation_id")))
        and isinstance(subject.get("setup_id"), int)
        and subject["setup_id"] > 0
        and isinstance(subject.get("name"), str) and subject["name"].strip()
    ):
        return subject["setup_id"], subject["name"].strip()
    visible_context = " ".join((
        str(previous.get("answer") or ""),
        str(previous.get("user_message") or ""),
    )).casefold()
    current_message = str(previous.get("user_message") or "")
    contract_targets = (previous.get("turn_contract") or {}).get("targets") or []
    if len(contract_targets) == 1 and isinstance(contract_targets[0], dict):
        target = contract_targets[0]
        target_id = target.get("setup_id")
        target_name = str(target.get("name") or "")
        if (
            isinstance(target_id, int) and target_id > 0 and target_name
            and target_name.casefold() in str(previous.get("answer") or "").casefold()
            and (target_name.casefold() in current_message.casefold()
                 or listed_setup_ordinal(current_message) is not None
                 or references_selected_setup(current_message))
            and any(
                item.get("status") == "completed"
                and any(
                    isinstance(row, dict) and row.get("setup_id") == target_id
                    for row in ((item.get("data") or {}).get("setups") or [item.get("data") or {}])
                )
                for call in previous.get("tool_trace") or []
                for item in (call.get("result") or {}).get("results") or []
            )
        ):
            return target_id, target_name
    if previous.get("terminal_kind") == "factual_source":
        # A verified factual bot answer selects its owner-bound current plan
        # through the inventory's actual parent graph, not through its name.
        rows = [item for call in previous.get("tool_trace") or []
                for item in (call.get("result") or {}).get("results") or []
                if isinstance(item, dict) and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
        visible_bots = {int(value) for value in re.findall(r"\bbot\s*#?\s*(\d+)\b", str(previous.get("answer") or ""), re.I)}
        decision_bots = {row.get("bot_id") for item in rows if item.get("scope") == "read_review_history"
                         for row in (item["data"].get("referenced_bot_decisions") or item["data"].get("latest_bot_decisions") or [])
                         if isinstance(row, dict) and type(row.get("bot_id")) is int}
        selected = visible_bots & decision_bots
        if len(visible_bots) == 1 and len(selected) == 1:
            bot_id = next(iter(selected))
            plans = {(row.get("setup_id"), str(row.get("name") or ""))
                     for item in rows if item.get("scope") == "read_saved_setup_inventory"
                     and item["data"].get("complete") is True
                     for row in item["data"].get("setups") or [] if isinstance(row, dict)
                     and type(row.get("setup_id")) is int and row["setup_id"] > 0 and row.get("name")
                     and any(isinstance(bot, dict) and bot.get("bot_id") == bot_id for bot in row.get("linked_bots") or [])}
            if len(plans) == 1:
                return next(iter(plans))
    visible_parents={(row["data"].get("setup_id"),str(row["data"].get("name") or ""))
        for call in previous.get("tool_trace") or [] for row in (call.get("result") or {}).get("results") or []
        if isinstance(row,dict) and row.get("scope")=="read_active_setup" and row.get("status")=="completed"
        and isinstance(row.get("data"),dict) and type(row["data"].get("setup_id")) is int
        and row["data"].get("name") and str(row["data"]["name"]).casefold() in visible_context}
    if len(visible_parents)>1:
        return None
    for call in reversed(previous.get("tool_trace") or []):
        if call.get("status") not in {"completed", "partial"}:
            continue
        arguments = call.get("arguments") or {}
        for item in reversed((call.get("result") or {}).get("results") or []):
            if item.get("status") != "completed":
                continue
            data = item.get("data") or {}
            if item.get("scope") == "read_setup_market_matches":
                matches = data.get("matches") or []
                selected_id = arguments.get("setup_id")
                if (
                    isinstance(selected_id, int) and selected_id > 0
                    and len(matches) == 1 and isinstance(matches[0], dict)
                    and matches[0].get("setup_id") == selected_id
                ):
                    name = str(matches[0].get("name") or "").strip()
                    if name and (
                        name.casefold() in current_message.casefold()
                        or references_selected_setup(current_message)
                    ):
                        return selected_id, name
            if item.get("scope") == "read_active_setup":
                setup_id = data.get("setup_id")
                name = str(data.get("name") or "")
                if (isinstance(setup_id, int) and setup_id > 0 and name
                        and name.casefold() in visible_context):
                    return setup_id, name
            if item.get("scope") != "read_saved_setup_inventory":
                continue
            rows = data.get("setups") or []
            selected_ids = arguments.get("setup_ids")
            if (
                isinstance(selected_ids, list) and len(selected_ids) == 1
                and len(rows) == 1 and isinstance(rows[0], dict)
                and rows[0].get("setup_id") == selected_ids[0]
                and isinstance(selected_ids[0], int) and selected_ids[0] > 0
                and rows[0].get("name")
                and str(rows[0].get("name") or "").casefold() in visible_context
            ):
                return selected_ids[0], str(rows[0].get("name") or "")
    return None


def verified_owner_graph_subject(
    tool_trace: tuple[dict[str, Any], ...], *, owner_id: int,
    conversation_id: str, source_run_id: str,
    prior_subject: Mapping[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Certify one freshly read owner actor without relying on answer prose.

    A current bot-plan marker or an already certified subject supplies identity;
    the current read must independently prove its setup, strategy and bot graph.
    A collection read and the last row in a trace never select a subject.
    """
    if (type(owner_id) is not int or owner_id <= 0
            or not isinstance(conversation_id, str) or not conversation_id
            or not isinstance(source_run_id, str) or not source_run_id):
        return None
    marked_bot_ids = {
        marker.get("bot_id")
        for call in tool_trace if isinstance(call, dict)
        for marker in [(call.get("result") or {}).get("verified_current_bot_plan")]
        if isinstance(marker, dict) and marker.get("owner_user_id") == owner_id
        and type(marker.get("bot_id")) is int and marker["bot_id"] > 0
    }
    prior = dict(prior_subject or {})
    prior_bot_id = prior.get("bot_id") if (
        prior.get("owner_id") == owner_id
        and prior.get("subject_origin") == "owner_graph_current"
        and prior.get("conversation_id") == conversation_id
        and type(prior.get("bot_id")) is int and prior["bot_id"] > 0
    ) else None
    if len(marked_bot_ids) > 1:
        return None
    # A fresh server-verified actor wins over a prior actor, including when
    # both share an asset. The prior identity is only a fallback candidate.
    bot_id = next(iter(marked_bot_ids), None) if marked_bot_ids else prior_bot_id
    if bot_id is None:
        return None
    focused_calls = [call for call in tool_trace if isinstance(call, dict)
                     and call.get("name") in {"get_decision_history", "get_active_plan_and_strategy",
                                              "get_previous_confirmed_strategy"}
                     and call.get("status") == "completed"]
    rows = [row for call in focused_calls
            for row in (call.get("result") or {}).get("results") or []
            if isinstance(row, dict) and row.get("status") == "completed"
            and isinstance(row.get("data"), dict)]
    current_setups = [row["data"] for row in rows
                      if row.get("scope") == "read_active_setup"]
    if (not current_setups or any(type(row.get("setup_id")) is not int
                                  for row in current_setups)
            or len({row["setup_id"] for row in current_setups}) != 1):
        return None
    bots = [row["data"] for row in rows if row.get("scope") == "read_linked_bot"
            and row["data"].get("bot_id") == bot_id]
    if not bots or any(bot != bots[0] for bot in bots):
        return None
    bot = bots[0]
    setup_id, strategy_id = bot.get("setup_id"), bot.get("strategy_id")
    if (type(setup_id) is not int or setup_id <= 0
            or type(strategy_id) is not int or strategy_id <= 0
            or type(bot.get("is_live")) is not bool):
        return None
    setups = [row["data"] for row in rows if row.get("scope") == "read_active_setup"
              and row["data"].get("setup_id") == setup_id]
    strategies = [row["data"] for row in rows if row.get("scope") == "read_linked_strategy"
                  and row["data"].get("strategy_id") == strategy_id]
    if (not setups or any(setup != setups[0] for setup in setups)
            or not strategies or any(strategy != strategies[0] for strategy in strategies)):
        return None
    setup, strategy = setups[0], strategies[0]
    if (strategy.get("setup_id") != setup_id
            or not isinstance(setup.get("name"), str) or not setup["name"].strip()
            or not isinstance(setup.get("symbol"), str) or not setup["symbol"].strip()
            or not isinstance(setup.get("pair"), str) or not setup["pair"].strip()
            or setup.get("quote_currency") != setup["pair"].split("/")[-1]
            or setup["symbol"] != setup["pair"].split("/")[0]):
        return None
    for data in (bot, strategy):
        for key in ("symbol", "pair", "quote_currency", "market_id"):
            if key in data and data[key] != setup.get(key):
                return None
    if prior_bot_id is not None and not marked_bot_ids and any(
        prior.get(key) != value for key, value in (
            ("setup_id", setup_id), ("strategy_id", strategy_id),
            ("symbol", setup["symbol"]), ("pair", setup["pair"]),
            ("market_id", setup.get("market_id")), ("is_live", bot["is_live"]),
        )
    ):
        return None
    return {
        "owner_id": owner_id, "conversation_id": conversation_id,
        "source_run_id": source_run_id, "subject_origin": "owner_graph_current",
        "selection_scope": "single",
        "resolution_origin": "fresh_owner_graph" if marked_bot_ids else "prior_revalidated",
        "subject_kind": "live_bot" if bot["is_live"] else "paper_bot",
        "setup_id": setup_id, "strategy_id": strategy_id, "bot_id": bot_id,
        "name": setup["name"], "symbol": setup["symbol"], "pair": setup["pair"],
        "quote_currency": setup["quote_currency"], "market_id": setup.get("market_id"),
        "is_live": bot["is_live"],
    }


def verified_selected_setup_asset(previous: Mapping[str, Any] | None, setup_id: int) -> str | None:
    """Return the selected setup's asset only from the same completed read."""
    subject = (previous or {}).get("verified_setup_subject") or {}
    if (
        isinstance(subject, dict)
        and isinstance(subject.get("owner_id"), int) and subject["owner_id"] > 0
        and subject.get("setup_id") == setup_id
        and subject.get("owner_id") == (previous or {}).get("owner_user_id")
    ):
        symbol = str(subject.get("symbol") or "").upper()
        if symbol:
            return symbol
    for call in reversed((previous or {}).get("tool_trace") or []):
        if call.get("status") not in {"completed", "partial"}:
            continue
        for item in reversed((call.get("result") or {}).get("results") or []):
            if item.get("status") != "completed":
                continue
            data = item.get("data") or {}
            rows = (
                data.get("setups") if item.get("scope") == "read_saved_setup_inventory" else
                data.get("matches") if item.get("scope") == "read_setup_market_matches" else [data]
            )
            for row in rows or []:
                if isinstance(row, dict) and row.get("setup_id") == setup_id:
                    symbol = str(row.get("symbol") or data.get("symbol") or item.get("asset") or "").upper()
                    return symbol or None
    return None


def verified_partial_coach_subject(current_view: Mapping[str, Any]) -> dict[str, Any] | None:
    """Keep a source-proved current setup focus after an incomplete answer.

    This carries identity only; it never completes the missing advice or
    carries an old score, decision, action or price into the next turn.
    """
    owner = current_view.get("owner_user_id")
    if (current_view.get("terminal_status") != "clarification_required"
            or type(owner) is not int or owner <= 0):
        return None
    contract = current_view.get("turn_contract") or {}
    coach = contract.get("coach_evidence_plan") or {}
    if "setup" not in (coach.get("topics") or ()):
        return None
    trace = current_view.get("tool_trace") or []
    rows = tuple(row for call in trace if isinstance(call, dict)
                 for row in (call.get("result") or {}).get("results") or []
                 if isinstance(row, dict))
    from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject
    from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
    if current_owner_source_conflicts(rows, question=str(current_view.get("user_message") or "")):
        return None
    proof = ordinary_coach_recovery_subject(
        str(current_view.get("user_message") or ""), contract, rows, tool_trace=tuple(trace),
        identity_only=True,
    )
    if not proof or type(proof[0]) is not int or proof[0] <= 0:
        return None
    setup_id = proof[0]
    targets = contract.get("targets") or []
    if targets and (any(not isinstance(target, dict) or type(target.get("setup_id")) is not int
                        for target in targets)
                    or {target["setup_id"] for target in targets} != {setup_id}):
        return None
    direct = [row["data"] for row in proof[1]
              if row.get("scope") == "read_active_setup" and row.get("status") == "completed"
              and isinstance(row.get("data"), dict) and row["data"].get("setup_id") == setup_id]
    if not direct or any(row != direct[0] for row in direct):
        return None
    setup = direct[0]
    name, pair = setup.get("name"), setup.get("pair")
    answer = str(current_view.get("answer") or "")
    if (not isinstance(name, str) or not name.strip() or not isinstance(pair, str)
            or name.casefold() not in answer.casefold() or pair not in answer):
        return None
    certificate = {"owner_id": owner, "setup_id": setup_id, "name": name,
            "symbol": setup.get("symbol"), "pair": pair,
            "quote_currency": setup.get("quote_currency"), "market_id": setup.get("market_id"),
            "subject_origin": "partial_current_owner", "subject_kind": "saved_plan"}
    bots = [row["data"] for row in proof[1] if row.get("scope") == "read_linked_bot"
            and row.get("status") == "completed" and isinstance(row.get("data"), dict)
            and row["data"].get("setup_id") == setup_id
            and row["data"].get("is_live") is False]
    if bots and all(bot == bots[0] for bot in bots):
        bot_id, strategy_id = bots[0].get("bot_id"), bots[0].get("strategy_id")
        if (type(bot_id) is int and bot_id > 0
                and type(strategy_id) is int and strategy_id > 0
                and re.search(rf"\bbot\s*#?\s*{bot_id}\b", answer, re.I)):
            certificate.update(bot_id=bot_id, strategy_id=strategy_id, subject_kind="paper_bot")
    return certificate


def references_selected_setup(message: str, asset: str | None = None) -> bool:
    """Recognize a conversational pointer; identity still comes from evidence."""
    asset_prefix = rf"(?:{re.escape(asset)}[- ]?)?" if asset else ""
    from backend.services.asset_catalog_service import mentioned_catalog_symbols
    owner_plan_pointer = bool(
        asset and not mentioned_catalog_symbols(message)
        and re.search(r"\b(?:mijn|my|mein(?:e|en)?)\s+(?:plan|setup|strategie|strategy)\b", message, re.I)
        and not re.search(r"\b(?:ander\w*|tweede|alternatie\w*)\s+(?:plan|setup|strategie|strategy)\b", message, re.I)
    )
    return bool(
        plan_source_request_kind(message) in {'rule_origin','alternative_rule_origin','score_snapshot_fit'} or
        owner_plan_pointer or
        re.search(
            r"\b(?:dit|dat|die|deze|hetzelfde|dezelfde|this|that|those|same|"
            r"diese[nrms]?|dieser|dieses)\s+" + asset_prefix
            + r"(?:plan|setup|strategie|strategy|regel|rule|niveaus?|levels?)\b",
            message, re.I,
        )
        or re.search(
            r"\b(?:daarvan|daarbij|daardoor|daarmee|daarop|daarover|"
            r"hierbij|damit|darüber)\b", message, re.I,
        )
        or (asset and re.search(
            r"\b(?:mijn|my|mein(?:e|en)?)\s+" + re.escape(asset)
            + r"[- ]?(?:dca|plan|setup|strategie|strategy)\b", message, re.I,
        ))
    )


def portfolio_value_cost_read_question(question):
    """Consume a factual followup, never a request to trade or select a plan."""
    value = r'(?:de\s+)?(?:huidige|actuele)\s+(?:positie)?waarde'
    cost = r'(?:wat\s+ik\s+(?:(?:oorspronkelijk|eerder|initieel)\s+)?(?:heb\s+)?(?:ingelegd|geïnvesteerd)|mijn\s+(?:inleg|kostprijs|kostbasis))'
    value_form = rf'is\s+(?:dat|dit)\s+{value}\s+of\s+{cost}'
    forms = (value_form,r'welke\s+bot\s+hoort\s+bij\s+(?:die|deze|mijn)\s+positie',r'lees\s+alleen')
    clauses = [part.strip() for part in re.split(r'[.!?;]',question) if part.strip()]
    return bool(clauses and any(re.fullmatch(value_form,part,re.I) for part in clauses)
                and all(any(re.fullmatch(form,part,re.I) for form in forms) for part in clauses))


def plan_source_request_kind(question):
    """Consume a bounded source/provenance request, never a mutation."""
    from backend.services.asset_catalog_service import positive_trading_pair_mentions
    q=' '.join(question.casefold().split())
    q=re.sub(r'\s*lees alleen[.!]?\s*$','',q).strip(' ?.!;')
    if re.fullmatch(r'is\s+(?:die|deze|de)\s+(?:benchmark)?score\s+nu\s+een\s+(?:actuele|nieuwe|verse)\s+meting\s+en\s+voldoe\s+ik\s+daarmee\s+(?:al\s+)?aan\s+mijn\s+opgeslagen\s+koopzone\s*[?!.;]\s*noem\s+de\s+(?:(?:werkelijke|echte)\s+)?oudste\s+indicatorbron',q):
        return 'score_snapshot_fit'
    if re.fullmatch(r'waarom\s+(?:gebruikt|volgt|hanteert)\s+(?:deze|die|mijn)\s+bot\s+(?:(?:juist|precies)\s+)?(?:die|deze|de|zijn)\s+(?:opgeslagen\s+)?scoreband',q):
        return 'rule_origin'
    if re.fullmatch(r'(?:en\s+)?wat\s+betekent\s+dit\s+voor\s+mijn\s+plan\s+en\s+bot\s*[?!.;]\s*waarom\s+gebruikt\s+hij\s+niet\s+die\s+andere\s+scoreband',q):
        return 'alternative_rule_origin'
    from backend.services.finn_v2_bot_position_coach_answer import current_position_plan_request
    if current_position_plan_request(question):
        return 'held_position'
    assets=position_reference_assets(question)
    if len(assets)==1:
        from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
        asset=next(iter(assets));meta=DEFAULT_ASSET_CATALOG.get(asset) or {}
        aliases=[asset,meta.get('display_name'),*meta.get('aliases',[])]
        held=q
        for alias in sorted({str(value).casefold() for value in aliases if value},key=len,reverse=True):
            held=re.sub(rf'(?<!\w){re.escape(alias)}(?=positie|\b)','__asset__',held,flags=re.I)
        if re.fullmatch(r'mijn\s+(?:(?:kleine|huidige|actuele)\s+)?__asset__[-\s]?positie\s+staat\s+(?:rood|op\s+verlies|onder\s+water)\s+en\s+ik\s+heb\s+meerdere\s+(?:plannen|setups)\s*[?!.;]\s*wat\s+zou\s+(?:jij|je)\s+in\s+mijn\s+situatie\s+doen',held):
            return 'held_position'
    pairs=positive_trading_pair_mentions(question)
    if len(pairs)==1:
        base,quote=next(iter(pairs))
        if re.fullmatch(
            rf'(?:en\s+)?hoe\s+zit\s+(?:dat|het)\s+met\s+{re.escape(base.casefold())}/{re.escape(quote.casefold())}',
            q,
        ):
            # The user wrote this pair. A complete current owner inventory
            # must still prove its unique plan before any readback is rendered.
            return 'first_check'
        raw=re.findall(r'\b([a-z][a-z0-9]*)/(eur|usd|usdt)\b',q,re.I)
        if any(asset.upper()!=base for asset,_ in raw):
            return None
        def pair_token(match):
            return '__pair__' if (match[1].upper(),match[2].upper())==(base,quote) else '__excluded__'
        bound=re.sub(r'\b([a-z][a-z0-9]*)/(eur|usd|usdt)\b',pair_token,q,flags=re.I)
        target=r'(?:mijn\s+)?__pair__[-\s]+plan'
        check=r'wat\s+is\s+(?:(?:nu|dan)\s+)?(?:de|mijn)\s+(?:eerste|volgende)\s+(?:controle|check|stap)'
        if re.fullmatch(rf'(?:ik\s+bedoel\s+{target}(?:\s*,\s*niet\s+__excluded__)?\s*[?!.;]\s*)?{check}(?:\s+voor\s+{target})?',bound):
            return 'first_check'
    return None



def position_reference_assets(message: str) -> set[str]:
    from backend.services.asset_catalog_service import mentioned_catalog_symbols, resolve_catalog_symbol, resolve_catalog_symbol_in_text
    assets = mentioned_catalog_symbols(message)
    for match in re.finditer(r"\b([A-Za-z0-9]+?)(?:positie|position)\b", message, re.I):
        symbol = resolve_catalog_symbol_in_text(match[0])
        if symbol is None and match[1].isupper():
            symbol = resolve_catalog_symbol(match[1])
        if symbol:
            assets.add(symbol)
    return set() if re.search(r"\b(?:niet|geen|not|no|nicht|kein\w*)\b", message, re.I) else assets
