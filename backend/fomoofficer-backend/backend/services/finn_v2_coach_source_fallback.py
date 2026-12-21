"""Source-bound recovery for a read-only, single-asset coach answer.

This is used when a model answer misses a required source fact or fails
source-moment verification. It reports the current turn's owner-scoped reads
separately and never invents a trade recommendation or treats a missing read
as a current value.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from datetime import datetime, timezone
import re
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG, positive_trading_pair_mentions
from backend.services.finn_v2_tool_adapters.display_source_moment import display_source_moment
from backend.services.finn_v2_paper_position_answer import asks_about_bot_decision
from backend.services.finn_v2_profile_readback import _NL_VALUES
from backend.services.finn_v2_verified_setup_reference import portfolio_value_cost_read_question


def asks_about_bot_plan_lineage(question: str) -> bool:
    if re.search(r"\b(?:alle|drie|meerdere)\b[^.!?]{0,80}\bsetups\b|\bper\s+setup\b", question, re.I):
        return False
    return bool(re.search(
        r"\b(?:gekoppeld|koppeling|relatie|(?:hoort|horen)\s+bij|verbonden\s+met|"
        r"gebruikt|draait(?:\s+op)?)\b",
        question, re.I,
    ) and re.search(r"\b(?:bot\w*|paper[-\s]?bot)\b", question, re.I)
        and re.search(r"\b(?:setup|strategie|strategy|plan|scoreband|scorevoorwaarde\w*)\b", question, re.I))


def asks_about_bot_status(question: str) -> bool:
    return bool(re.search(r"\b(?:bot[-\s]?status|status)\b", question, re.I))


def _source_moment(value: Any, user_time_zone: str | None) -> str | None:
    instant = display_source_moment(value)
    if isinstance(instant, str):
        try:
            instant = datetime.fromisoformat(instant.replace("Z", "+00:00"))
        except ValueError:
            return None
    if not isinstance(instant, datetime):
        return None
    try:
        zone = ZoneInfo(user_time_zone) if user_time_zone else timezone.utc
    except (ZoneInfoNotFoundError, TypeError, ValueError):
        zone = timezone.utc
    return instant.replace(tzinfo=instant.tzinfo or timezone.utc).astimezone(zone).strftime("%Y-%m-%d %H:%M:%S %Z")


def _number(value: Any) -> str | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not number.is_finite():
        return None
    return format(number.normalize(), "f").replace(".", ",")


def _money(value: Any) -> str | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not number.is_finite():
        return None
    return format(number.quantize(Decimal("0.01")), ".2f").replace(".", ",")


def _has_overprecise_euro_amount(answer: str) -> bool:
    for match in re.finditer(r"€\s*\d[\d.,]*", answer):
        value = match.group().lstrip("€ ")
        separator = max(value.rfind("."), value.rfind(","))
        fractional_digits = len(value) - separator - 1
        if separator >= 0 and fractional_digits > 2 and not (
            fractional_digits == 3 and separator <= 3 and value.count(".") + value.count(",") == 1
        ):
            return True
    return False


def _asks_personal_risk_explanation(question: str) -> bool:
    """The existing coaching question asks how advice relates to owner risk."""
    return bool(
        re.search(r"\b(?:voorzichtig\w*|conservatief|risicostijl|risicoprofiel|handelsstijl)\b",
                  question, re.I)
        and (re.search(r"\bwaarom\b", question, re.I)
             or re.search(r"\bhoe\b.*\b(?:past|aansluit|sluit)\b", question, re.I)
             or re.search(r"\b(?:past|sluit)\b.*\b(?:bij|aan)\b", question, re.I))
    )


def _rows(evidence: tuple[dict[str, Any], ...], scope: str, asset: str) -> list[dict[str, Any]]:
    """Return the last completed read for this scope and asset in the turn.

    The Responses loop may reread the same source several times. Counting
    those copies as separate bots, reports or portfolios creates false
    ambiguity and suppresses the source-bound recovery.
    """
    rows = []
    for item in evidence:
        if item.get("scope") != scope or item.get("status") != "completed":
            continue
        data = item.get("data")
        if not isinstance(data, dict):
            continue
        # Closed-trade reflections share this scope but are a different
        # projection. They cannot supersede a completed bot-decision read.
        # An explicit empty decision list is still authoritative.
        if scope == "read_review_history" and "latest_bot_decisions" not in data:
            continue
        symbol = str(data.get("symbol") or data.get("asset") or item.get("asset") or "").upper()
        if symbol and symbol.split("/", 1)[0] != asset:
            continue
        rows.append(data)
    return rows[-1:]


def _all_portfolio_views(evidence):
    # Valuation admissibility must inspect every completed observation. The
    # usual display helper above intentionally selects a last read, which is
    # insufficient to detect an earlier contradictory status or clock.
    return [item["data"] for item in evidence
            if item.get("scope") == "read_portfolio" and item.get("status") == "completed"
            and isinstance(item.get("data"), dict)]


def _requested_pair_scope(question: str, asset: str) -> tuple[str | None, bool]:
    pairs = {f"{base}/{quote}" for base, quote in positive_trading_pair_mentions(question)
             if base == asset}
    raw_pair = bool(re.search(rf"\b{re.escape(asset)}/[A-Z0-9]+\b", question, re.I))
    if (len(pairs) > 1 or raw_pair and not pairs
            or any(pair.split('/', 1)[1] not in {"EUR", "USD", "USDT"} for pair in pairs)):
        return None, False
    return next(iter(pairs), None), True


def exact_pair_read_evidence(
    evidence: tuple[dict[str, Any], ...], asset: str, question: str,
) -> tuple[dict[str, Any], ...] | None:
    """Select an explicit instrument without quote-filtering account context.

    This is selection of real completed rows, never a new/fabricated read.
    A later sibling-quote read cannot supersede the requested market.
    """
    pair, valid = _requested_pair_scope(question, asset)
    if not valid:
        return None
    if pair is None:
        return evidence
    quote = pair.split("/", 1)[1]
    catalog = DEFAULT_ASSET_CATALOG.get(asset) or {}
    crypto = catalog.get("asset_class") == "crypto"
    scopes = {"read_active_asset", "read_active_setup", "read_linked_strategy",
              "read_asset_scores", "read_setup_market_matches", "read_market_snapshot", "read_linked_bot"}
    def matches(item):
        data = item.get("data")
        if not isinstance(data, dict):
            return False
        symbol = str(data.get("symbol") or item.get("asset") or "").upper()
        if (symbol != asset or str(data.get("quote_currency") or "").upper() != quote
                or (crypto and str(data.get("pair") or "").upper() != pair)
                or (not crypto and data.get("pair") not in (None, pair))):
            return False
        market = data.get("market_id")
        return (type(market) is int and market > 0) if crypto else (
            catalog.get("asset_class") in {"stock", "etf"} and market is None
            and quote == str(catalog.get("quote_currency") or "").upper())
    candidates = [row for row in evidence if row.get("scope") in scopes
                  and row.get("status") == "completed" and matches(row)]
    # The owned saved plan determines the venue. Without one, require one
    # unambiguous resolved market instead of choosing a venue by read order.
    anchors = [row for row in candidates if row.get("scope") == "read_active_setup"]
    if not anchors:
        anchors = [row for row in candidates if row.get("scope") == "read_active_asset"] or candidates
    markets = {row["data"].get("market_id") for row in anchors}
    if len(markets) > 1:
        return None
    market = next(iter(markets)) if markets else None
    parents = {row["data"].get("setup_id") for row in candidates
               if row.get("scope") == "read_active_setup"
               and row["data"].get("market_id") == market
               and type(row["data"].get("setup_id")) is int}
    def linked_to_exact_parent(row):
        data = row.get("data") or {}
        return (row.get("scope") == "read_linked_strategy"
                and row.get("status") == "completed" and isinstance(data, dict)
                and len(parents) == 1 and type(data.get("setup_id")) is int
                and data["setup_id"] in parents
                and (data.get("market_id") is None
                     or type(data["market_id"]) is int)
                and str(data.get("symbol") or row.get("asset") or "").upper() == asset
                and all(data.get(key) is None or data[key] == expected
                        for key, expected in (("pair", pair), ("quote_currency", quote),
                                              ("market_id", market))))
    strategy_parents = {(row["data"].get("strategy_id"), row["data"].get("setup_id"))
                        for row in evidence if linked_to_exact_parent(row)
                        and type(row["data"].get("strategy_id")) is int}
    def legacy_stock_bot_parent(row):
        data = row.get("data") or {}
        return (catalog.get("asset_class") in {"stock", "etf"}
                and row.get("scope") == "read_linked_bot" and row.get("status") == "completed"
                and isinstance(data, dict) and len(parents) == 1
                and type(data.get("setup_id")) is int and data["setup_id"] in parents
                and type(data.get("strategy_id")) is int
                and (data["strategy_id"], data["setup_id"]) in strategy_parents
                and data.get("symbol") == asset and data.get("market_id") is None
                and data.get("pair") in (None, pair) and data.get("quote_currency") in (None, quote))
    return tuple(row for row in evidence if row.get("scope") not in scopes
                 or row.get("status") == "completed" and matches(row)
                 and row["data"].get("market_id") == market
                 or linked_to_exact_parent(row) or legacy_stock_bot_parent(row))


def _selected_setup_sources_match(
    evidence: tuple[dict[str, Any], ...], asset: str, question: str,
    topics: tuple[str, ...], selected_setup_id: int,
    *, inventory_setup: dict[str, Any] | None = None,
) -> bool:
    """Keep every claim in a selected-plan answer on the same saved market."""
    setups = [item.get("data") for item in evidence
              if item.get("scope") == "read_active_setup"
              and item.get("status") == "completed"]
    if not setups and inventory_setup is not None:
        setups = [inventory_setup]
    if not setups or any(not isinstance(row, dict) for row in setups):
        return False
    requested_pair, valid_scope = _requested_pair_scope(question, asset)
    if not valid_scope:
        return False
    pair = requested_pair or str(setups[0].get("pair") or "").upper()
    market_id = setups[0].get("market_id")
    name = setups[0].get("name")
    catalog = DEFAULT_ASSET_CATALOG.get(asset) or {}
    asset_class = str(catalog.get("asset_class") or "").lower()
    expected_quote = str(catalog.get("quote_currency") or "").upper()
    if asset_class == "crypto":
        valid_market = type(market_id) is int
    elif asset_class in {"stock", "etf"}:
        valid_market = market_id is None and pair == f"{asset}/{expected_quote}"
    else:
        valid_market = False
    if (not valid_market or not pair.startswith(f"{asset}/") or
            not isinstance(name, str) or not name.strip()):
        return False
    if any(type(row.get("setup_id")) is not int
           or row["setup_id"] != selected_setup_id
           or row.get("market_id") != market_id
           or str(row.get("pair") or "").upper() != pair
           or row.get("name") != name for row in setups):
        return False
    # A short choice was offered from the owner inventory just before this
    # read. Do not silently switch to a renamed or re-bound setup if that row
    # changed between the choice and the selected lookup.
    for item in evidence:
        if item.get("status") != "completed" or not isinstance(item.get("data"), dict):
            continue
        row = item["data"]
        if item.get("scope") == "read_active_asset":
            if (str(row.get("symbol") or "").upper() != asset
                    or str(row.get("quote_currency") or "").upper() != pair.split("/", 1)[1]
                    or row.get("market_id") != market_id
                    or (asset_class == "crypto" and str(row.get("pair") or "").upper() != pair)
                    or (asset_class in {"stock", "etf"} and row.get("pair") is not None)):
                return False
        if item.get("scope") == "read_saved_setup_inventory":
            chosen = [entry for entry in row.get("setups") or []
                      if isinstance(entry, dict) and entry.get("setup_id") == selected_setup_id]
            if (len(chosen) != 1 or chosen[0].get("name") != name
                    or chosen[0].get("market_id") != market_id
                    or str(chosen[0].get("symbol") or "").upper() != asset
                    or str(chosen[0].get("quote_currency") or "").upper()
                    != pair.split("/", 1)[1]
                    or chosen[0].get("pair") not in (None, pair)):
                return False
    for topic, scope in (("score", "read_asset_scores"), ("quote", "read_market_snapshot")):
        if topic not in topics:
            continue
        for item in evidence:
            if item.get("scope") != scope or item.get("status") != "completed":
                continue
            row = item.get("data")
            if (not isinstance(row, dict) or row.get("market_id") != market_id
                    or str(row.get("symbol") or "").upper() != asset
                    or (asset_class == "crypto" and str(row.get("pair") or "").upper() != pair)
                    or (asset_class in {"stock", "etf"} and row.get("pair") not in (None, pair))
                    or str(row.get("quote_currency") or "").upper() != pair.split("/", 1)[1]):
                return False
    if "portfolio" in topics:
        portfolios = [item for item in evidence
                      if item.get("scope") == "read_portfolio"
                      and item.get("status") == "completed"]
        if not portfolios or any(
            item.get("asset") or not isinstance(item.get("data"), dict)
            or _account_snapshot_facts(item["data"]).get("environment") != "paper"
            or not isinstance(item["data"].get("bots"), list)
            or not isinstance(item["data"].get("global"), dict)
            or item["data"]["global"].get("currency") != "EUR"
            for item in portfolios
        ):
            return False
    return True


def _selected_graph_raw_identity_conflicts(raw_evidence, setup, scoped_evidence, topics):
    """Do not hide a contradictory same-ID node behind explicit-pair filtering."""
    sid = setup.get('setup_id')
    strategies = [item['data'] for item in scoped_evidence
        if item.get('scope') == 'read_linked_strategy' and item.get('status') == 'completed'
        and isinstance(item.get('data'), dict) and item['data'].get('setup_id') == sid]
    bots = [item['data'] for item in scoped_evidence
        if item.get('scope') == 'read_linked_bot' and item.get('status') == 'completed'
        and isinstance(item.get('data'), dict) and item['data'].get('setup_id') == sid]
    strategy_ids = {row.get('strategy_id') for row in strategies if type(row.get('strategy_id')) is int}
    bot_ids = {row.get('bot_id') for row in bots if type(row.get('bot_id')) is int}
    instrument = {key: setup.get(key) for key in ('symbol', 'pair', 'quote_currency', 'market_id')}
    def contradicts(row, expected):
        return any(key in row and row[key] is not None and expected.get(key) is not None
                   and (type(row[key]) is not type(expected[key]) or row[key] != expected[key])
                   for key in expected)
    for item in raw_evidence:
        if item.get('status') != 'completed' or not isinstance(item.get('data'), dict):
            continue
        scope, data = item.get('scope'), item['data']
        if scope == 'read_active_setup' and data.get('setup_id') == sid:
            if contradicts(data, {**instrument, 'setup_id': sid, 'name': setup.get('name')}):
                return True
        elif scope == 'read_saved_setup_inventory':
            for parent in data.get('setups') or []:
                if isinstance(parent, dict) and parent.get('setup_id') == sid and contradicts(
                        parent, {**instrument, 'setup_id': sid, 'name': setup.get('name')}):
                    return True
        elif scope == 'read_linked_strategy' and data.get('strategy_id') in strategy_ids:
            if contradicts(data, {**instrument, 'setup_id': sid}):
                return True
        elif 'bot' in topics and scope in {'read_linked_bot', 'read_bot_status'} and data.get('bot_id') in bot_ids:
            if contradicts(data, {**instrument, 'setup_id': sid,
                                  'strategy_id': next(iter(strategy_ids)) if len(strategy_ids) == 1 else None}):
                return True
        elif 'bot' in topics and scope == 'read_portfolio':
            for bot in data.get('bots') or []:
                if isinstance(bot, dict) and bot.get('bot_id') in bot_ids and contradicts(
                        bot, {**instrument, 'setup_id': sid,
                              'strategy_id': next(iter(strategy_ids)) if len(strategy_ids) == 1 else None}):
                    return True
    return False


def _selected_setup_bot_ids(
    evidence: tuple[dict[str, Any], ...], asset: str, selected_setup_id: int,
) -> set[int]:
    portfolios = _rows(evidence, "read_portfolio", asset)
    return {bot["bot_id"] for portfolio in portfolios
            for bot in portfolio.get("bots") or []
            if isinstance(bot, dict) and bot.get("is_live") is False
            and str(bot.get("symbol") or "").upper().split("/", 1)[0] == asset
            and type(bot.get("setup_id")) is int and bot["setup_id"] == selected_setup_id
            and type(bot.get("bot_id")) is int}


def _bot_row(question: str, evidence: tuple[dict[str, Any], ...], asset: str,
             *, selected_setup_id: int | None = None) -> dict[str, Any] | None:
    portfolios = _rows(evidence, "read_portfolio", asset)
    bots = portfolios[0].get("bots") or [] if portfolios else []
    active_requested = bool(re.search(r"\bactieve\s+" + re.escape(asset) + r"\s+Paper[-\s]?bot\b", question, re.I))
    matching = [bot for bot in bots if isinstance(bot, dict) and bot.get("is_live") is False
                and (not active_requested or bot.get("is_active") is True)
                and str(bot.get("symbol") or "").upper().split("/", 1)[0] == asset]
    owner_matching=list(matching)
    generic_actor_unique=len(owner_matching)==1
    if selected_setup_id is not None:
        generic_actor_unique=sum(type(bot.get('setup_id')) is int and bot['setup_id']==selected_setup_id for bot in owner_matching)==1
        if not _selected_setup_sources_match(evidence, asset, question, (), selected_setup_id):
            return None
        strategies = _rows(evidence, "read_linked_strategy", asset)
        linked = _rows(evidence, "read_linked_bot", asset)
        if (len(strategies) != 1 or len(linked) != 1
                or type(strategies[0].get("strategy_id")) is not int
                or linked[0].get("setup_id") != selected_setup_id
                or linked[0].get("strategy_id") != strategies[0]["strategy_id"]
                or type(strategies[0].get("setup_id")) is not int
                or strategies[0]["setup_id"] != selected_setup_id
                or strategies[0]["strategy_id"] <= 0
                or type(linked[0].get("setup_id")) is not int
                or type(linked[0].get("strategy_id")) is not int
                or type(linked[0].get("bot_id")) is not int or linked[0]["bot_id"] <= 0
                or linked[0].get("is_live") is not False):
            return None
        setup = _rows(evidence, "read_active_setup", asset)[0]
        if any((row.get("symbol") not in (None, asset)
                or row.get("pair") not in (None, setup.get("pair"))
                or row.get("quote_currency") not in (None, setup.get("quote_currency"))
                or (row.get("market_id") is not None
                    and (row["market_id"] != setup.get("market_id")
                         or type(row["market_id"]) is not type(setup.get("market_id")))))
               for row in (*strategies, *linked)):
            return None
        matching = [bot for bot in matching
                    if type(bot.get("setup_id")) is int and bot["setup_id"] == selected_setup_id
                    and type(bot.get("strategy_id")) is int
                    and bot["strategy_id"] == strategies[0]["strategy_id"]
                    and type(bot.get("bot_id")) is int and bot["bot_id"] == linked[0].get("bot_id")]
    requested_pair, valid_scope = _requested_pair_scope(question, asset)
    if not valid_scope:
        return None
    if requested_pair and asks_about_bot_plan_lineage(question) and not asks_about_bot_decision(question):
        # The compact portfolio projection currently carries only the base
        # symbol. Never infer an exact trading pair from BTC alone.
        matching = [bot for bot in matching if str(
            bot.get("pair") or bot.get("trading_pair") or ""
        ).upper() == requested_pair]
    explicit_ids = {int(value) for value in re.findall(r"\bbot\s*#?\s*(\d+)\b", question, re.I)}
    if explicit_ids:
        if len(explicit_ids) != 1 or re.search(r"\b(?:niet|behalve|zonder)\s+(?:mijn\s+)?bot\s*#?\s*\d+", question, re.I):
            return None
        selected = [bot for bot in matching if bot.get("bot_id") in explicit_ids]
        return selected[0] if len(selected) == 1 else None
    # A generic owner reference can bind the sole owner bot when the fresh
    # decision/status read independently names the same ID. This is not a
    # fallback for a literal, unknown bot name or for multiple owner bots.
    catalog = DEFAULT_ASSET_CATALOG.get(asset) or {}
    aliases = "|".join(re.escape(str(value)) for value in (
        asset, catalog.get("display_name") or asset, *(catalog.get("aliases") or ())))
    generic = re.search(
        rf"\bmijn\s+(?:(?:{aliases})[-\s]?)?(?:weekbot|Paper[-\s]?bot|bot)\b"
        r"(?=\s+(?:toont|kocht|koopt|heeft|had|zegt|wacht|staat|is|en|voor|niet)|[.,!?;:]|$)",
        question, re.I,
    )
    # A resumed "my plan and bot" question is the same owner reference;
    # only a completed question/end keeps a following literal from being ignored.
    generic = generic or re.search(
        r"\bmijn\s+(?:plan|setup)\s+en\s+bot\b(?=\s*(?:\?|$))", question, re.I,
    )
    generic = generic or (selected_setup_id is not None and re.search(
        rf"\bmijn\s+(?:(?:{aliases})(?:/(?:EUR|USD|USDT))?[-\s]+)?"
        r"(?:plan|setup)\s+en\s+(?:mijn\s+)?bot(?:voorstel)?\b"
        r"(?=\s*(?:[?!.;]|$))", question, re.I,
    ))
    if selected_setup_id is not None:
        from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target
        setup = _rows(evidence, "read_active_setup", asset)[0]
        parent = position_plan_inventory_target(question, {"results": list(evidence)}, asset=asset,
                                                quote=str(setup.get("quote_currency") or ""))
        position_bound=bool(parent and parent["setup_id"] == selected_setup_id
                                  and len(matching) == 1 and parent["bot_id"] == matching[0].get("bot_id"))
        generic_actor_unique=generic_actor_unique or position_bound
        generic = generic or position_bound
        if not parent and len(matching) == 1:
            from backend.services.finn_v2_bot_position_coach_answer import current_position_plan_request
            from backend.services.finn_v2_guided_read_scope import _inventory_projection_conflicts
            portfolios = [item["data"] for item in evidence if item.get("scope") == "read_portfolio"
                          and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
            if (current_position_plan_request(question) and portfolios
                    and not _inventory_projection_conflicts(evidence)
                    and all(_account_snapshot_facts(data).get("environment") == "paper"
                            and _account_snapshot_facts(data) == _account_snapshot_facts(portfolios[0]) for data in portfolios)):
                certificate = _paper_inventory_parent(evidence, portfolios[0].get("bots"),
                    selected_setup_id=selected_setup_id, selected_bot_id=matching[0].get("bot_id"), allow_scoped_inventory=True)
                generic = generic or bool(certificate and certificate.get("setup_id") == selected_setup_id)
    if generic and len(matching) == 1 and generic_actor_unique:
        bot = matching[0]
        histories = _rows(evidence, "read_review_history", asset)
        decisions = [row for data in histories for row in data.get("latest_bot_decisions") or []
                     if isinstance(row, dict) and row.get("bot_id") == bot.get("bot_id")]
        if len(decisions) == 1 and not re.search(
            r"\b(?:niet|behalve|zonder)\s+(?:mijn\s+)?(?:bot|weekbot|Paper[-\s]?bot)\b", question, re.I
        ) and (not requested_pair or str(decisions[0].get("pair") or "").upper() == requested_pair):
            return bot
    # A bot-focused answer must bind the name the user actually named. A
    # singleton BTC portfolio is not proof that it is the bot in the question.
    normalized_question = " ".join(question.split())
    requested_clause = re.split(
        r"\blees\s+alleen\b|\bwijzig\s+geen\b", normalized_question,
        maxsplit=1, flags=re.I,
    )[0]
    # A negated order is still a request about this bot. Keep negated bot
    # identity exclusions fail closed, but do not discard the trade reason.
    identity_clause = re.sub(
        r"\bgeen\s+(?:paper[-\s]?)?order(?:\s+geplaatst)?\b|"
        r"\bniet\s+gekocht\b|\bkocht\b[^.!?]{0,80}\bniet\b",
        "", requested_clause, flags=re.I,
    )
    if (re.search(r"\b(?:niet|geen|behalve)\b", identity_clause, re.I)
            or len(re.findall(r"\bbot\b", requested_clause, re.I)) != 1):
        return None
    named = [bot for bot in matching if str(bot.get("name") or "").strip()
             and re.search(
                 rf"(?<!\w){re.escape(' '.join(str(bot['name']).split()))}"
                 r"(?=\s+(?:voor|in|met|en|van|bij|op|uit)\b|"
                 r"\s+(?:geen\s+(?:paper[-\s]?)?order|"
                 r"heeft\s+geen\s+(?:paper[-\s]?)?order|"
                 r"niet\s+gekocht|kocht\s+niet)\b|[.,!?;:]|$)",
                 normalized_question, re.I,
             )]
    generic_reference = re.search(
        rf"\b(?:mijn|de)\s+(?:(?:actieve|bestaande|huidige)\s+)?{re.escape(asset)}\s+Paper[-\s]?bot\b"
        r"(?=\s+(?:voor|in|met|en|van|bij|op|uit|volgens|geen|niet|"
        r"heeft|had|is|was|wacht|kocht|koop|gekoppeld)\b|[.,!?;:]|$)",
        requested_clause, re.I,
    )
    if generic_reference:
        # A generic label can equal a literal saved bot name. It still does
        # not select that bot when another Paper-bot shares the asset.
        return matching[0] if len(matching) == 1 and generic_actor_unique else None
    if len(named) == 1:
        return named[0]
    if named or len(matching) != 1:
        return None
    return None


def _bot_status_fact(
    question: str, evidence: tuple[dict[str, Any], ...], asset: str,
    selected_bot: dict[str, Any] | None, user_time_zone: str | None,
) -> tuple[str | None, str | None]:
    if selected_bot is not None and asks_about_bot_plan_lineage(question) and not asks_about_bot_decision(question):
        portfolios = _rows(evidence, "read_portfolio", asset)
        status = selected_bot.get("operational_status")
        at = portfolios[0].get("read_at") if portfolios else None
    else:
        statuses = _rows(evidence, "read_bot_status", asset)
        row = (statuses[0] if len(statuses) == 1
               and (selected_bot is None or str(statuses[0].get("bot_id")) == str(selected_bot.get("bot_id")))
               else {})
        status, at = row.get("operational_status"), row.get("read_at")
    if status not in {"active", "paused"}:
        return None, None
    return str(status), _source_moment(at, user_time_zone)


def _bot_evidence_consistent(
    question: str, evidence: tuple[dict[str, Any], ...], asset: str,
    *, selected_setup_id: int | None = None,
) -> bool:
    bot = _bot_row(question, evidence, asset, selected_setup_id=selected_setup_id)
    if bot is None or bot.get("bot_id") is None:
        return False
    if asks_about_bot_plan_lineage(question) and not asks_about_bot_decision(question):
        if (re.search(r"positie|position|portefeuille|portfolio", question, re.I)
                and re.search(r"\b(?:plan\w*|setup\w*|strategie\w*)\b", question, re.I)):
            # A position-to-plan explanation must not borrow a sibling plan's
            # conditions. Pure parent-name/status lookup still uses the
            # portfolio's IDs independently of an unrelated active setup.
            setups = _rows(evidence, "read_active_setup", asset)
            if setups and any(type(row.get("setup_id")) is not int
                              or row["setup_id"] != bot.get("setup_id") for row in setups):
                return False
        # The same owner-bound portfolio row proves both parent IDs and bot
        # status. A separate status read has no resolved bot selector here.
        if asks_about_bot_status(question):
            portfolios = _rows(evidence, "read_portfolio", asset)
            return bool(portfolios and bot.get("operational_status") in {"active", "paused"}
                        and _source_moment(portfolios[0].get("read_at"), None))
        return True
    bot_id = str(bot["bot_id"])
    statuses = _rows(evidence, "read_bot_status", asset)
    status_requested = asks_about_bot_status(question)
    if status_requested and (len(statuses) != 1
                             or not _source_moment(statuses[0].get("read_at"), None)
                             or statuses[0].get("operational_status") not in {"active", "paused"}):
        return False
    if statuses and str(statuses[0].get("bot_id")) != bot_id:
        return False
    if statuses and statuses[0].get("is_live") is True:
        return False
    setups = _rows(evidence, "read_active_setup", asset)
    if setups and bot.get("setup_id") is not None and any(
        row.get("setup_id") != bot["setup_id"] for row in setups
    ):
        return False
    histories = _rows(evidence, "read_review_history", asset)
    decisions = [row for data in histories for row in data.get("latest_bot_decisions") or []
                 if isinstance(row, dict)
                 and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset
                 and str(row.get("bot_id")) == bot_id]
    if asks_about_bot_decision(question) and len(decisions) != 1:
        return False
    if len(decisions) > 1 or any(row.get("is_live") is True for row in decisions):
        return False
    pair, valid_scope = _requested_pair_scope(question, asset)
    if not valid_scope:
        return False
    if pair and (len(decisions) != 1 or
                 str(decisions[0].get("pair") or "").upper() != pair):
        return False
    return True



_ALTERNATIVE_PLAN = re.compile(
    r"\bander\w*\b[^.!?]{0,40}\b(?:plan|setup|scoreband|scoregrens|scorevoorwaarden)\b", re.I,
)

def _requires_bound_bot(question: str, topics: tuple[str, ...]) -> bool:
    return "bot" in topics and (
        asks_about_bot_decision(question)
        or ("setup" in topics and bool(_ALTERNATIVE_PLAN.search(question)))
        or (set(topics) == {"setup", "bot"} and asks_about_bot_plan_lineage(question))
        or ("setup" in topics and "portfolio" in topics and bool(re.search(
            r"positie|position", question, re.I)))
        or ("portfolio" in topics and bool(re.search(
            r"\b(?:bot[-\s]?status|botbudget|budgetlimiet|botbudgetlimiet|paper[-\s]?holdbesluit)\b",
            question, re.I,
        )))
    )


def _inventory_sources_conflict(evidence,asset):
    groups={}
    for item in evidence:
        data=item.get("data")
        if (item.get("scope")!="read_saved_setup_inventory" or item.get("status")!="completed"
                or not isinstance(data,dict) or data.get("complete") is not True
                or data.get("asset_filter") not in (None,asset)
                or type(data.get("setup_count")) is not int or not isinstance(data.get("setups"),list) or data["setup_count"]!=len(data["setups"])):
            continue
        key=tuple(data.get(field) for field in ("asset_filter","quote_currency_filter","timeframe_filter"))
        if any(value is not None and not isinstance(value,str) for value in key):return True
        if any(not isinstance(row,dict) or type(row.get("setup_id")) is not int for row in data["setups"]):return True
        rows=sorted(data["setups"],key=lambda row:row["setup_id"])
        groups.setdefault(key,[]).append(rows)
    return any(any(rows!=group[0] for rows in group[1:]) for group in groups.values())


def _inventory_conflict_explained(answer):
    return (re.search(r"\bsetup-inventarissen spreken elkaar tegen\b",answer,re.I)
            and re.search(r"\bandere scoreband\b[^.!?\n]{0,100}\bniet\b[^.!?\n]{0,50}\bhuidige regel\b",answer,re.I))


def _verified_alternative_plans(evidence, asset, question, selected_bot):
    """One shared parent proof for comparison coverage and typed recovery."""
    if _inventory_sources_conflict(evidence,asset):
        return []
    setups = _rows(evidence, "read_active_setup", asset)
    strategies = _rows(evidence, "read_linked_strategy", asset)
    # A later filtered reread does not erase the complete
    # same-turn inventory needed to compare another plan.
    inventories = [item["data"] for item in evidence
                   if item.get("scope") == "read_saved_setup_inventory"
                   and item.get("status") == "completed"
                   and isinstance(item.get("data"), dict)
                   and item["data"].get("complete") is True
                   and item["data"].get("asset_filter") == asset
                   and item["data"].get("timeframe_filter") is None][-1:]
    active = setups[0] if len(setups) == 1 else {}
    linked = _rows(evidence, "read_linked_bot", asset)
    linked_parent = linked[0] if len(linked) == 1 else {}
    # A legacy stock/ETF bot has no exchange-market pair on its
    # row. Prove its current parent through the existing catalog-
    # scoped source contract, never through an historical order.
    strategy = strategies[0] if len(strategies) == 1 else {}
    catalog = DEFAULT_ASSET_CATALOG.get(asset) or {}
    legacy_instrument_parent = (
        catalog.get("asset_class") in {"stock", "etf"}
        and linked_parent.get("pair") is None
        and linked_parent.get("market_id") is None
        and linked_parent.get("symbol") == asset
        and strategy.get("symbol") == asset
        and active.get("symbol") == asset
        and strategy.get("quote_currency") == active.get("quote_currency")
        and active.get("quote_currency") == catalog.get("quote_currency")
        and strategy.get("strategy_id") == selected_bot.get("strategy_id")
        and strategy.get("setup_id") == active.get("setup_id")
        and strategy.get("market_id") is None
        and strategy.get("pair") == active.get("pair")
        and type(active.get("setup_id")) is int
        and _selected_setup_sources_match(
            evidence, asset, question, ("setup",), active["setup_id"]))
    parent_verified = (active.get("setup_id") == selected_bot.get("setup_id")
                       and active.get("setup_id") is not None
                       and linked_parent.get("bot_id") == selected_bot.get("bot_id")
                       and linked_parent.get("setup_id") == active.get("setup_id")
                       and linked_parent.get("strategy_id") == selected_bot.get("strategy_id")
                       and active.get("market_id") == linked_parent.get("market_id")
                       and (active.get("pair") == linked_parent.get("pair")
                            or legacy_instrument_parent)
                       and bool(active.get("pair")))
    return [{**row, "name": row.get("name") if isinstance(row.get("name"), str) else None}
            for inventory in inventories if parent_verified
                    and inventory.get("complete") is True
                    and inventory.get("asset_filter") == asset
                    and inventory.get("timeframe_filter") is None
                    for row in inventory.get("setups") or []
                    if isinstance(row, dict) and row.get("symbol") == asset
                    and type(row.get("setup_id")) is int and row["setup_id"] > 0
                    and row.get("setup_id") != selected_bot.get("setup_id")
                    and row.get("pair") == active.get("pair") and active.get("pair")
                    and row.get("market_id") == active.get("market_id")]


def _unqualified_saved_conditions_denied(paragraph: str) -> bool:
    """Keep a missing execution rule separate from an existing score condition."""
    condition = r"(?:(?:benchmark(?:score)?|score)[-\s]?)?voorwaard\w*"
    stored = r"(?:opgeslagen|vastgelegd|bewaard|ingesteld|geregistreerd)"
    patterns = (
        rf"\b{condition}\b[^.!?]{{0,160}}?\b(?:niet|geen)\b[^.!?]{{0,60}}?\b{stored}\b",
        rf"\bgeen\b[^.!?]{{0,50}}?\b{condition}\b[^.!?]{{0,60}}?\b{stored}\b",
        rf"\bgeen\b[^.!?]{{0,50}}?\b{stored}\b[^.!?]{{0,50}}?\b{condition}\b",
    )
    for denial in re.finditer("|".join(patterns), paragraph, re.I):
        # Qualifiers apply only to this claim. An earlier 'extra' must not
        # hide a second general denial after a semicolon or sentence.
        boundary = max(paragraph.rfind(mark, 0, denial.start()) for mark in ";.!?") + 1
        clause = paragraph[max(boundary, denial.start() - 50):denial.end()]
        if not re.search(
            rf"\b(?:extra|aanvullende|overige|uitvoerings|instap|uitstap)\s+"
            rf"(?:\w+\s+){{0,2}}{condition}\b", clause, re.I,
        ):
            return True
    return False


def _setup_has_no_score_filter(setup: dict[str, Any]) -> bool:
    condition = setup.get("saved_market_condition") or {}
    return bool(isinstance(condition, dict) and condition.get("kind") == "none"
                and condition.get("effect") == "no_score_filter"
                and all(setup.get(key) is None for key in (
                    "min_benchmark_score", "max_benchmark_score", "min_market_score", "max_market_score",
                    "min_macro_score", "max_macro_score", "min_technical_score", "max_technical_score")))


def _setup_execution_fact_lines(setup: dict[str, Any], strategy: dict[str, Any]) -> list[str]:
    lines = []
    frequency = {"daily": "dagelijkse", "weekly": "wekelijkse", "monthly": "maandelijkse"}.get(setup.get("dca_frequency"))
    if setup.get("dca_trigger_mode") == "calendar" and frequency:
        lines.append(f"- Dit is kalender-DCA met een {frequency} planning.")
    amount, currency = _number(strategy.get("base_amount")), strategy.get("currency")
    if (strategy.get("execution_mode") == "fixed" and amount is not None
            and Decimal(amount.replace(",", ".")) > 0 and currency in {"EUR", "USD", "USDT"}):
        lines.append(f"- Het opgeslagen vaste bedrag is {amount} {currency}.")
    return lines


def coach_source_coverage_gap(
    *, asset: str, topics: tuple[str, ...], evidence: tuple[dict[str, Any], ...],
    answer: str, question: str = "", user_time_zone: str | None = None,
    selected_setup_id: int | None = None,
    strict_current_position_body: bool = False,
) -> str | None:
    """Check that a broad answer includes the saved reason and bot cash it read."""
    original_evidence = evidence
    if selected_setup_id is not None and not _selected_setup_sources_match(
        evidence, asset, question, topics, selected_setup_id,
    ):
        return "selected_setup_sources_mismatch"
    scoped = exact_pair_read_evidence(evidence, asset, question)
    if scoped is None:
        return "requested_market_scope_conflict"
    evidence = scoped
    from backend.services.finn_v2_source_moment_claims import requested_score_pair_supported
    if not requested_score_pair_supported(answer, original_evidence, question=question):
        return "requested_score_pair_conflict"
    bound_bot = _requires_bound_bot(question, topics)
    if bound_bot and not _bot_evidence_consistent(question, evidence, asset, selected_setup_id=selected_setup_id):
        return "bot_evidence_ambiguous"
    selected_bot = _bot_row(question, evidence, asset, selected_setup_id=selected_setup_id) if bound_bot else None
    linked_bot_ids = (_selected_setup_bot_ids(evidence, asset, selected_setup_id)
                      if selected_setup_id is not None else None)
    selected_pair = _requested_pair_scope(question, asset)[0] or (
        str(_rows(evidence, "read_active_setup", asset)[0].get("pair") or "").upper()
        if selected_setup_id is not None else None)
    if (selected_setup_id is not None and bound_bot and
            (selected_bot is None or selected_bot.get("bot_id") not in linked_bot_ids)):
        return "selected_setup_bot_mismatch"
    if ("setup" in topics and selected_bot is not None
            and _ALTERNATIVE_PLAN.search(question)):
        alternatives = _verified_alternative_plans(evidence, asset, question, selected_bot)
        if len(alternatives) == 1:
            alternative = alternatives[0]
            name = str(alternative.get("name") or "").strip()
            if not name and type(alternative.get("setup_id")) is int:
                name = f"setup #{alternative['setup_id']}"
            bounds = [_number(alternative.get(key)) for key in
                      ("min_benchmark_score", "max_benchmark_score")]
            comparable = (all(value is not None for value in bounds)
                          and 0 <= Decimal(bounds[0].replace(',', '.'))
                          <= Decimal(bounds[1].replace(',', '.')) <= 100)
            if not name or name.casefold() not in answer.casefold() or comparable and any(
                    value is not None and not re.search(
                        rf"(?<![\d,]){re.escape(value)}(?![\d,])", answer)
                    for value in bounds):
                return "requested_alternative_plan_missing"
            if comparable:
                for paragraph in answer.split("\n"):
                    about_alternative = (name.casefold() in paragraph.casefold() or _ALTERNATIVE_PLAN.search(paragraph))
                    if about_alternative and _unqualified_saved_conditions_denied(paragraph):
                        return "saved_alternative_conditions_denied"
        elif _inventory_sources_conflict(evidence,asset):
            if not _inventory_conflict_explained(answer):
                return "requested_alternative_inventory_conflict_unexplained"
        elif not re.search(
                r"\b(?:welk|welke)\b[^!?]{0,120}\b(?:plan|setup)\b[^!?]*\?", answer, re.I):
            return "requested_alternative_plan_missing"
    if "setup" in topics and selected_bot is not None and asks_about_bot_plan_lineage(question):
        for key in ("setup", "strategy"):
            expected_id = selected_bot.get("setup_id" if key == "setup" else "strategy_id")
            expected_name = str(selected_bot.get("setup_name" if key == "setup" else "strategy_name") or "").strip()
            if expected_id is None or not expected_name or expected_name.casefold() not in answer.casefold():
                return "bot_plan_lineage_missing"
            label = r"setup|plan" if key == "setup" else r"strategie|strategy"
            for mentioned_id in re.findall(rf"\b(?:{label})\s*(?:#|id\s*)?(\d+)\b", answer, re.I):
                if mentioned_id != str(expected_id):
                    return "bot_plan_lineage_mismatch"
        setup = _rows(evidence, "read_active_setup", asset)
        strategy = _rows(evidence, "read_linked_strategy", asset)
        if (setup and selected_bot.get("setup_id") is not None
                and str(setup[0].get("setup_id") or setup[0].get("id")) != str(selected_bot["setup_id"])
                and str(setup[0].get("name") or "").strip()
                and str(setup[0]["name"]).casefold() in answer.casefold()):
            return "bot_plan_lineage_mismatch"
        if (strategy and selected_bot.get("strategy_id") is not None
                and str(strategy[0].get("strategy_id") or strategy[0].get("id")) != str(selected_bot["strategy_id"])
                and str(strategy[0].get("name") or "").strip()
                and str(strategy[0]["name"]).casefold() in answer.casefold()):
            return "bot_plan_lineage_mismatch"
    if "bot" in topics:
        if asks_about_bot_status(question):
            status, status_at = _bot_status_fact(
                question, evidence, asset, selected_bot, user_time_zone,
            )
            if not status or not re.search(rf"\bbotstatus\b[^.!\n]{{0,70}}\b{re.escape(status)}\b", answer, re.I):
                return "bot_status_missing"
            if status_at and status_at not in answer:
                return "bot_status_read_moment_missing"
        decisions = [row for data in _rows(evidence, "read_review_history", asset)
                     for row in data.get("latest_bot_decisions") or []
                     if isinstance(row, dict)
                     and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset
                     and (linked_bot_ids is None or row.get("bot_id") in linked_bot_ids)
                     and (selected_pair is None or row.get("is_live") is False
                          and str(row.get("pair") or "").upper() == selected_pair)
                     and (not selected_bot or str(row.get("bot_id")) == str(selected_bot.get("bot_id")))]
        if len(decisions) == 1:
            reason = str(decisions[0].get("safety_reason") or "").strip()
            if reason and reason.casefold() not in answer.casefold():
                return "saved_bot_reason_missing"
    if "portfolio" in topics:
        if re.search(r"\b(?:botbudget|budgetlimiet|botbudgetlimiet)\b", question, re.I):
            budget = _money((selected_bot or {}).get("budget_total_eur"))
            if budget is None or not re.search(
                rf"\b(?:botbudget|budgetlimiet|botbudgetlimiet)\b[^.!?]{{0,100}}?€\s*{re.escape(budget)}(?!\d)",
                answer, re.I,
            ):
                return "bot_budget_mismatch"
        if re.search(r"\b(?:belegd|geïnvesteerd|investeerd)\b", question, re.I):
            invested = _money((selected_bot or {}).get("invested_eur"))
            if invested is None or not re.search(
                rf"\b(?:belegd|geïnvesteerd|investeerd)\b[^.!?]{{0,100}}?€\s*{re.escape(invested)}(?!\d)",
                answer, re.I,
            ):
                return "paper_invested_mismatch"
        if _has_overprecise_euro_amount(answer):
            return "money_precision_invalid"
        portfolios = _rows(evidence, "read_portfolio", asset)
        bots = (portfolios[0].get("bots") or []) if len(portfolios) == 1 else []
        matching = ([selected_bot] if selected_bot is not None else
                    [bot for bot in bots if isinstance(bot, dict) and not bot.get("is_live")
                     and str(bot.get("symbol") or "").upper().split("/", 1)[0] == asset
                     and (selected_setup_id is None or
                          type(bot.get("setup_id")) is int and bot["setup_id"] == selected_setup_id)])
        if len(matching) == 1:
            for field, request, label in (
                ("position_value_eur", r"\b(?:positiewaarde|huidige\s+waarde|marktwaarde)\b",
                 r"(?:positiewaarde|huidige\s+waarde|marktwaarde|waarde\s+van[^.!?\n]{0,40}positie)"),
                ("invested_eur", r"\b(?:kostprijs|kostbasis)\b", r"(?:kostprijs|kostbasis|geïnvesteerd\s+bedrag)"),
            ):
                if not re.search(request, question, re.I):
                    continue
                valuation = (_paper_bot_valuation_certificate(_all_portfolio_views(evidence), matching[0].get("bot_id"))
                             if field == "position_value_eur" else None)
                amount = (valuation[0] if valuation else None) if field == "position_value_eur" else _money(matching[0].get(field))
                plain = answer.replace("*", "")
                if amount is not None:
                    if not re.search(rf"{label}[^.!?\n]{{0,120}}?€\s*{re.escape(amount)}(?!\d)", plain, re.I):
                        return f"paper_bot_{field}_missing"
                elif not re.search(rf"{label}[^.!?\n]{{0,120}}(?:niet\s+(?:beschikbaar|verifieerbaar|controleren)|onbekend|ontbreekt)", plain, re.I):
                    return f"paper_bot_{field}_unavailable_unspecified"
            cash = _money(matching[0].get("paper_cash_eur"))
            if cash is not None and not re.search(
                rf"\b(?:botkas|kas\s+van\s+de\s+bot)\b[^.!?]{{0,100}}?€\s*{re.escape(cash)}(?!\d)",
                answer, re.I,
            ):
                return "paper_bot_cash_missing"
            if re.search(r"\b(?:positie|posities|position)\b", question, re.I):
                quantity = _number(matching[0].get("position_qty"))
                if quantity is not None and not re.search(
                    rf"\b{re.escape(quantity)}\s+{re.escape(asset)}\b|\b(?:positie|position)\b[^.!?]{{0,40}}\b{re.escape(quantity)}\b",
                    answer, re.I,
                ):
                    return "paper_bot_position_missing"
        if re.search(r"\b(?:totale|gezamenlijke)\s+Paper[-\s]?kas\b", question, re.I):
            global_cash = _money((portfolios[0].get("global") or {}).get("cash_balance")) if portfolios else None
            account_wide = any(item.get("scope") == "read_portfolio"
                               and item.get("status") == "completed" and not item.get("asset")
                               and item.get("data") is portfolios[0]
                               for item in evidence) if portfolios else False
            if not account_wide or global_cash is None or not re.search(
                rf"\b(?:Paper[-\s]?(?:portefeuille|kas)|totale\s+kas)\b[^.!?]{{0,100}}?€\s*{re.escape(global_cash)}(?!\d)",
                answer, re.I,
            ):
                return "paper_total_cash_mismatch"
    # A personal buy/wait decision about a proved current Paper bot concerns
    # the position it already holds even when the user does not say "positie".
    from backend.services.finn_v2_coach_evidence_plan import personal_plan_advice_request
    from backend.services.finn_v2_bot_subject_claims import positive_bot_ids
    named_bot_ids = positive_bot_ids(question)
    position_bot = selected_bot or _bot_row(
        question, evidence, asset, selected_setup_id=selected_setup_id,
    )
    if (position_bot is not None
            and (not named_bot_ids or named_bot_ids == {position_bot.get("bot_id")})
            and position_bot.get("is_live") is False
            and personal_plan_advice_request(question, named_asset_count=1, read_only=True)):
        portfolios = _rows(evidence, "read_portfolio", asset)
        owned = [bot for data in portfolios for bot in data.get("bots") or []
                 if isinstance(bot, dict) and bot.get("bot_id") == position_bot.get("bot_id")
                 and bot.get("setup_id") == position_bot.get("setup_id")
                 and bot.get("strategy_id") == position_bot.get("strategy_id")
                 and bot.get("is_live") is False]
        if len(owned) == 1 and _number(owned[0].get("position_qty")) not in {None, "0"}:
            quantity = _number(owned[0]["position_qty"])
            valuation = _paper_bot_valuation_certificate(_all_portfolio_views(evidence), position_bot.get("bot_id"))
            value = valuation[0] if valuation else None
            cost = _money(owned[0].get("invested_eur"))
            if not re.search(rf"\b{re.escape(quantity)}\s+{re.escape(asset)}\b", answer, re.I):
                return "personal_existing_position_missing"
            if value is not None and cost is not None:
                # The amount, role, actor and valuation clock form one typed
                # position claim. Seeing both numbers somewhere in the reply
                # cannot certify which one is value versus registered cost.
                expected = (f"- Je huidige positie bij deze Paper-bot is {quantity} {asset}, "
                            f"nu €{value} waard tegenover €{cost} kostprijs.")
                if expected not in answer:
                    return "personal_position_value_cost_unverified"
                valued_at = _source_moment(valuation[1], user_time_zone)
                if valued_at and (f"- Waarderingsbronmoment voor deze positiewaarde: {valued_at}.") not in answer:
                    return "personal_position_valuation_moment_unverified"
            elif value is not None and not re.search(rf"€\s*{re.escape(value)}(?!\d)", answer):
                return "personal_position_value_missing"
            # The complete free answer must have the same proven source body
            # even when value is unavailable. Otherwise a raw old €8 can
            # survive merely because its positive certificate disappeared.
            if strict_current_position_body:
                canonical = render_coach_source_fallback(
                    asset=asset, topics=topics, evidence=evidence, question=question,
                    user_time_zone=user_time_zone, selected_setup_id=selected_setup_id,
                )
                if canonical is None or answer != canonical:
                    return "personal_position_source_body_unverified"
    if re.search(r"\b(?:vervolgstap|wat\s+(?:doe|moet|kan)\s+ik)\b", question, re.I):
        decisions = [row for data in _rows(evidence, "read_review_history", asset)
                     for row in data.get("latest_bot_decisions") or []
                     if isinstance(row, dict)
                     and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset
                     and (linked_bot_ids is None or row.get("bot_id") in linked_bot_ids)
                     and (selected_pair is None or row.get("is_live") is False
                          and str(row.get("pair") or "").upper() == selected_pair)
                     and (not selected_bot or str(row.get("bot_id")) == str(selected_bot.get("bot_id")))]
        reason = str(decisions[0].get("safety_reason") or "") if len(decisions) == 1 else ""
        if "valuta" in reason.casefold() and "koersniv" in reason.casefold() and not re.search(
            r"(?:^|\n)\s*(?:veilige\s+)?vervolgstap\s*:[^\n]*\b(?:controleer|bevestig)\b[^\n]*\bvaluta\b",
            answer, re.I,
        ):
            return "specific_next_step_missing"
    if ("bot" in topics and selected_bot and selected_bot.get("is_live") is False
            and asks_about_bot_decision(question) and not asks_about_bot_plan_lineage(question)
            and not re.search(r"\bPaper\b", answer, re.I)):
        return "bot_environment_missing"
    from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_answer_gap
    if interval_gap := saved_score_condition_answer_gap(question=question, answer=answer, evidence=evidence):
        return interval_gap
    if _asks_personal_risk_explanation(question):
        profiles = _rows(evidence, "read_profile", asset)
        risks = ((profiles[0].get("trader_profile") or {}).get("risk_profiles") or []) if len(profiles) == 1 else []
        setups, scores = _rows(evidence, "read_active_setup", asset), _rows(evidence, "read_asset_scores", asset)
        if ("conservative" in risks and len(setups) == len(scores) == 1
                and setups[0].get("pair") == scores[0].get("pair")
                and setups[0].get("market_id") == scores[0].get("market_id")
                and _number(setups[0].get("min_benchmark_score")) is not None
                and _number(scores[0].get("benchmark_score")) is not None
                and Decimal(str(scores[0]["benchmark_score"])) < Decimal(str(setups[0]["min_benchmark_score"]))
                ):
            # The profile and bot configuration are distinct source roles.
            # Use this freshly rendered owner projection for an explicit
            # "why does this fit my style" answer; a free model sentence may
            # otherwise attach the user's conservative label to a balanced bot.
            canonical = render_coach_source_fallback(
                asset=asset, topics=topics, evidence=evidence, question=question,
                user_time_zone=user_time_zone, selected_setup_id=selected_setup_id,
            )
            if canonical is None or answer != canonical:
                return "personal_risk_reason_missing"
    return None


def render_coach_source_fallback(
    *, asset: str, topics: tuple[str, ...], evidence: tuple[dict[str, Any], ...],
    question: str = "", user_time_zone: str | None = None,
    selected_setup_id: int | None = None,
    hypothetical_score: Decimal | None = None,
    hypothetical_minimum: Decimal | None = None,
    portfolio_bot_id: int | None = None,
) -> str | None:
    """Compose only requested topics from completed reads of the current turn."""
    if not asset or not topics or not evidence:
        return None
    if portfolio_bot_id is not None and (type(portfolio_bot_id) is not int or portfolio_bot_id <= 0 or topics != ("portfolio",)):
        return None
    if selected_setup_id is not None and not _selected_setup_sources_match(
        evidence, asset, question, topics, selected_setup_id,
    ):
        return None
    scoped = exact_pair_read_evidence(evidence, asset, question)
    if scoped is None:
        return None
    evidence = scoped
    bound_bot = _requires_bound_bot(question, topics)
    if bound_bot and not _bot_evidence_consistent(question, evidence, asset, selected_setup_id=selected_setup_id):
        return None
    selected_bot = _bot_row(question, evidence, asset, selected_setup_id=selected_setup_id) if bound_bot else None
    linked_bot_ids = (_selected_setup_bot_ids(evidence, asset, selected_setup_id)
                      if selected_setup_id is not None else None)
    selected_pair = _requested_pair_scope(question, asset)[0] or (
        str(_rows(evidence, "read_active_setup", asset)[0].get("pair") or "").upper()
        if selected_setup_id is not None else None)
    if (selected_setup_id is not None and bound_bot and
            (selected_bot is None or selected_bot.get("bot_id") not in linked_bot_ids)):
        return None
    lines = ([f"Voor je gekozen {selected_pair}-setup geldt:"] if selected_setup_id is not None
             else [f"Volgens de laatst gelezen Paper-portefeuille voor {asset}:" if portfolio_bot_id is not None
                   else f"Ik heb de bronnen voor {asset} afzonderlijk gecontroleerd:"])
    verified = False
    no_score_filter_setup: dict[str, Any] | None = None
    reported_decision_reason: str | None = None
    profile_risk: str | None = None
    profile_behaviors: list[str] = []
    for topic in topics:
        if topic == "profile":
            profiles = _rows(evidence, "read_profile", asset)
            profile = profiles[0].get("trader_profile") if len(profiles) == 1 else None
            if (len(profiles) != 1 or profiles[0].get("has_profile") is not True
                    or not isinstance(profile, dict)):
                lines.append("- Traderprofiel: geen bevestigde voorkeuren beschikbaar voor deze vergelijking.")
                continue
            fields = (("trader_types", "handelsstijl"),
                      ("primary_timeframes", "tijdschalen"),
                      ("risk_profiles", "risico"),
                      ("behavior_flags", "aandachtspunten"))
            parts = []
            for key, label in fields:
                values = profile.get(key)
                if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
                    return None
                if values:
                    parts.append(f"{label}: {', '.join(_NL_VALUES.get(value, value) for value in values)}")
                if key == "risk_profiles" and values:
                    profile_risk = _NL_VALUES.get(values[0], values[0])
                if key == "behavior_flags":
                    profile_behaviors = [_NL_VALUES.get(value, value) for value in values]
            if parts:
                lines.append("- Je opgeslagen profiel noemt " + "; ".join(parts) + ".")
                verified = True
            else:
                lines.append("- Traderprofiel: geen bevestigde stijl of risicovoorkeur opgeslagen.")
        elif topic == "setup":
            setups = _rows(evidence, "read_active_setup", asset)
            strategies = _rows(evidence, "read_linked_strategy", asset)
            if selected_bot is not None and selected_bot.get("setup_id") is not None:
                setup_name = str(selected_bot.get("setup_name") or "").strip()
                strategy_name = str(selected_bot.get("strategy_name") or "").strip()
                if (setup_name and strategy_name and selected_bot.get("strategy_id") is not None):
                    lines.append(f"- Plan: deze bot is gekoppeld aan setup ‘{setup_name}’ en strategie ‘{strategy_name}’.")
                    if _ALTERNATIVE_PLAN.search(question):
                        alternatives = _verified_alternative_plans(evidence, asset, question, selected_bot)
                        if len(alternatives) == 1:
                            alternative = alternatives[0]
                            alternative_name = str(alternative.get("name") or "").strip() or f"setup #{alternative['setup_id']}"
                            lo, hi = (_number(alternative.get(key)) for key in
                                      ("min_benchmark_score", "max_benchmark_score"))
                            if lo is not None and hi is not None and 0 <= Decimal(lo.replace(',', '.')) <= Decimal(hi.replace(',', '.')) <= 100:
                                lines.append(f"- Het andere opgeslagen plan ‘{alternative_name}’ "
                                             f"heeft scoreband {lo}–{hi}; die band bestuurt deze bot niet. "
                                             "Beoordeel een planwijziging bewust, los van de huidige koersdaling.")
                            else:
                                lines.append(f"- Het andere opgeslagen plan ‘{alternative_name}’ "
                                             "heeft geen volledige vergelijkbare scoreband; het vervangt het botplan niet. "
                                             "Welke voorwaarden wil je daarvan vergelijken?")
                        elif _inventory_sources_conflict(evidence,asset):
                            lines.append("- De huidige setup-inventarissen spreken elkaar tegen; ik kan de andere scoreband daardoor niet als huidige regel bevestigen. Deze bot blijft zijn eigen opgeslagen setup volgen. Lees de inventaris opnieuw voordat je de andere voorwaarden vergelijkt.")
                        else:
                            lines.append("- Je noemt ook een ander plan. Welk opgeslagen plan wil je naast dit botplan vergelijken?")
                    verified = True
                else:
                    lines.append("- Plan: de koppeling van deze bot met een setup en strategie is niet volledig verifieerbaar.")
            elif len(setups) == 1 and not bound_bot:
                setup = setups[0]
                name = str(setup.get("name") or "naam onbekend")
                band = ""
                minimum = _number(setup.get("min_benchmark_score"))
                maximum = _number(setup.get("max_benchmark_score"))
                if minimum is not None and maximum is not None:
                    band = f", scoreband {minimum}–{maximum}"
                elif minimum is not None:
                    band = f", scoreondergrens {minimum}"
                elif maximum is not None:
                    band = f", scorebovengrens {maximum}"
                linked = [row for row in strategies
                          if selected_setup_id is None or
                          type(row.get("setup_id")) is int and row["setup_id"] == selected_setup_id]
                strategy = (f"; gekoppelde strategie ‘{linked[0]['name']}’"
                            if len(linked) == 1 and linked[0].get("name") else "")
                lines.append(f"- Plan: opgeslagen setup ‘{name}’{band}{strategy}.")
                if _setup_has_no_score_filter(setup):
                    no_score_filter_setup = setup
                    lines.append("- Deze setup heeft geen opgeslagen scorefilter; toets de overige instap- en risicoregels van dit plan.")
                verified = True
            else:
                lines.append("- Plan: geen eenduidige koppeling tussen deze bot, setup en strategie uitgelezen.")
        elif topic == "score":
            scores = _rows(evidence, "read_asset_scores", asset)
            score = _number(scores[0].get("benchmark_score")) if len(scores) == 1 else None
            if score:
                source = scores[0].get("oldest_indicator_source_observed_at")
                at = _source_moment(source, user_time_zone)
                score_pair = scores[0].get("pair") or f"{asset}/{scores[0].get('quote_currency') or '?'}"
                lines.append(f"- Benchmarkscore voor {score_pair}: {score} volgens de gelezen scorebron"
                             + (f"; oudste indicatorbron {at}." if at else "; bronmoment onbekend."))
                verified = True
            else:
                requested_pair = _requested_pair_scope(question, asset)[0]
                subject = f" voor {requested_pair}" if requested_pair else ""
                lines.append(f"- Benchmarkscore{subject}: geen verifieerbare score uitgelezen." if requested_pair else "- Benchmarkscore: geen verifieerbare actuele score uitgelezen.")
        elif topic == "bot":
            history = _rows(evidence, "read_review_history", asset)
            decisions = [row for data in history for row in data.get("latest_bot_decisions") or []
                         if isinstance(row, dict)
                         and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset
                         and (linked_bot_ids is None or row.get("bot_id") in linked_bot_ids)
                         and (selected_pair is None or row.get("is_live") is False
                              and str(row.get("pair") or "").upper() == selected_pair)
                         and (not selected_bot or row.get("bot_id") is None
                              or str(row.get("bot_id")) == str(selected_bot.get("bot_id")))]
            if len(decisions) == 1:
                decision = decisions[0]
                at = _source_moment(decision.get("decision_at"), user_time_zone)
                reason = str(decision.get("decision_reason") or decision.get("safety_reason") or "").strip()
                reported_decision_reason = reason
                lines.append(
                    f"- Botbeslissing: {decision.get('action') or 'actie onbekend'}"
                    + (" (status: gepland voorstel)"
                       if decision.get("persistence_status") == "planned" else "")
                    + (f" op {at}" if at else " op een onbekend bronmoment")
                    + (f"; opgeslagen reden: {reason.rstrip('.!?')}." if reason else
                       "; geen concrete reden in de gelezen beslissing.")
                )
                portfolio_rows = _rows(evidence, "read_portfolio", asset)
                owner_bots = [bot for data in portfolio_rows for bot in data.get("bots") or []
                              if isinstance(bot,dict) and bot.get("bot_id")==decision.get("bot_id")
                              and bot.get("is_live") is False]
                if len(owner_bots)==1:
                    bot = owner_bots[0]
                    mode = " in handmatige modus" if bot.get("mode")=="manual" else ""
                    status = {"paused":"gepauzeerd","active":"actief"}.get(bot.get("operational_status"))
                    if status:
                        lines.append(f"- Deze Paper-bot staat nu {status}{mode}.")
                    else:
                        lines.append(f"- Dit is een Paper-bot{mode}.")
                    quantity = _number(bot.get("position_qty"))
                    valuation = _paper_bot_valuation_certificate(_all_portfolio_views(evidence), bot.get("bot_id"))
                    value = valuation[0] if valuation else None
                    cost = _money(bot.get("invested_eur"))
                    if quantity is not None:
                        exposure=f"- Je huidige positie bij deze Paper-bot is {quantity} {asset}"
                        if value is not None and cost is not None:
                            exposure+=f", nu €{value} waard tegenover €{cost} kostprijs"
                        elif cost is not None:
                            exposure+=f"; geregistreerde kostprijs €{cost}, actuele positiewaarde niet verifieerbaar"
                        lines.append(exposure+".")
                        if value is not None:
                            valued = _source_moment(valuation[1], user_time_zone)
                            if valued:
                                lines.append(f"- Waarderingsbronmoment voor deze positiewaarde: {valued}.")
                if decision.get("action")=="hold":
                    lines.append("- Dit holdbesluit is een beoordeling, geen uitgevoerde order.")
                if (selected_bot and selected_bot.get("is_live") is False
                        and re.search(r"\b(?:uitgevoerd|gevuld\w*|aankoop|gekocht|order\w*)\b", question, re.I)):
                    fills = [fill for data in history for fill in data.get("paper_fills") or []
                             if isinstance(fill, dict) and fill.get("bot_id") == selected_bot.get("bot_id")
                             and fill.get("symbol") == asset and fill.get("side") == "buy"]
                    if len(fills) == 1:
                        fill = fills[0]
                        quantity = _number(fill.get("filled_qty"))
                        if quantity is not None and Decimal(quantity.replace(',', '.')) > 0:
                            lines.append(f"- Er staat afzonderlijk een gevulde Paper-koop van {quantity} {asset} geregistreerd.")
                            if (type(fill.get("decision_id")) is int
                                    and fill["decision_id"] == decision.get("decision_id")):
                                lines.append("- Die vulling is gekoppeld aan dit opgeslagen besluit.")
                            else:
                                lines.append("- Die order is niet aan dit voorstel gekoppeld; hij bewijst dus niet dat dit voorstel is uitgevoerd.")
                            historic_pair = str(fill.get("pair") or "").upper()
                            if (type(fill.get("market_id")) is int and fill["market_id"] > 0
                                    and re.fullmatch(rf"{re.escape(asset)}/(?:EUR|USD|USDT)", historic_pair)):
                                lines.append(f"- Het vastgelegde historische orderpaar is {historic_pair}.")
                            else:
                                lines.append("- Het historische handelspaar van die aankoop is niet vastgelegd; de huidige waardering bewijst dat paar niet.")
                verified = True
            else:
                lines.append("- Botbeslissing: geen eenduidig opgeslagen besluit uitgelezen.")
            if asks_about_bot_status(question):
                status, status_at = _bot_status_fact(
                    question, evidence, asset, selected_bot, user_time_zone,
                )
                if status and status_at:
                    lines.append(f"- Botstatus: {status}, uitgelezen op {status_at}.")
                    verified = True
                else:
                    lines.append("- Botstatus: huidige status of apart uitleesmoment niet verifieerbaar.")
        elif topic == "report":
            reports = _rows(evidence, "read_latest_report", asset)
            at = _source_moment(reports[0].get("generated_at"), user_time_zone) if len(reports) == 1 else None
            if at:
                lines.append(f"- Dagrapport: momentopname van {at}.")
                verified = True
            else:
                lines.append("- Rapport: geen eenduidig rapportmoment uitgelezen.")
        elif topic == "quote":
            quotes = _rows(evidence, "read_market_snapshot", asset)
            quote = quotes[0] if len(quotes) == 1 else {}
            price = _number(quote.get("price"))
            at = _source_moment(quote.get("source_observed_at") or
                                         quote.get("source_observed_at_utc") or
                                         quote.get("source_at") or quote.get("timestamp"), user_time_zone)
            if price and at:
                currency = str(quote.get("quote_currency") or "").upper()
                lines.append(f"- Koers: {price} {currency}, bronmoment {at}.")
                verified = True
            else:
                lines.append("- Koers: geen actuele koers met controleerbaar bronmoment uitgelezen.")
        elif topic == "portfolio":
            portfolios = _rows(evidence, "read_portfolio", asset)
            portfolio = portfolios[0] if len(portfolios) == 1 else {}
            if portfolio_bot_id is not None and sum(
                    isinstance(bot,dict) and type(bot.get("bot_id")) is int and bot["bot_id"] == portfolio_bot_id
                    for bot in portfolio.get("bots") or []) != 1:
                return None
            global_data = portfolio.get("global") or {}
            cash = _money(global_data.get("cash_balance"))
            at = _source_moment(portfolio.get("read_at"), user_time_zone)
            bot_cash = [
                (bot, str(bot.get("name") or asset), _money(bot.get("paper_cash_eur")),
                 _number(bot.get("position_qty")))
                for bot in portfolio.get("bots") or []
                if isinstance(bot, dict) and not bot.get("is_live")
                and str(bot.get("symbol") or "").upper().split("/", 1)[0] == asset
                and (not selected_bot or str(bot.get("bot_id")) == str(selected_bot.get("bot_id")))
                and (selected_setup_id is None or
                     type(bot.get("setup_id")) is int and bot["setup_id"] == selected_setup_id)
                and (portfolio_bot_id is None or type(bot.get("bot_id")) is int and bot["bot_id"] == portfolio_bot_id)
                and _money(bot.get("paper_cash_eur")) is not None
            ]
            valuation = (_paper_bot_valuation_certificate(_all_portfolio_views(evidence), portfolio_bot_id)
                         if portfolio_bot_id is not None else None)
            stored_value = (_paper_bot_last_calculated_certificate(_all_portfolio_views(evidence), portfolio_bot_id)
                            if portfolio_bot_id is not None and valuation is None else None)
            for bot, name, amount, quantity in bot_cash:
                if re.search(r"\b(?:botbudget|budgetlimiet|botbudgetlimiet)\b", question, re.I):
                    budget = _money(bot.get("budget_total_eur"))
                    lines.append(f"- {name} ingestelde botbudgetlimiet: "
                                 + (f"€{budget}; dit is geen extra kas of belegde positie."
                                    if budget is not None else "niet verifieerbaar in de gelezen bron."))
                if portfolio_bot_id is None:
                    lines.append(f"- {name} botkas (Paper): €{amount}"
                                 + (f", uitgelezen op {at}." if at else ", uitleesmoment onbekend."))
                lines.append(f"- {name} positie (Paper): "
                             + (f"{quantity} {asset} open." if quantity is not None else
                                "geen verifieerbare hoeveelheid uitgelezen."))
                if re.search(r"\b(?:positiewaarde|(?:huidige|actuele)\s+waarde|marktwaarde)\b", question, re.I):
                    if portfolio_bot_id is None:
                        valuation = _paper_bot_valuation_certificate(_all_portfolio_views(evidence), bot.get("bot_id"))
                    value = valuation[0] if valuation else stored_value[0] if stored_value else None
                    value_label = "laatst berekende positiewaarde" if portfolio_bot_id is not None else "huidige positiewaarde"
                    lines.append(f"- {name} {value_label} (Paper): "
                                 + (f"€{value}." if value is not None else "niet beschikbaar; een actuele waardering ontbreekt."))
                if re.search(r"\b(?:kostprijs|kostbasis|inleg|ingelegd|geïnvesteerd)\b", question, re.I):
                    cost = _money(bot.get("invested_eur"))
                    lines.append(f"- {name} geregistreerde kostprijs (Paper): "
                                 + (f"€{cost}." if cost is not None else "niet beschikbaar in de gelezen bron."))
                if (re.search(r"\b(?:belegd|geïnvesteerd|investeerd)\b", question, re.I)
                        and not portfolio_value_cost_read_question(question)):
                    invested = _money(bot.get("invested_eur"))
                    lines.append(f"- {name} werkelijk belegd (Paper): "
                                 + (f"€{invested}." if invested is not None else
                                    "niet verifieerbaar in de gelezen bron."))
                verified = True
            # A selected-asset portfolio projection can carry only that bot's
            # cash. Never relabel it as the account-wide Paper cash total.
            portfolio_sources = [item for item in evidence if item.get("scope") == "read_portfolio"
                                 and item.get("status") == "completed"
                                 and item.get("data") is portfolio]
            account_wide = bool(portfolio_sources and not portfolio_sources[-1].get("asset"))
            complete_paper_total = (
                selected_setup_id is None or
                portfolio.get("valuation_status") == "available"
                and "paper_bot_portfolio_valuation" in (portfolio.get("covered_scopes") or [])
                and _money(global_data.get("invested_value")) is not None
                and _money(global_data.get("current_position_value")) is not None
                and all(isinstance(bot, dict) and bot.get("is_live") is False
                        for bot in portfolio.get("bots") or [])
            )
            if portfolio_bot_id is not None:
                valued = _source_moment(
                    (valuation[1] if valuation else stored_value[1] if stored_value else None), user_time_zone)
                lines.append(f"Waarderingsmoment: {valued}." if valued else
                             "Waarderingsmoment onbekend; dit bedrag bewijst geen actuele waardering.")
                lines.append(f"Portefeuille uitgelezen op {at}." if at else "Uitleesmoment onbekend.")
            if portfolio_bot_id is None and cash is not None and account_wide and complete_paper_total:
                invested = _money(global_data.get("invested_value"))
                position_value = _money(global_data.get("current_position_value"))
                if (selected_setup_id is not None
                        and portfolio.get("valuation_status") == "available"
                        and global_data.get("currency") == "EUR"
                        and invested is not None and position_value is not None):
                    lines.append(f"- Paper-portefeuille als geheel: kas €{cash}, "
                                 f"ingelegd €{invested}, huidige posities €{position_value}.")
                else:
                    lines.append(f"- Paper-portefeuille: kas €{cash}"
                                 + (f", uitgelezen op {at}." if at else ", uitleesmoment onbekend."))
                verified = True
            elif selected_setup_id is not None:
                lines.append("- De totale Paper-kas en positiewaarde zijn in deze uitlezing niet volledig verifieerbaar.")
            elif not bot_cash:
                lines.append("- Paper-portefeuille: geen controleerbare kas uitgelezen.")
            if selected_setup_id is not None and not bot_cash:
                lines.append("- Voor deze setup is geen gekoppelde Paper-bot geverifieerd.")
            elif not bot_cash:
                lines.append("- Paper-positie: geen verifieerbare hoeveelheid uitgelezen.")
    if not verified:
        return None
    decisions = [row for data in _rows(evidence, "read_review_history", asset)
                 for row in data.get("latest_bot_decisions") or []
                 if isinstance(row, dict)
                 and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset
                 and (linked_bot_ids is None or row.get("bot_id") in linked_bot_ids)
                 and (selected_pair is None or row.get("is_live") is False
                      and str(row.get("pair") or "").upper() == selected_pair)
                 and (not selected_bot or str(row.get("bot_id")) == str(selected_bot.get("bot_id")))]
    reason = str(decisions[0].get("safety_reason") or "") if len(decisions) == 1 else ""
    if selected_setup_id is not None:
        if "profile" in topics:
            risk = f" en je {profile_risk} risicoprofiel" if profile_risk else ""
            behavior = (f". Let daarbij op je opgeslagen aandachtspunten: "
                        f"{', '.join(profile_behaviors)}" if profile_behaviors else "")
            lines.append("Controlepunt: controleer eerst of een recente benchmarkscore voor "
                         f"{selected_pair} beschikbaar is. Vergelijk die dan met de instap- "
                         f"en risicoregels van deze setup{risk}{behavior}.")
        else:
            lines.append("Volgende stap: vergelijk de gelezen benchmark met de voorwaarden van deze "
                         "opgeslagen setup voordat je een Paper-bot of aankoop overweegt.")
    elif re.search(r"\b(?:vervolgstap|wat\s+(?:doe|moet|kan)\s+ik)\b", question, re.I):
        if "valuta" in reason.casefold() and "koersniv" in reason.casefold():
            lines.append("Veilige vervolgstap: controleer in de opgeslagen strategie de valuta van de instap-, stop- en koersdoelniveaus en bevestig die voordat je de Paper-bot opnieuw laat beoordelen.")
        elif reason:
            lines.append("Veilige vervolgstap: controleer de opgeslagen blokkadereden bij de strategie voordat je de Paper-bot opnieuw laat beoordelen.")
        else:
            lines.append("Veilige vervolgstap: lees eerst een nieuw, controleerbaar botbesluit voordat je instellingen wijzigt.")
    elif tuple(topics) == ("portfolio",) and portfolio_value_cost_read_question(question):
        lines.append("Voor de oorspronkelijke storting of afzonderlijke aankopen is een aparte historielezing nodig.")
    else:
        lines.append("Deze bronnen hebben eigen tijdstippen. Controleer een verse score, koers en botreden "
                     "voordat je handelt of instellingen wijzigt.")
    # Explain the verified condition before listing the supporting sources.
    # This recovery shares the same typed facts as the ordinary coach; it
    # cannot infer eligibility from a quote, profile label or another market.
    setups = _rows(evidence, "read_active_setup", asset)
    scores = _rows(evidence, "read_asset_scores", asset)
    from backend.services.finn_v2_coach_evidence_plan import verified_coach_benchmark
    verified_benchmark = verified_coach_benchmark(question, ({"result": {"results": list(evidence)}},))
    if len(setups) == len(scores) == 1 and verified_benchmark is not None:
        setup, score = setups[0], scores[0]
        pair = str(setup.get("pair") or "").upper()
        values = [setup.get("min_benchmark_score"), setup.get("max_benchmark_score"), score.get("benchmark_score")]
        if (pair and pair == str(score.get("pair") or "").upper()
                and setup.get("market_id") == score.get("market_id")
                and score.get("source_status") == "available"
                and values[2] is not None and any(value is not None for value in values[:2])
                and all(_number(value) is not None for value in values if value is not None)):
            low = Decimal(str(values[0])) if values[0] is not None else Decimal(0)
            high = Decimal(str(values[1])) if values[1] is not None else Decimal(100)
            current = Decimal(str(values[2]))
            if 0 <= low <= high <= 100 and 0 <= current <= 100:
                relation = "onder" if current < low else "boven" if current > high else "binnen"
                met = "wel" if low <= current <= high else "niet"
                condition_text = (f"van {_number(low)}–{_number(high)}" if all(value is not None for value in values[:2]) else
                                  f"van minstens {_number(low)}" if values[0] is not None else
                                  f"van hoogstens {_number(high)}")
                relation_text = (f"{relation} die band" if all(value is not None for value in values[:2]) else
                                 f"{'onder' if current < low else 'op of boven'} de ondergrens" if values[0] is not None else
                                 f"{'boven' if current > high else 'op of onder'} de bovengrens")
                lead = (f"Je opgeslagen {pair}-plan vraagt een benchmarkscore {condition_text}. "
                        f"De gelezen score is {_number(current)} (laatst beschikbare momentopname), dus {relation_text}: de scorevoorwaarde is {met} vervuld.")
                if current < low:
                    lead = "Wacht met bijkopen volgens dit plan: " + lead
                    if re.search(r"\b(?:verkopen|uitstappen)\b", question,re.I):
                        lead += " Dit beoordeelt de instapvoorwaarde; die score alleen bepaalt geen uitstap uit je bestaande positie."
                profiles = _rows(evidence, "read_profile", asset)
                risk = ((profiles[0].get("trader_profile") or {}).get("risk_profiles") or []) if len(profiles)==1 else []
                if current < low and re.search(r"\b(?:koopgrens|ondergrens|instapgrens|scoreband)\b", question, re.I) and re.search(
                    r"\b(?:verlagen|versoepelen)\b", question, re.I):
                    lead = "Ik zou de grens niet verlagen alleen om de huidige score te laten passen. " + lead
                if "conservative" in risk and not (low <= current <= high):
                    lead += " Eerst de eigen voorwaarden toetsen past bij je opgeslagen voorzichtige risicostijl."
                    if "profile" in topics and _asks_personal_risk_explanation(question):
                        current_strategies = _rows(evidence, "read_linked_strategy", asset)
                        linked_risk_bots = [row for row in _rows(evidence, "read_linked_bot", asset)
                            if row.get("setup_id") == setup.get("setup_id")
                            and len(current_strategies) == 1
                            and row.get("strategy_id") == current_strategies[0].get("strategy_id")
                            and row.get("is_live") is False
                            and (selected_bot is None or row.get("bot_id") == selected_bot.get("bot_id"))]
                        bot_risks = {row.get("risk_profile") for row in linked_risk_bots
                                     if row.get("risk_profile") in {"conservative", "balanced", "aggressive"}}
                        if len(bot_risks) == 1 and next(iter(bot_risks)) != "conservative":
                            bot_risk = {"balanced": "gebalanceerd", "aggressive": "offensief"}[next(iter(bot_risks))]
                            lead += (f" De opgeslagen risicoinstelling van deze bot is {bot_risk}; "
                                     "dat is een andere instelling dan je voorzichtige gebruikersprofiel, "
                                     "zonder dat dit op zichzelf geschiktheid of veiligheid bewijst.")
                if "score" not in topics:
                    source_at = _source_moment(score.get("oldest_indicator_source_observed_at"), user_time_zone)
                    if source_at:
                        lead += f" De oudste indicatorbron voor die score is van {source_at}."
                if re.search(r"\b(?:beurs|markt)\b[^;.!?]{0,40}\b(?:open|opent|opening)\b", question, re.I):
                    lead += " Dit zegt nog niet welke score bij een latere beoordeling geldt."
                if hypothetical_score is not None and hypothetical_minimum is not None:
                    return None
                if hypothetical_score is not None:
                    if (not isinstance(hypothetical_score, Decimal)
                            or not hypothetical_score.is_finite() or not 0 <= hypothetical_score <= 100):
                        return None
                    relation_hyp = 'binnen' if low <= hypothetical_score <= high else 'buiten'
                    lead = (f"Je opgeslagen {pair}-plan vraagt een benchmarkscore {condition_text}. "
                            f"Bij een hypothetische score van {_number(hypothetical_score)} valt die {relation_hyp} je opgeslagen scorezone. "
                            "Dit scenario is geen nieuwe meting. "
                            f"De laatst gelezen benchmarkscore is {_number(current)}.")
                elif hypothetical_minimum is not None:
                    if (not isinstance(hypothetical_minimum, Decimal)
                            or not hypothetical_minimum.is_finite() or not 0 <= hypothetical_minimum <= 100):
                        return None
                    sufficient = low <= hypothetical_minimum and high == 100
                    quantifier = 'Elke' if sufficient else 'Niet elke'
                    lead = (f"Je opgeslagen {pair}-plan vraagt een benchmarkscore {condition_text}. "
                            f"{quantifier} hypothetische score vanaf {_number(hypothetical_minimum)} valt binnen je opgeslagen scorezone. "
                            "Dit gaat over de gevraagde ondergrens, geen nieuwe meting. "
                            f"De laatst gelezen benchmarkscore is {_number(current)}.")
                lines[0] = lead
                next_condition = (f"binnen {_number(low)}–{_number(high)} valt" if all(value is not None for value in values[:2]) else
                                  f"minstens {_number(low)} is" if values[0] is not None else
                                  f"hoogstens {_number(high)} is")
                lines[-1] = (f"Volgende controle: toets bij de volgende beoordeling opnieuw of de {pair}-benchmark "
                             f"{next_condition}, samen met de overige voorwaarden van deze setup.")
    elif "score" in topics and len(setups) == 1 and verified_benchmark is None:
        setup = setups[0]
        pair = str(setup.get("pair") or "").upper()
        requested_pair, valid_scope = _requested_pair_scope(question, asset)
        catalog = DEFAULT_ASSET_CATALOG.get(asset) or {}
        market_id = setup.get("market_id")
        identity_known = ((catalog.get("asset_class") == "crypto"
                           and type(market_id) is int and market_id > 0)
                          or (catalog.get("asset_class") in {"stock", "etf"}
                              and market_id is None
                              and pair == f"{asset}/{catalog.get('quote_currency')}"))
        low, high = (_number(setup.get(key)) for key in
                     ("min_benchmark_score", "max_benchmark_score"))
        if (valid_scope and identity_known
                and re.fullmatch(rf"{re.escape(asset)}/(?:EUR|USD|USDT)", pair)
                and (requested_pair is None or requested_pair == pair)
                and low is not None and high is not None
                and 0 <= Decimal(low.replace(',', '.')) <= Decimal(high.replace(',', '.')) <= 100):
            lead = (f"Je opgeslagen {pair}-plan vraagt een benchmarkscore van {low}–{high}, "
                    "maar de actuele score voor dit plan is nu niet verifieerbaar. "
                    "Ik kan dus niet vaststellen of de scorevoorwaarde is vervuld.")
            if re.search(r"\b(?:kopen|bijkopen|instappen|koop\w*|buy|wachten)\b", question, re.I):
                lead = "Wacht met een nieuwe aankoop volgens dit plan. " + lead
            lines[0] = lead
            next_label = "Volgende stap" if selected_setup_id is not None and "profile" not in topics else "Volgende controle"
            lines[-1] = (f"{next_label}: lees een verse {pair}-benchmark en toets die aan "
                         f"{low}–{high}, samen met de overige voorwaarden van deze setup.")
    if len(setups) == 1 and _setup_has_no_score_filter(setups[0]):
        no_score_filter_setup = setups[0]
    if no_score_filter_setup is not None:
        saved_strategies = [row for row in _rows(evidence, "read_linked_strategy", asset)
                            if row.get("setup_id") == no_score_filter_setup.get("setup_id")]
        for fact in _setup_execution_fact_lines(no_score_filter_setup,
                                                saved_strategies[0] if len(saved_strategies) == 1 else {}):
            lines.insert(-1, fact)
        known_pair = str(no_score_filter_setup.get("pair") or asset)
        if reported_decision_reason and re.search(r'\b(?:score\w*|benchmark\w*)\b',reported_decision_reason,re.I):
            lines.insert(-1, '- De opgeslagen besluitreden beschrijft dat besluit. De huidige setup heeft geen scorefilter; die reden bewijst dus geen huidige scoregrens.')
        lines[0] = f"Je gelezen {known_pair}-setup heeft geen opgeslagen scorefilter."
        lines[-1] = "Volgende controle: bekijk de opgeslagen uitvoering en botstatus, samen met de overige instap- en risicoregels; een scoregrens is hier geen opgeslagen instapvoorwaarde."
        if (selected_setup_id == no_score_filter_setup.get('setup_id')
                and re.search(r'\bwat\s+zou\s+(?:jij|je)\s+in\s+mijn\s+situatie\s+doen\b', question, re.I)
                and len(decisions) == 1 and decisions[0].get('action') == 'hold'
                and decisions[0].get('is_live') is False
                and str(decisions[0].get('pair') or '').upper() == known_pair
                and type(decisions[0].get('bot_id')) is int
                and linked_bot_ids == {decisions[0]['bot_id']}
                and no_score_filter_setup.get('dca_trigger_mode') == 'calendar'):
            statuses = [row for row in _rows(evidence, 'read_bot_status', asset)
                        if row.get('bot_id') == decisions[0]['bot_id']]
            if (len(statuses) == 1 and statuses[0].get('is_live') is False
                    and statuses[0].get('operational_status') == 'paused'
                    and statuses[0].get('mode') == 'manual'):
                lines[-1] = (
                    'Voor nu zou ik wachten met handmatig bijkopen: de eigen Paper-bot staat '
                    'gepauzeerd en zijn laatst gelezen besluit is wachten. Beoordeel een uitstap '
                    'uit de bestaande positie op de afzonderlijke opgeslagen risicoregels, niet '
                    'alleen op de nu gelezen score. Die score-uitlezing bevestigt niet welke score '
                    'bij het eerdere botbesluit gold; deze kalender-DCA heeft geen scoregrens.\n'
                    'Volgende controle: controleer de opgeslagen risicoregels, de volgende '
                    'kalenderbeoordeling, botstatus en uitvoering.'
                )
    # A calendar plan with the full 0–100 band is governed by its
    # saved schedule, not by whether a score trivially lies inside that
    # range. Keep an older planned decision separate from today's schedule.
    calendar_bots = _rows(evidence, "read_linked_bot", asset)
    calendar_bot = selected_bot or (calendar_bots[0] if len(calendar_bots) == 1 else None)
    if len(setups) == 1 and len(scores) == 1 and calendar_bot is not None:
        setup = setups[0]
        day_index = {"monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
                     "friday": 4, "saturday": 5, "sunday": 6}
        low, high = (_number(setup.get(key)) for key in ("min_benchmark_score", "max_benchmark_score"))
        if (setup.get("dca_trigger_mode") == "calendar" and low is not None and high is not None
                and calendar_bot.get("is_live") is False
                and calendar_bot.get("setup_id") == setup.get("setup_id")
                and calendar_bot.get("pair") == setup.get("pair")
                and Decimal(low.replace(',', '.')) == 0 and Decimal(high.replace(',', '.')) == 100
                and str(setup.get("pair") or "").upper() == str(scores[0].get("pair") or "").upper()
                and setup.get("market_id") == scores[0].get("market_id")
                and scores[0].get("source_status") == "available"):
            from datetime import datetime
            from zoneinfo import ZoneInfo
            clocks = [row.get("read_at") for row in _rows(evidence, "read_portfolio", asset)
                      if row.get("environment") in (None, "paper")]
            try:
                observed = datetime.fromisoformat(str(clocks[0]).replace("Z", "+00:00")) if len(clocks) == 1 else None
                local = observed.astimezone(ZoneInfo(user_time_zone or "Europe/Amsterdam")) if observed and observed.tzinfo else None
            except (TypeError, ValueError, KeyError):
                local = None
            score_value = _number(scores[0].get("benchmark_score"))
            if score_value is not None:
                lines[0] = (f"De laatst beschikbare {setup['pair']}-benchmarkscore is {score_value}. "
                    "De opgeslagen scoreband 0–100 is voor deze kalender-DCA geen "
                    "onderscheidende koopdrempel; een score alleen zegt niets over de "
                    "huidige kalenderbeslissing.")
            if (setup.get("dca_frequency") == "weekly" and setup.get("dca_day") in day_index
                    and local is not None):
                scheduled = day_index[setup["dca_day"]] == local.weekday()
                day = {0: "maandag", 1: "dinsdag", 2: "woensdag", 3: "donderdag",
                       4: "vrijdag", 5: "zaterdag", 6: "zondag"}[day_index[setup["dca_day"]]]
                lines.insert(-1, f"- Dit is een wekelijkse kalender-DCA met opgeslagen koopdag {day}. "
                    + ("Bij de huidige portefeuillezing is het die koopdag. " if scheduled
                       else "Bij de huidige portefeuillezing is het niet die koopdag. "))
            else:
                frequency = {"daily": "dagelijkse", "weekly": "wekelijkse", "monthly": "maandelijkse"}.get(
                    setup.get("dca_frequency"), "opgeslagen")
                lines.insert(-1, f"- Dit is een kalender-DCA met {frequency} planning. "
                    "De precieze huidige koopdag kan ik uit deze lezing niet bevestigen.")
            prior = [row for row in decisions if row.get("bot_id") == calendar_bot.get("bot_id")]
            if len(prior) == 1 and prior[0].get("persistence_status") == "planned":
                moment = _source_moment(prior[0].get("decision_at"), user_time_zone)
                if moment:
                    from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason
                    old_reason = bounded_decision_reason(prior[0].get("decision_reason") or prior[0].get("safety_reason"))
                    lines.insert(-1, f"- Het op {moment} opgeslagen voorstel blijft een eerder gepland besluit; "
                        + (f"de toen opgeslagen reden was ‘{old_reason}’. " if old_reason else "")
                        + "Dit bewijst geen nieuw besluit of uitgevoerde order voor deze koopdag.")
            lines[-1] = ("Volgende controle: controleer de koopdag, het nieuwe botbesluit en de huidige veiligheids- en "
                         "uitvoeringsstatus voor deze kalenderbeoordeling; de huidige koopdag alleen "
                         "plaatst geen order.")
    if any("Die order is niet aan dit voorstel gekoppeld" in line for line in lines):
        lines[-1] = ("Volgende controle: houd de gevulde order en het open voorstel apart. "
                     "Controleer bij een nieuw voorstel eerst de orderhistorie om een dubbele koop te voorkomen.")
    return "\n".join(lines)


def render_verified_bot_plan_comparison(
    *, question: str, topics: tuple[str, ...], evidence: tuple[dict[str, Any], ...],
    locale: str = "nl", user_time_zone: str | None = None,
) -> str | None:
    """Use one existing source renderer for a closed, proven Paper decision.

    This is no new source selection: the owner bot and sole same-market
    alternative must already have been read and joined by their saved IDs.
    Open coaching and draft design remain model-led.
    """
    from backend.services.asset_catalog_service import mentioned_catalog_symbols
    from backend.services.finn_v2_coach_evidence_plan import personal_trading_decision_request
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
    assets = mentioned_catalog_symbols(question)
    facts = FinnV2RequestPreprocessorService().preprocess(message=question)
    if (not locale.lower().startswith("nl") or len(assets) != 1
            or facts.action_polarity not in {"read", "evaluate"} or facts.financial_execution_intent
            or not {"setup", "bot"} <= set(topics)
            or set(topics) - {"profile", "setup", "score", "bot", "portfolio", "quote"}
            or not _ALTERNATIVE_PLAN.search(question)
            or re.search(r"\b(?:concept\s*setup|concept\s*strategie|draft)\b", question, re.I)
            or not personal_trading_decision_request(question, named_asset_count=1, read_only=True)):
        return None
    asset = next(iter(assets))
    bot = _bot_row(question, evidence, asset)
    if (bot is None or not _bot_evidence_consistent(question, evidence, asset)
            or len(_verified_alternative_plans(evidence, asset, question, bot)) != 1):
        return None
    rendered = render_coach_source_fallback(
        asset=asset, topics=topics, evidence=evidence, question=question,
        user_time_zone=user_time_zone,
    )
    if rendered and not coach_source_coverage_gap(
        asset=asset, topics=topics, evidence=evidence, answer=rendered, question=question,
        user_time_zone=user_time_zone,
    ):
        return rendered
    return "Welke wijziging wil je met deze twee plannen beoordelen: de scoregrens of de uitvoeringsstrategie?"


def portfolio_cost_wording_gap(answer: str, evidence: tuple[dict[str, Any], ...]) -> str | None:
    """Flag recognized purchase-from-cost wording, not universal semantics.

    Existing trade readbacks may describe a separately verified fill. They
    still do not prove that the current position was originally acquired for
    its registered cost: no current portfolio contract exposes that lineage.
    Flag high-confidence forms and retain typed portfolio/history readbacks.
    No gap is not proof of any acquisition: all normal evidence/fact/turn
    checks and independent content validation remain necessary.
    """
    if not any(item.get("scope") == "read_portfolio" and item.get("status") == "completed"
               and isinstance(item.get("data"), dict) for item in evidence):
        return None
    import json
    plain = answer
    for item in evidence:
        if (item.get("scope") == "read_profile" and item.get("status") == "completed"
                and isinstance(item.get("data"), dict)
                and isinstance(item["data"].get("portfolio_goal"), str)):
            goal = " ".join(item["data"]["portfolio_goal"].split())[:400]
            plain = plain.replace("Je opgeslagen portefeuilledoel is " + json.dumps(goal, ensure_ascii=False), "")
    plain = plain.replace("*", "").replace("`", "")
    for item in evidence:
        if (item.get("scope") in {"read_active_setup", "read_linked_strategy"}
                and item.get("status") == "completed" and isinstance(item.get("data"), dict)):
            name = " ".join(str(item["data"].get("name") or "").split()).replace("*", "").replace("`", "")
            if name and not re.search(r"[‘’'“\"]", name):
                plain = re.sub(rf"\b(?:setup|plan|strategie|strategy)\s+(?:genaamd\s+)?"
                               rf"[‘'“\"]{re.escape(name)}[’'”\"]", "", plain, flags=re.I)
    subject = r"(?:positie(?:s)?|position(?:s)?|bezit|holdings?)"
    purchase = r"(?:aangeschaft|aangekocht|gekocht|kocht|kostte|verworven|betaald|betaalde|bought|purchased|acquired|paid|gekauft|erworben|bezahlt)"
    patterns = [re.compile(pattern, re.I) for pattern in (
        rf"\b{subject}\b[^.!?;\n]{{0,160}}?\b(?P<purchase>{purchase})\b",
        rf"\b(?P<purchase>{purchase})\b[^.!?;,\n]{{0,80}}?\b{subject}\b",
        r"\b(?:oorspronkelijke|initial|original)\s+(?:aankoop|purchase)\b"
        r"[^.!?;\n]{0,40}\b(?:was|is|bedroeg|cost)\b[^.!?;\n]{0,40}(?:€|\$|\d)",
    )]
    resumed_subject = rf"(?:de|deze|die|the|this|that|your|je|jouw|uw)\s+(?:[\w-]+\s+){{0,2}}{subject}\b"
    acquisition_prefix = (
        rf"(?:(?:je|jij|u|you|we|they)\s+)?"
        rf"(?:(?:de|deze|die|the|this|that|your|je|jouw|uw)\s+)?{subject}\b"
        r"(?:\s+(?:voor|for|tegen|at)\s+(?:(?:€|\$|EUR|USD|USDT)\s*)?\d[\d.,]*)?"
        r"\s*(?:(?:hebt|had|heeft|is|was|were|have|has)\s*)?$"
    )
    reverse_prefix = r"(?:you|we|they|he|she)\s+(?:(?:have|had|has)\s+)?$"
    for clause in re.split(
        rf"(?<=[.!?])\s+|[;\n]+|(?<!\d):|:(?!\d)|\b(?:maar|but|however|aber|doch|echter)\b|"
        rf"(?:,\s*|\b(?:en|and|und)\s+)(?={resumed_subject})", plain, flags=re.I,
    ):
        if clause.rstrip().endswith("?") and re.match(
                r"\s*(?:heb|hebt|heeft|had|is|was|have|has|did|were|hast|ist)\b", clause, re.I):
            continue
        offset = 0
        while matches := [match for pattern in patterns if (match := pattern.search(clause, offset))]:
            claim = min(matches, key=lambda match: (match.start(), match.end()))
            end = claim.start("purchase") if "purchase" in claim.re.groupindex else claim.end()
            prefix = clause[offset:end]
            hypothetical = re.match(
                rf"^\s*(?:als|if|stel(?:\s+dat)?|suppose(?:\s+that)?)\s+"
                rf"{acquisition_prefix}",
                prefix, re.I,
            ) or re.match(rf"^\s*(?:if|suppose(?:\s+that)?)\s+{reverse_prefix}", prefix, re.I)
            # Uncertainty must govern this acquisition proposition. A prior
            # unrelated unknown or an earlier uncertain purchase is no waiver
            # for a later positive assertion, even in the same sentence.
            uncertain = re.search(
                r"\b(?:niet\s+(?:bewezen|bekend|geverifieerd|vastgesteld|bevestigen|vaststellen)|"
                r"geen\s+(?:bewijs|bevestiging)|onbekend|onduidelijk|unknown|unproven|"
                r"no\s+(?:proof|evidence)|cannot\s+(?:confirm|establish))\b"
                rf"\s+(?:of|dat|voor\s+hoeveel|wanneer|whether|if|that|when|how\s+much)\s+"
                rf"(?:{acquisition_prefix}|{reverse_prefix})", prefix, re.I,
            ) or re.search(rf"\b(?:controleer|check|verify)\s+(?:eerst\s+)?(?:of|whether)\s+"
                           rf"(?:{acquisition_prefix}|{reverse_prefix})", prefix, re.I)
            if not hypothetical and not uncertain:
                return "portfolio_position_acquisition_unverified"
            offset = claim.end()
    return None



def _account_snapshot_facts(data):
    # Repeating the same snapshot at a later read time is not a new balance.
    facts = {key:value for key,value in data.items() if key not in {"read_at", "read_at_utc", "read_at_amsterdam"}}
    bots = data.get("bots")
    if (facts.get("environment") is None and data.get("valuation_available") is True
            and "paper_bot_portfolio_valuation" in (data.get("covered_scopes") or [])
            and isinstance(bots, list) and bots
            and all(isinstance(bot, dict) and bot.get("is_live") is False for bot in bots)
            and not data.get("broker_holdings")
            and (data.get("global") or {}).get("currency") == "EUR"):
        facts["environment"] = "paper"
    return facts


def _aware_utc(value):
    try:
        instant = value if isinstance(value, datetime) else datetime.fromisoformat(
            str(value).replace("Z", "+00:00"))
        if instant.tzinfo is None or instant.utcoffset() is None:
            return None
        return instant.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return None


def _paper_bot_last_calculated_certificate(portfolios, bot_id):
    """A stored EUR amount without a current-value or clock claim.

    This is used only by the explicitly labelled last-calculated readback.
    A missing legacy actor clock is unknown; an explicitly unavailable actor
    or a changed actor/value/source role cannot acquire authority from cash,
    the account minimum, or a later retrieval time.
    """
    observations = []
    for data in portfolios:
        if not isinstance(data, dict):
            return None
        for bot in data.get("bots") or []:
            if isinstance(bot, dict) and bot.get("bot_id") == bot_id:
                observations.append((data, bot))
    if not observations:
        return None
    value, roles, moments = None, None, []
    for data, bot in observations:
        if (bot.get("is_live") is not False or bot.get("valuation_available") is not True
                or bot.get("valuation_status") not in (None, "available")):
            return None
        account_status = data.get("valuation_status")
        account_available = data.get("valuation_available")
        if (account_status not in (None, "available", "missing_price")
                or (account_available is False and account_status != "missing_price")
                or (account_status == "missing_price" and account_available is not False)):
            return None
        amount = _money(bot.get("position_value_eur"))
        if amount is None or Decimal(amount.replace(",", ".")) < 0:
            return None
        current_roles = (bot.get("symbol"), bot.get("setup_id"), bot.get("strategy_id"),
                         bot.get("price_quote_currency"), bot.get("price_as_of"),
                         bot.get("fx_as_of"), bot.get("fx_eur_per_unit"))
        if value is not None and (amount != value or current_roles != roles):
            return None
        value, roles = amount, current_roles
        price_at = _aware_utc(bot.get("price_as_of"))
        fx_at = (_aware_utc(bot.get("fx_as_of"))
                 if str(bot.get("price_quote_currency") or "").upper() != "EUR" else None)
        read_at = _aware_utc(data.get("read_at"))
        if ((price_at and read_at and price_at > read_at)
                or (fx_at and read_at and fx_at > read_at)):
            return None
        quote_currency = str(bot.get("price_quote_currency") or "").upper()
        observed = None
        if read_at is not None and price_at is not None:
            if quote_currency == "EUR":
                observed = price_at
            elif quote_currency in {"USD", "USDT"} and fx_at is not None:
                observed = min(price_at, fx_at)
        moments.append(observed)
    moment = moments[0] if moments and all(item == moments[0] for item in moments) else None
    return value, moment.isoformat() if moment else None


def _paper_bot_valuation_certificate(portfolios, bot_id):
    """Prove one bot's EUR value from every completed view that shows it.

    A missing legacy status is unknown alongside an affirmative availability
    flag; an explicitly unavailable or contradictory status is negative
    evidence. The valuation clock belongs to the valuation, never read_at.
    """
    observations = []
    for data in portfolios:
        if not isinstance(data, dict):
            return None
        for bot in data.get("bots") or []:
            if isinstance(bot, dict) and bot.get("bot_id") == bot_id:
                observations.append((data, bot))
    if not observations:
        return None
    values, moments, modes, source_roles = set(), set(), set(), set()
    for data, bot in observations:
        if (bot.get("valuation_available") is not True
                or bot.get("valuation_status") not in (None, "available")
                or bot.get("is_live") is not False):
            return None
        value = _money(bot.get("position_value_eur"))
        if value is None or Decimal(value.replace(",", ".")) < 0:
            return None
        read_at = _aware_utc(data.get("read_at"))
        price_at = _aware_utc(bot.get("price_as_of"))
        quote_currency = str(bot.get("price_quote_currency") or "").upper()
        fx_at = (_aware_utc(bot.get("fx_as_of")) if quote_currency != "EUR" else None)
        try:
            fx_factor = Decimal(str(bot.get("fx_eur_per_unit"))) if quote_currency != "EUR" else Decimal(1)
        except (InvalidOperation, TypeError, ValueError):
            return None
        if (read_at is None or price_at is None or price_at > read_at
                or quote_currency not in {"EUR", "USD", "USDT"}
                or (quote_currency != "EUR" and (fx_at is None or fx_at > read_at))
                or not fx_factor.is_finite() or fx_factor <= 0):
            return None
        # EUR position_value_eur uses the actor's own observed price and FX.
        # The account clock is the minimum over all held bots and may belong
        # to a different position; read_at only bounds the observation.
        moment = min(price_at, fx_at).isoformat() if fx_at else price_at.isoformat()
        source_roles.add((quote_currency, price_at, fx_at, fx_factor,
                          str(bot.get("source_price_as_of") or "")))
        account_valued = (data.get("valuation_available") is True
                          and data.get("valuation_status") in (None, "available"))
        if account_valued:
            modes.add("account")
        else:
            # The actual portfolio producer can leave the ACCOUNT total
            # unvalued when another held Paper bot lacks a price, while this
            # selected actor still has its own official EUR value and clock.
            # Only that specific producer state permits the actor projection.
            global_data = data.get("global") or {}
            siblings = [other for other in data.get("bots") or []
                if isinstance(other, dict) and other.get("bot_id") != bot_id
                and other.get("is_live") is False
                and (qty := _number(other.get("position_qty"))) is not None
                and Decimal(qty.replace(",", ".")) > 0
                and other.get("valuation_available") is False
                and other.get("valuation_status") == "missing_price"
                and other.get("price_as_of") is None]
            if (data.get("valuation_available") is not False
                    or data.get("valuation_status") != "missing_price"
                    or data.get("valuation_as_of") is not None
                    or global_data.get("total_equity") is not None
                    or global_data.get("current_position_value") is not None
                    or not siblings):
                return None
            modes.add("actor")
        values.add(value)
        moments.add(moment)
    if (len(values) != 1 or len(moments) != 1 or len(modes) != 1
            or len(source_roles) != 1):
        return None
    return next(iter(values)), next(iter(moments))


def _account_paper_snapshot_amounts(data):
    """The existing whole-account renderer's positive Paper certificate."""
    if not isinstance(data, dict) or _account_snapshot_facts(data).get('environment') != 'paper':
        return None
    bots = data.get('bots')
    global_data = data.get('global') or {}
    if (data.get('valuation_available') is not True
            or data.get('valuation_status') not in (None, 'available')
            or 'paper_bot_portfolio_valuation' not in (data.get('covered_scopes') or [])
            or global_data.get('currency') != 'EUR' or not isinstance(bots, list) or not bots
            or any(not isinstance(bot, dict) or bot.get('is_live') is not False
                   or bot.get('valuation_status') not in (None, 'available') for bot in bots)
            or data.get('broker_holdings')):
        return None
    amounts = [_number(global_data.get(key)) for key in (
        'total_equity', 'cash_balance', 'current_position_value', 'invested_value')]
    if any(value is None for value in amounts):
        return None
    total, cash, value, cost = (Decimal(number.replace(',', '.')) for number in amounts)
    if min(total, cash, value, cost) < 0 or abs(total - cash - value) > Decimal('0.01'):
        return None
    return total, cash, value, cost

def _account_plan_request_consumed(question):
    """The same whole generic account reference governs all parent recovery."""
    if not isinstance(question, str) or _ALTERNATIVE_PLAN.search(question):
        return False
    # Prove the whole generic reference, not merely the absence of a forbidden
    # label after "plan". An extra correction ("Ik bedoel Groei") belongs to
    # the normal resolver even when inventory happens to contain one parent.
    account = r'mijn\s+(?:(?:totale|hele)\s+)?(?:paper[-\s]?)?(?:portefeuille|portfolio)'
    plan_ref = r'mijn\s+(?:(?:opgeslagen|bevestigde|huidige)\s+)?(?:handelsplan|plan|strategie)'
    forms = (
        rf'hoe\s+(?:staat|is)\s+{account}(?:\s+ervoor)?',
        rf'wat\s+(?:betekent|zegt)\s+(?:dat|dit|{account})\s+(?:voor|over)\s+{plan_ref}',
        rf'past\s+{account}\s+bij\s+{plan_ref}',
        r'(?:houd\s+rekening\s+met|betrek)\s+(?:wat\s+ik\s+belangrijk\s+vind|mijn\s+(?:profiel|voorkeuren|handelsstijl|risicoprofiel))',
        r'lees\s+alleen', r'wijzig\s+niets',
    )
    clauses = [part.strip() for part in re.split(r'[.!?;]|\ben\s+(?=wat\s+(?:betekent|zegt)\b)',question,flags=re.I) if part.strip()]
    if not clauses or not all(any(re.fullmatch(form,clause,re.I) for form in forms) for clause in clauses):
        return False
    return True


def _sole_paper_inventory_plan(question, evidence, bots):
    """Attribute an inventory plan to its sole Paper parent, never a current score."""
    if (not isinstance(bots,list) or len(bots) != 1 or not isinstance(bots[0],dict)
            or bots[0].get('is_live') is not False or not _account_plan_request_consumed(question)):
        return None
    return _sole_paper_inventory_parent(evidence,bots)


def _sole_paper_inventory_parent(evidence,bots):
    return _paper_inventory_parent(evidence,bots)


def _paper_inventory_parent(evidence,bots,*,selected_setup_id=None,selected_bot_id=None,allow_scoped_inventory=False,instrument=None):
    """Use a singleton or an independently proved parent; never pick a default."""
    selected = selected_setup_id is not None or selected_bot_id is not None
    if allow_scoped_inventory and not selected:
        return None  # A scoped inventory can prove only an independently selected parent.
    if (not isinstance(bots,list) or any(not isinstance(bot,dict) for bot in bots)
            or selected and any(type(value) is not int or value <= 0 for value in (selected_setup_id,selected_bot_id))):
        return None
    if selected and sum(type(bot.get('bot_id')) is int and bot['bot_id'] == selected_bot_id for bot in bots) != 1:
        return None  # The renderer uses bot identity; conflicting parents cannot share it.
    matching = [bot for bot in bots if not selected or bot.get('setup_id') == selected_setup_id and bot.get('bot_id') == selected_bot_id]
    if len(matching) != 1 or matching[0].get('is_live') is not False:
        return None
    bot = matching[0]
    if any(type(bot.get(key)) is not int or bot[key] <= 0 for key in ('bot_id','setup_id','strategy_id')):
        return None
    inventories = [row['data'] for row in evidence if row.get('scope') == 'read_saved_setup_inventory'
                   and row.get('status') == 'completed' and isinstance(row.get('data'),dict)]
    if not inventories or any(row.get('complete') is not True or type(row.get('setup_count')) is not int
            or not isinstance(row.get('setups'),list) or row['setup_count'] != len(row['setups'])
            or any(not isinstance(setup,dict) for setup in row['setups'])
            or not {'asset_filter','quote_currency_filter','timeframe_filter'} <= row.keys()
            or not allow_scoped_inventory and any(row[key] is not None for key in ('asset_filter','quote_currency_filter','timeframe_filter'))
            for row in inventories):
        return None
    if selected and any(any(isinstance(child, dict) and child.get('bot_id') == selected_bot_id
                              for child in setup.get('linked_bots') or [])
                        and setup.get('setup_id') != selected_setup_id
                        for inventory in inventories for setup in inventory['setups']):
        return None
    candidates = [[setup for setup in row['setups'] if isinstance(setup,dict)
                   and (not selected or setup.get('setup_id') == selected_setup_id)] for row in inventories]
    if any(len(entries) != 1 for entries in candidates):
        return None
    setup = candidates[0][0]
    if any(entries != [setup] for entries in candidates):
        return None
    if allow_scoped_inventory and any(
            row[filter_key] is not None and (type(row[filter_key]) is not str or row[filter_key] != setup.get(setup_key)
                or any(member.get(setup_key) != row[filter_key] for member in row['setups']))
            for row in inventories for filter_key,setup_key in (('asset_filter','symbol'),
                ('quote_currency_filter','quote_currency'),('timeframe_filter','timeframe'))):
        return None
    asset = setup.get('symbol')
    if not isinstance(asset,str) or not isinstance(setup.get('quote_currency'),str):
        return None
    meta = DEFAULT_ASSET_CATALOG.get(asset) or {}
    quote = setup.get('quote_currency'); market = setup.get('market_id')
    instrument_proven = (isinstance(instrument, dict)
        and all(type(instrument.get(key)) is type(setup.get(key)) and instrument.get(key) == setup.get(key)
                for key in ('symbol', 'quote_currency', 'market_id'))
        and instrument.get('pair') == (setup.get('pair') if meta.get('asset_class') == 'crypto' else None))
    if instrument is not None and not instrument_proven:
        return None
    if (type(setup.get('setup_id')) is not int or setup['setup_id'] != bot['setup_id']
            or not isinstance(setup.get('name'),str) or not setup['name'].strip()
            or asset != bot.get('symbol') or setup.get('pair') != f'{asset}/{quote}'
            or (quote != bot.get('price_quote_currency')
                and not (instrument_proven and bot.get('price_quote_currency') is None))
            or (meta.get('asset_class') == 'crypto' and (type(market) is not int or market <= 0 or quote not in {'EUR','USDT'}))
            or (meta.get('asset_class') in {'stock','etf'} and (market is not None or quote != meta.get('quote_currency')))
            or meta.get('asset_class') not in {'crypto','stock','etf'}
            or any(key in bot and not (instrument_proven and bot[key] is None)
                   and (type(bot[key]) is not type(setup.get(key)) or bot[key] != setup.get(key))
                   for key in ('pair','quote_currency','market_id'))
            or 'setup_name' in bot and bot['setup_name'] != setup['name']):
        return None
    linked = setup.get('linked_bots'); strategies = setup.get('linked_strategies')
    if selected and isinstance(linked,list) and isinstance(strategies,list):
        linked = [row for row in linked if isinstance(row,dict) and row.get('bot_id') == selected_bot_id]
        strategies = [row for row in strategies if isinstance(row,dict) and row.get('strategy_id') == bot['strategy_id']]
    if (not isinstance(linked,list) or len(linked) != 1 or not isinstance(linked[0],dict)
            or linked[0].get('is_live') is not False
            or any(type(linked[0].get(key)) is not int or linked[0][key] != bot[key] for key in ('bot_id','strategy_id'))
            or not isinstance(strategies,list) or len(strategies) != 1 or not isinstance(strategies[0],dict)
            or type(strategies[0].get('strategy_id')) is not int or strategies[0]['strategy_id'] != bot['strategy_id']):
        return None
    if any(key in child and (type(child[key]) is not type(setup.get(key)) or child[key] != setup.get(key))
           for child in (*linked,*strategies) for key in ('setup_id','symbol','pair','quote_currency','market_id')):
        return None
    if 'name' in strategies[0] and 'strategy_name' in bot and strategies[0]['name'] != bot['strategy_name']:
        return None
    return setup


def _account_plan_configuration_matches(parent, data, *, strategy=False):
    """The owner inventory and later direct read must describe one saved plan."""
    numeric = {'min_investment', 'base_amount', 'dca_day', 'dca_month_day',
        *(f'{bound}_{part}_score' for bound in ('min','max')
          for part in ('benchmark','macro','market','technical'))}
    if strategy:
        children = [row for row in parent.get('linked_strategies') or []
                    if isinstance(row, dict) and row.get('strategy_id') == data.get('strategy_id')]
        if len(children) != 1:
            return False
        expected = children[0]
        fields = ('name','currency','base_amount','execution_mode')
    else:
        expected = parent
        fields = ('name','timeframe','setup_type','setup_style','description','dca_day','dca_frequency',
            'dca_month_day','dca_trigger_mode','min_investment','saved_market_condition',
            *(f'{bound}_{part}_score' for bound in ('min','max')
              for part in ('benchmark','macro','market','technical')))
    for key in fields:
        if key not in expected:
            continue  # Legacy absence is not a new configuration assertion.
        before, after = expected[key], data.get(key)
        if before is None and after is None:
            continue
        if key == 'dca_day' and isinstance(before, str) and before == after:
            # Weekly setup producers can expose the same saved weekday name
            # in both owner inventory and direct plan reads.
            continue
        if key in numeric:
            if type(before) is bool or type(after) is bool:
                return False
            try:
                a,b = Decimal(str(before)),Decimal(str(after))
                if not a.is_finite() or not b.is_finite() or a != b:
                    return False
            except (InvalidOperation, ValueError, TypeError):
                return False
        elif before != after or type(before) is not type(after):
            return False
    return True


def _account_inventory_read_state(setup, bot, evidence):
    """Count only completed sources for this exact stored parent/instrument."""
    rows = [row for row in evidence if row.get('status') == 'completed' and isinstance(row.get('data'),dict)]
    def same_instrument(data):
        return all(type(data.get(key)) is type(setup.get(key)) and data.get(key) == setup.get(key)
                   for key in ('symbol','pair','quote_currency','market_id'))
    def same_parent(data, strategy=False):
        return (same_instrument(data) and type(data.get('setup_id')) is int and data['setup_id'] == bot['setup_id']
                and (not strategy or type(data.get('strategy_id')) is int and data['strategy_id'] == bot['strategy_id']))
    # The account may read several independent saved plans in one turn. The
    # complete owner inventory and Paper snapshot already selected this held
    # bot; validate *every* direct observation of those exact IDs, without
    # demanding that a zero-position sibling be the held EUR parent too.
    setups = [row['data'] for row in rows if row.get('scope') == 'read_active_setup'
              and row['data'].get('setup_id') == bot['setup_id']]
    strategies = [row['data'] for row in rows if row.get('scope') == 'read_linked_strategy'
                  and row['data'].get('strategy_id') == bot['strategy_id']]
    linked = [row['data'] for row in rows if row.get('scope') == 'read_linked_bot'
              and row['data'].get('bot_id') == bot['bot_id']]
    full_plan = bool(setups and strategies and all(same_parent(data) and _account_plan_configuration_matches(setup,data) for data in setups)
                     and all(same_parent(data,True) and _account_plan_configuration_matches(setup,data,strategy=True) for data in strategies)
                     and linked and all((same_parent(data,True) or (
                         (DEFAULT_ASSET_CATALOG.get(setup['symbol']) or {}).get('asset_class') in {'stock','etf'}
                         and setup.get('market_id') is None and data.get('market_id') is None
                         and data.get('symbol') == setup['symbol']
                         and data.get('pair') in (None,setup['pair'])
                         and data.get('quote_currency') in (None,setup['quote_currency'])
                         and type(data.get('setup_id')) is int and data['setup_id'] == bot['setup_id']
                         and type(data.get('strategy_id')) is int and data['strategy_id'] == bot['strategy_id']))
                         and type(data.get('bot_id')) is int and data['bot_id'] == bot['bot_id']
                         and data.get('is_live') is False for data in linked))
    score = any(row.get('scope') in {'read_asset_scores','read_setup_market_matches'}
                and same_instrument(row['data']) and row['data'].get('source_status') == 'available'
                and (value := _number(row['data'].get('benchmark_score'))) is not None
                and 0 <= Decimal(value.replace(',','.')) <= 100 for row in rows)
    def optional_instrument(data):
        return all(key not in data or type(data[key]) is type(setup.get(key)) and data[key] == setup.get(key)
                   for key in ('symbol','pair','quote_currency','market_id','setup_id'))
    def recorded_decision(data):
        return (isinstance(data,dict) and type(data.get('decision_id')) is int and data['decision_id'] > 0
                and isinstance(data.get('action'),str) and bool(data['action'].strip())
                and _source_moment(data.get('decision_at'),None) is not None
                and ('bot_id' not in data or type(data['bot_id']) is int and data['bot_id'] == bot['bot_id'])
                and ('is_live' not in data or data['is_live'] is False)
                and ('strategy_id' not in data or type(data['strategy_id']) is int and data['strategy_id'] == bot['strategy_id'])
                and optional_instrument(data))
    decision = False
    for row in rows:
        data = row['data']
        if (row.get('scope') == 'read_bot_status' and type(data.get('bot_id')) is int
                and data['bot_id'] == bot['bot_id'] and data.get('is_live') is False
                and optional_instrument(data) and recorded_decision(data.get('latest_decision'))):
            decision = True
        if row.get('scope') == 'read_review_history':
            decisions = data.get('latest_bot_decisions')
            if not isinstance(decisions,list):
                continue
            decision |= any(recorded_decision(item) and type(item.get('bot_id')) is int
                            and item['bot_id'] == bot['bot_id'] and item.get('is_live') is False
                            and item.get('symbol') == setup['symbol'] and item.get('pair') == setup['pair']
                            and item.get('bot_pair_bound') is True
                            for item in decisions if isinstance(item,dict))
    return full_plan,score,decision


def _account_held_plan_parent(evidence, bots, *, question):
    """Prove the sole open Paper position's parent across the whole account.

    Other zero-position bots do not select a plan; neither does a page asset.
    Ambiguous quantities, conflicting IDs or incomplete inventory fail closed.
    """
    if not _account_plan_request_consumed(question):
        return None
    if not isinstance(bots, list) or len(bots) < 2 or any(not isinstance(bot, dict) or bot.get('is_live') is not False for bot in bots):
        return None
    if any(type(bot.get(key)) is not int or bot[key] <= 0 for bot in bots for key in ('bot_id','setup_id','strategy_id')):
        return None
    quantities = [_number(bot.get('position_qty')) for bot in bots]
    if any(value is None or Decimal(value.replace(',', '.')) < 0 for value in quantities):
        return None
    held = [bot for bot, value in zip(bots, quantities) if Decimal(value.replace(',', '.')) > 0]
    if len(held) != 1:
        return None
    bot = held[0]
    parent = _paper_inventory_parent(evidence, bots, selected_setup_id=bot.get('setup_id'),
        selected_bot_id=bot.get('bot_id'), allow_scoped_inventory=True)
    return (parent, bot) if parent is not None else None


def _account_held_plan_context(evidence, bots, *, question):
    resolved = _account_held_plan_parent(evidence, bots, question=question)
    if resolved is None:
        return None
    parent, bot = resolved
    if not all(_account_inventory_read_state(parent, bot, evidence)):
        return None
    scoped = exact_pair_read_evidence(evidence, parent['symbol'], parent['pair'])
    if scoped is None:
        return None
    from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason
    decisions = []
    expected_identity = {key: parent[key] for key in ('setup_id','symbol','pair','quote_currency','market_id')}
    expected_identity.update(bot_id=bot['bot_id'], strategy_id=bot['strategy_id'])
    def same_supplied_identity(data):
        return (all(value is None or key not in expected_identity or type(value) is type(expected_identity[key])
                    and value == expected_identity[key] for key,value in data.items())
                and all(key not in data or data[key] is True for key in ('bot_pair_bound','bot_pair_configured')))
    for row in evidence:
        data = row.get('data')
        if row.get('status') != 'completed' or not isinstance(data, dict):
            continue
        if row.get('scope') == 'read_bot_status' and data.get('bot_id') == bot['bot_id'] and data.get('is_live') is not False:
            return None
        if row.get('scope') == 'read_bot_status' and data.get('bot_id') == bot['bot_id'] and not same_supplied_identity(data):
            return None
        if row.get('scope') == 'read_bot_status' and data.get('bot_id') == bot['bot_id'] and any(
                key in data and key in bot and data[key] != bot[key] for key in ('mode','operational_status','is_active')):
            return None
        if row.get('scope') == 'read_review_history' and any(isinstance(item, dict) and item.get('bot_id') == bot['bot_id']
                and item.get('is_live') is not False for item in data.get('latest_bot_decisions') or []):
            return None
        candidates = ([data.get('latest_decision')] if row.get('scope') == 'read_bot_status'
            and type(data.get('bot_id')) is int and data['bot_id'] == bot['bot_id'] and data.get('is_live') is False
            else [item for item in data.get('latest_bot_decisions') or [] if isinstance(item, dict)
                and type(item.get('bot_id')) is int and item['bot_id'] == bot['bot_id'] and item.get('is_live') is False]
            if row.get('scope') == 'read_review_history' else [])
        for decision in candidates:
            if not isinstance(decision, dict) or not same_supplied_identity(decision):
                return None
            fact = (decision.get('decision_id'), decision.get('action'),
                _source_moment(decision.get('decision_at'), None),
                bounded_decision_reason(decision.get('decision_reason') or decision.get('reason') or decision.get('safety_reason')))
            if type(fact[0]) is not int or fact[0] <= 0 or fact[1] not in {'hold','buy','sell'} or not fact[2]:
                return None
            decisions.append((fact, decision))
    if not decisions or any(item[0] != decisions[0][0] for item in decisions):
        return None
    return parent, bot, scoped, decisions[0][1]


def account_held_plan_read_target(question, evidence):
    """Select dependent reads from the complete owner account, never the page."""
    portfolios = [row['data'] for row in evidence if row.get('scope') == 'read_portfolio'
        and row.get('status') == 'completed' and not row.get('asset')
        and isinstance(row.get('data'), dict)]
    if (not portfolios or any(row.get('environment') not in (None, 'paper') for row in portfolios)
            or any(_account_snapshot_facts(row) != _account_snapshot_facts(portfolios[0]) for row in portfolios)):
        return None
    resolved = _account_held_plan_parent(evidence, portfolios[0].get('bots'), question=question)
    if resolved is None:
        return None
    parent, bot = resolved
    return dict(asset=parent['symbol'],quote_currency=parent['quote_currency'],
        setup_id=parent['setup_id'],strategy_id=bot['strategy_id'],bot_id=bot['bot_id'],
        market_id=parent['market_id'],environment='paper')


def account_inventory_plan_projection_needed(question, evidence):
    """The existing typed renderer owns this proven partial-account explanation."""
    from backend.services.finn_v2_coach_evidence_plan import account_portfolio_coaching_request
    if not account_portfolio_coaching_request(question):
        return False
    portfolios = [row['data'] for row in evidence if row.get('scope') == 'read_portfolio'
                  and row.get('status') == 'completed' and not row.get('asset')
                  and isinstance(row.get('data'),dict)]
    if not portfolios:
        return False
    if _account_held_plan_context(evidence, portfolios[-1].get('bots'), question=question):
        return True
    if not _sole_paper_inventory_plan(question,evidence,portfolios[-1].get('bots')):
        return False
    return True  # Full typed rendering is preferred; inventory fallback remains bounded.


def render_account_portfolio_source_fallback(
    *, question: str, evidence: tuple[dict[str, Any], ...], locale: str = "nl",
    user_time_zone: str | None = None,
    inventory_only: bool = False,
) -> str | None:
    """Keep a verified whole-Paper-account answer useful after rejected prose.

    The aggregate is never reconstructed from budgets or a partial asset
    projection. A plan requires a proved parent of the sole account bot or
    uniquely held position; zero-position sibling bots stay in account totals.
    """
    if (not str(locale).lower().startswith("nl")
            or not re.search(r"\b(?:portefeuille|portfolio)\b", question, re.I)
            or re.search(r"\bLive\b", question, re.I)):
        return None
    sources = [item for item in evidence if item.get("scope") == "read_portfolio"
               and item.get("status") == "completed" and not item.get("asset")
               and isinstance(item.get("data"), dict)]
    if not sources or any(_account_snapshot_facts(row["data"]) != _account_snapshot_facts(sources[-1]["data"]) for row in sources):
        return None
    portfolio = sources[-1]["data"]
    bots = portfolio.get("bots")
    global_data = portfolio.get("global") or {}
    amounts = _account_paper_snapshot_amounts(portfolio)
    if amounts is None:
        return None
    total, cash, value, cost = amounts
    lines = [f"Je Paper-portefeuille is €{_money(total)} waard: €{_money(cash)} kas "
             f"en €{_money(value)} huidige positiewaarde. De kostprijs van die posities is €{_money(cost)}."]
    if at := _source_moment(portfolio.get("read_at"), user_time_zone):
        lines.append(f"De Paper-portefeuille is uitgelezen op {at}.")
    profiles = [item["data"] for item in evidence if item.get("scope") == "read_profile"
                and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    if profiles and all(row == profiles[-1] for row in profiles) and isinstance(profiles[-1].get("portfolio_goal"), str):
        import json
        goal = " ".join(profiles[-1]["portfolio_goal"].split())[:400]
        if goal:
            lines.append("Je opgeslagen portefeuilledoel is " + json.dumps(goal, ensure_ascii=False) + ".")
    from backend.services.finn_v2_coach_evidence_plan import account_portfolio_coaching_request
    account_coaching = account_portfolio_coaching_request(question)
    if account_coaching:
        from backend.services.finn_v2_profile_readback import _NL_VALUES
        stable_profile = profiles[-1] if profiles and all(row == profiles[-1] for row in profiles) else None
        profile = (stable_profile or {}).get("trader_profile") or {}
        labels = list(dict.fromkeys(
            str(_NL_VALUES[value]) for field in ("trader_types", "risk_profiles", "primary_timeframes")
            for value in (profile.get(field) if isinstance(profile.get(field), list) else [])
            if isinstance(value, str) and value in _NL_VALUES
        )) if isinstance(profile, dict) else []
        if labels:
            lines.append("Je opgeslagen profiel noemt " + ", ".join(labels) + ".")
        elif not stable_profile:
            lines.append("Je opgeslagen profiel kan ik in deze uitlezing niet eenduidig bevestigen; ik vul je voorkeuren niet in.")
        else:
            lines.append("In deze profieluitlezing is geen handelsstijl of risicovoorkeur beschikbaar.")
        if cash > value:
            lines.append("Je Paper-verdeling ligt nu vooral in kas, tegenover minder geld in open posities.")
        elif value > cash:
            lines.append("Je Paper-verdeling ligt nu vooral in open posities, tegenover een kleinere kaspositie.")
        else:
            lines.append("Kas en open positiewaarde zijn in deze Paper-uitlezing gelijk.")
        lines.append("Voor jouw plancontrole moeten de voorwaarden van de gekozen Paper-bot naast die voorkeuren staan; "
                     "de rekeningtotalen alleen bewijzen niet welk plan daarbij past.")
        lines.append("Wil je eerst de voorwaarden van één Paper-bot aan je profiel toetsen, "
                     "of de gewenste verdeling tussen kas en posities bespreken?")
    if account_coaching and not inventory_only and (context := _account_held_plan_context(evidence, bots, question=question)):
        parent, held_bot, scoped, decision = context
        focus_question = f"Wat betekent de score voor mijn {parent['pair']}-plan? Lees alleen."
        topics = ("setup", "score")
        plan = render_coach_source_fallback(asset=parent['symbol'], topics=topics, evidence=scoped,
            question=focus_question, selected_setup_id=parent['setup_id'], user_time_zone=user_time_zone)
        if plan and coach_source_coverage_gap(asset=parent['symbol'], topics=topics, evidence=scoped,
                answer=plan, question=focus_question, selected_setup_id=parent['setup_id'], user_time_zone=user_time_zone) is None:
            from backend.services.finn_v2_coach_evidence_plan import safe_setup_choice_name
            # Keep account-wide totals/profile; replace only the generic choice.
            lines = lines[:-2]
            lines.append(f"Je open Paper-positie hoort volgens de huidige gebruikersgegevens bij bot {held_bot['bot_id']} "
                         f"en setup ‘{safe_setup_choice_name(parent['name'])}’ ({parent['pair']}).")
            lines.append(plan)
            from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason
            reason = bounded_decision_reason(decision.get('decision_reason') or decision.get('reason') or decision.get('safety_reason'))
            moment = _source_moment(decision['decision_at'], user_time_zone)
            lines.append(f"Afzonderlijk opgeslagen Paper-besluit van bot {held_bot['bot_id']}: {decision['action']} op {moment}."
                         + (f" Opgeslagen beslisreden: ‘{reason}’." if reason else "")
                         + " Dit besluit bewijst geen uitgevoerde order of historisch orderpaar.")
            state = {"paused": "gepauzeerd", "active": "actief"}.get(held_bot.get("operational_status"))
            if state:
                mode = " in handmatige modus" if held_bot.get("mode") == "manual" else ""
                lines.append(f"Deze Paper-bot staat volgens de portefeuillezing {state}{mode}.")
            lines.append("Toets deze planvoorwaarden ook aan je opgeslagen profiel en portefeuilledoel.")
            return "\n".join(lines)
    if len(bots) == 1 and not inventory_only:
        bot = bots[0]
        asset = str(bot.get("symbol") or "").upper()
        setups = _rows(evidence, "read_active_setup", asset)
        strategies = _rows(evidence, "read_linked_strategy", asset)
        linked_bots = _rows(evidence, "read_linked_bot", asset)
        if (asset in DEFAULT_ASSET_CATALOG and type(bot.get("setup_id")) is int
                and len(setups) == len(strategies) == len(linked_bots) == 1
                and setups[0].get("setup_id") == bot["setup_id"]
                and strategies[0].get("setup_id") == bot["setup_id"]
                and strategies[0].get("strategy_id") == bot.get("strategy_id")
                and strategies[0].get("market_id") == setups[0].get("market_id")
                and strategies[0].get("pair") == setups[0].get("pair")
                and linked_bots[0].get("bot_id") == bot.get("bot_id")
                and linked_bots[0].get("is_live") is False
                and linked_bots[0].get("setup_id") == bot["setup_id"]
                and linked_bots[0].get("strategy_id") == bot.get("strategy_id")
                and linked_bots[0].get("market_id") == setups[0].get("market_id")
                and linked_bots[0].get("pair") == setups[0].get("pair")
                and bot.get("price_quote_currency") == setups[0].get("quote_currency")):
            plan = render_coach_source_fallback(
                asset=asset, topics=("profile", "setup", "score"), evidence=evidence,
                question=question, user_time_zone=user_time_zone,
            )
            if plan:
                lines.append(plan)
                if strategies[0].get("price_currency_status") == "unconfirmed":
                    lines.append("De valuta van de opgeslagen prijsniveaus is niet bevestigd; "
                                 "die niveaus vergelijk ik daarom niet met actuele koersen.")
                return "\n".join(lines)
    if account_coaching:
        # Inventory facts can identify the sole saved parent without pretending
        # that a score/decision was fetched by this partial personal-context read.
        setup = _sole_paper_inventory_plan(question, evidence, bots)
        full_plan,score_read,decision_read = _account_inventory_read_state(setup,bots[0],evidence) if setup else (False,False,False)
        if setup:
            import json
            lo,hi = (_number(setup.get(key)) for key in ('min_benchmark_score','max_benchmark_score'))
            band = ''
            if lo is not None and hi is not None and 0 <= Decimal(lo.replace(',','.')) <= Decimal(hi.replace(',','.')) <= 100:
                band = f', met opgeslagen scoreband {lo}–{hi}'
            elif lo is not None and hi is None and 0 <= Decimal(lo.replace(',','.')) <= 100:
                band = f', met opgeslagen scoreondergrens {lo}'
            elif hi is not None and lo is None and 0 <= Decimal(hi.replace(',','.')) <= 100:
                band = f', met opgeslagen scorebovengrens {hi}'
            elif _setup_has_no_score_filter(setup):
                band = ', zonder opgeslagen scorefilter'
            # Drop the generic two-option ending, retaining account/profile facts.
            lines = lines[:-2]
            lines.append('Je gelezen planinventaris bevat één plan: ' + json.dumps(setup['name'],ensure_ascii=False)
                         + f" voor {setup['pair']}{band}; dit is gekoppeld aan je Paper-bot.")
            # A market-match read can arrive in a separate Responses call from
            # the account read. Its score belongs to this plan only when the
            # complete match row repeats the inventory's owner parent and
            # instrument; the account totals alone cannot supply that link.
            match_reads = [row for row in evidence if row.get('scope') == 'read_setup_market_matches']
            matches = [row['data'] for row in match_reads
                if row.get('scope') == 'read_setup_market_matches'
                and row.get('status') == 'completed' and isinstance(row.get('data'), dict)]
            matched = []
            for market in matches:
                candidates = market.get('matches')
                if (market.get('source_status') != 'available'
                        or not isinstance(candidates, list)
                        or any(market.get(key) != setup.get(key)
                               for key in ('symbol', 'pair', 'quote_currency', 'market_id'))):
                    continue
                for candidate in candidates:
                    lower = _number(setup.get('min_benchmark_score'))
                    upper = _number(setup.get('max_benchmark_score'))
                    score_number = _number(candidate.get('benchmark_score')) if isinstance(candidate, dict) else None
                    observed_relation = (score_number is not None and lower is not None and upper is not None
                        and 0 <= Decimal(lower.replace(',', '.')) <= Decimal(upper.replace(',', '.')) <= 100
                        and Decimal(lower.replace(',', '.')) <= Decimal(score_number.replace(',', '.'))
                            <= Decimal(upper.replace(',', '.')))
                    benchmark_component = ((candidate.get('components') or {}).get('benchmark') or {}) if isinstance(candidate, dict) else {}
                    if (isinstance(candidate, dict) and candidate.get('setup_id') == setup['setup_id']
                            and candidate.get('trading_pair') == setup['pair']
                            and candidate.get('market_id') == setup['market_id']
                            and candidate.get('quote_currency') == setup['quote_currency']
                            and candidate.get('benchmark_score') == market.get('benchmark_score')
                            and score_number is not None and lower is not None and upper is not None
                            and benchmark_component.get('minimum') == float(Decimal(lower.replace(',', '.')))
                            and benchmark_component.get('maximum') == float(Decimal(upper.replace(',', '.')))
                            and candidate.get('status') == ('within_conditions' if observed_relation else 'outside_conditions')):
                        matched.append((market, candidate))
            if (matched and len(matched) == len(matches) == len(match_reads)
                    and all(item[1] == matched[0][1] and item[0].get('oldest_indicator_source_observed_at')
                            == matched[0][0].get('oldest_indicator_source_observed_at') for item in matched)):
                market, candidate = matched[0]
                score_value = _number(candidate.get('benchmark_score'))
                clock = _source_moment(market.get('oldest_indicator_source_observed_at'), user_time_zone)
                if score_value is not None and clock:
                    lines.append(f"De laatst beschikbare {setup['pair']}-benchmarkscore is {score_value}; "
                        f"de oudste indicatorbron is van {clock}. Deze score valt "
                        + ('buiten' if candidate['status'] == 'outside_conditions' else 'binnen')
                        + ' de opgeslagen scoreband van dit plan.')
            if not score_read and not decision_read:
                lines.append('Voor dit plan ontbreken in deze uitlezing de actuele score en het botbesluit.')
            elif not decision_read:
                lines.append('Voor dit plan ontbreekt in deze uitlezing het botbesluit.')
            elif not score_read:
                lines.append('Voor dit plan ontbreekt in deze uitlezing de actuele score.')
            if not full_plan:
                lines.append('De actuele setup, gekoppelde strategie en botkoppeling zijn in deze uitlezing nog niet samen voor dit plan geverifieerd; '
                             'de planinventaris bewijst niet of de voorwaarden nu vervuld zijn.')
            missing = ['het actuele plan en de gekoppelde strategie'] if not full_plan else []
            if not score_read:
                missing.append('de bijbehorende score')
            if not decision_read:
                missing.append('het besluit van deze Paper-bot')
            if missing:
                lines.append(f"Volgende controle voor {setup['pair']}: lees " + ', '.join(missing)
                    + ' en toets die aan de opgeslagen voorwaarden en je voorkeuren. Wil je dat plan nu verder bekijken?')
        return "\n".join(lines)
    lines.append("Welke bot of welk plan wil je verder bekijken?")
    return "\n".join(lines)



def account_portfolio_coaching_gap(*, question, evidence, answer):
    """A complete Paper total is not the whole requested personal interpretation."""
    from backend.services.finn_v2_coach_evidence_plan import account_portfolio_coaching_request
    if not account_portfolio_coaching_request(question):
        return None
    portfolios = [item["data"] for item in evidence if item.get("scope") == "read_portfolio"
                  and item.get("status") == "completed" and not item.get("asset")
                  and isinstance(item.get("data"), dict)]
    if not portfolios or any(row.get("environment") not in {None, "paper"} for row in portfolios):
        return None
    # This additional interpretation contract needs a complete valued account.
    # Older bounded cash/budget reads retain their existing answer contract.
    if any(row.get("valuation_available") is not True
           or "paper_bot_portfolio_valuation" not in (row.get("covered_scopes") or [])
           or any(_number((row.get("global") or {}).get(key)) is None for key in (
               "total_equity", "cash_balance", "current_position_value", "invested_value"))
           for row in portfolios):
        return None
    from backend.services.finn_v2_profile_readback import _NL_VALUES
    profiles = [item["data"] for item in evidence if item.get("scope") == "read_profile"
                and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    stable = profiles[-1] if profiles and all(row == profiles[-1] for row in profiles) else {}
    profile = stable.get("trader_profile") or {}
    labels = [str(_NL_VALUES[value]).casefold() for field in ("trader_types", "risk_profiles", "primary_timeframes")
              for value in (profile.get(field) if isinstance(profile.get(field), list) else [])
              if isinstance(value, str) and value in _NL_VALUES
              ] if isinstance(profile, dict) else []
    text = answer.casefold()
    goal = stable.get("portfolio_goal")
    personal_fact = any(label in text for label in labels) or (
        isinstance(goal, str) and goal.strip() and goal.casefold() in text)
    if not personal_fact and (labels or goal or not re.search(r"profiel[^.!?]{0,100}(?:uitlezing|beschikbaar|bevestigen)", text)):
        return "account_preference_interpretation_missing"
    if any(_account_snapshot_facts(row) != _account_snapshot_facts(portfolios[-1]) for row in portfolios):
        return "account_snapshot_conflict"
    totals=portfolios[-1].get("global") or {}
    cash=_number(totals.get("cash_balance"))
    value=_number(totals.get("current_position_value"))
    if cash is None or value is None:
        return "account_distribution_unverified"
    cash_value, position_value = Decimal(cash.replace(",", ".")), Decimal(value.replace(",", "."))
    relation = ("vooral in kas" if cash_value > position_value else
                "vooral in open posities" if position_value > cash_value else
                "kas en open positiewaarde zijn in deze paper-uitlezing gelijk")
    distribution = relation in text
    plan_check = re.search(r"(?:toets|controleer|vergelijk|voorwaarden)[^.!?]{0,120}(?:profiel|voorkeur|plan)|(?:profiel|voorkeur)[^.!?]{0,120}(?:toets|controleer|vergelijk|voorwaarden)", text)
    if not distribution or not plan_check:
        return "account_plan_interpretation_missing"
    if context := _account_held_plan_context(evidence, portfolios[-1].get("bots"), question=question):
        parent, _, _, _ = context
        if parent['name'].casefold() not in text or parent['pair'].casefold() not in text:
            return "account_held_plan_interpretation_missing"
    return None

def render_selected_setup_read_recovery(*, question, evidence, contract, locale="nl", user_time_zone=None):
    """Rebuild an exact owner-read setup-name choice; never reuse rejected prose."""
    if not str(locale).lower().startswith("nl") or not isinstance(contract, dict):
        return None
    targets = contract.get("targets") or []
    if (len(targets) != 1 or not isinstance(targets[0], dict)
            or type(targets[0].get("setup_id")) is not int or targets[0]["setup_id"] <= 0):
        return None
    target = targets[0]
    name = target.get("name")
    if (not isinstance(name, str) or question.strip().casefold() != name.strip().casefold()
            or str(contract.get("question") or question).strip().casefold() != question.strip().casefold()):
        return None
    asset = str((target.get("evidence") or {}).get("symbol") or "").upper()
    from backend.services.finn_v2_entity_resolution_service import FinnV2EntityResolutionService
    normalized_name = FinnV2EntityResolutionService._normalized_name
    inventories = [item["data"] for item in evidence
                   if item.get("scope") == "read_saved_setup_inventory"
                   and item.get("status") == "completed" and isinstance(item.get("data"),dict)]
    owner_inventories = [row for row in inventories if row.get("complete") is True
                        and {"asset_filter","quote_currency_filter","timeframe_filter"} <= row.keys()
                        and all(row.get(key) is None for key in (
                            "asset_filter","quote_currency_filter","timeframe_filter"))]
    if not owner_inventories:
        return None  # A literal label alone cannot disambiguate a filtered singleton.
    for inventory in owner_inventories:
        entries = inventory.get("setups")
        if (not isinstance(entries,list) or inventory.get("setup_count") != len(entries)
                or [row.get("setup_id") for row in entries if isinstance(row,dict)
                    and normalized_name(row.get("name")) == normalized_name(name)] != [target["setup_id"]]):
            return None
    # A later covering projection must not contradict that unique owner label.
    if any([row.get("setup_id") for row in inventory.get("setups") or [] if isinstance(row,dict)
            and normalized_name(row.get("name")) == normalized_name(name)] != [target["setup_id"]]
           for inventory in inventories if inventory.get("complete") is True):
        return None
    setups = _rows(evidence, "read_active_setup", asset)
    strategies = _rows(evidence, "read_linked_strategy", asset)
    if len(setups) != 1 or len(strategies) != 1 or setups[0].get("name") != name:
        return None
    setup, strategy = setups[0], strategies[0]
    if any(item.get("data") != expected for scope, expected in (
            ("read_active_setup", setup), ("read_linked_strategy", strategy))
           for item in evidence if item.get("scope") == scope and item.get("status") == "completed"):
        return None
    if (type(strategy.get("market_id")) is bool
            or type(strategy.get("setup_id")) is not int or strategy["setup_id"] != target["setup_id"]
            or type(strategy.get("strategy_id")) is not int
            or any(strategy.get(key) != setup.get(key) for key in ("symbol", "pair", "market_id"))
            or not _selected_setup_sources_match(evidence, asset, question, ("setup", "score"), target["setup_id"])):
        return None
    scoped = exact_pair_read_evidence(evidence, asset, str(setup.get("pair") or ""))
    if scoped is None or any(item not in scoped for item in evidence
                            if item.get("scope") in {"read_active_setup", "read_linked_strategy", "read_asset_scores"}):
        return None
    body = render_coach_source_fallback(asset=asset, topics=("setup", "score"), evidence=scoped,
        question=question, user_time_zone=user_time_zone, selected_setup_id=target["setup_id"])
    if not body:
        return None
    # Replace the generic closing check with the actual saved condition.
    body = body.split("\nVolgende stap:", 1)[0]
    no_filter = _setup_has_no_score_filter(setup)
    if no_filter:
        body += "\n- Deze setup heeft geen opgeslagen scorefilter."
    for fact in _setup_execution_fact_lines(setup, strategy):
        if fact not in body:
            body += "\n" + fact
    unknown_units = strategy.get("price_currency_status") == "unconfirmed"
    if unknown_units:
        body += "\n- De valuta van de opgeslagen prijsniveaus is niet bevestigd; ik vergelijk die niet met de actuele koers."
    linked = _rows(scoped, "read_linked_bot", asset)
    statuses = _rows(scoped, "read_bot_status", asset)
    paused = False
    if len(linked) == len(statuses) == 1:
        bot, status = linked[0], statuses[0]
        consistent = all(item.get("data") == expected for scope, expected in (
            ("read_linked_bot", bot), ("read_bot_status", status))
            for item in scoped if item.get("scope") == scope and item.get("status") == "completed")
        if (consistent and type(bot.get("bot_id")) is int and type(status.get("bot_id")) is int
                and bot["bot_id"] == status["bot_id"] and bot.get("is_live") is False
                and status.get("is_live") is False and type(bot.get("setup_id")) is int
                and bot["setup_id"] == target["setup_id"] and type(bot.get("strategy_id")) is int
                and bot["strategy_id"] == strategy["strategy_id"]
                and all(bot.get(key) == setup.get(key) for key in ("symbol", "pair", "market_id"))):
            status_name = {"paused": "gepauzeerd", "active": "actief"}.get(status.get("operational_status"))
            at = _source_moment(status.get("read_at"), user_time_zone)
            if status_name and at:
                body += f"\n- Botstatus: de Paper-bot staat {status_name}, uitgelezen op {at}."
                paused = status_name == "gepauzeerd"
            decision = status.get("latest_decision") or {}
            when = _source_moment(decision.get("decision_at"), user_time_zone)
            action = decision.get("action")
            from backend.services.finn_v2_source_moment_partial import _safe_reason
            reason = _safe_reason(decision.get("decision_reason"))
            if action in {"hold", "buy", "sell"} and when and reason:
                body += f"\n- Het opgeslagen besluit was {action} op {when}, omdat {reason}. Dit beschrijft dat besluit, niet een gevulde order."
    if unknown_units:
        body += ("\nVolgende stap: controleer of de bot gepauzeerd moet blijven en bevestig de valuta van de opgeslagen prijsniveaus."
                 if paused else "\nVolgende stap: bevestig de valuta van de opgeslagen prijsniveaus voordat je ze met de actuele koers vergelijkt.")
    elif no_filter:
        body += "\nVolgende stap: controleer de opgeslagen uitvoeringsplanning en huidige botstatus."
    else:
        body += "\nVolgende stap: vergelijk de gelezen benchmark met de opgeslagen voorwaarden van deze setup."
    return body


def fixed_execution_amount_scope_gap(answer,evidence):
    """A per-execution fixed amount does not prove a cumulative buying ban."""
    fixed_units = {(Decimal(amount.replace(',','.')),
                   row['data']['currency'].upper() if isinstance(row['data'].get('currency'),str) else None)
            for row in evidence
            if row.get('scope')=='read_linked_strategy' and row.get('status')=='completed'
            and isinstance(row.get('data'),dict) and row['data'].get('execution_mode')=='fixed'
            and (amount:=_number(row['data'].get('base_amount'))) is not None and Decimal(amount.replace(',','.'))>0}
    if not fixed_units:
        return None
    import json
    plain=answer.replace('*','').replace('`','')
    for row in evidence:
        data=row.get('data') or {}
        if row.get('scope')=='read_profile' and row.get('status')=='completed' and isinstance(data,dict):
            value=data.get('portfolio_goal')
            if isinstance(value,str):
                plain=plain.replace('Je opgeslagen portefeuilledoel is '+json.dumps(value,ensure_ascii=False),'')
    fixed = re.compile(
        r'(?:vast(?:e)?\s+(?:(?:strategie|order|uitvoerings)[- ]?)?bedrag|'
        r'fixed\s+(?:execution\s+)?amount|fester?\s+Betrag)', re.I,
    )
    acquisition = re.compile(
        r'\b(?:(?:(?:een|elke|iedere|nog\s+een|any|an?|every)\s+)?'
        r'(?:extra|aanvullende|verdere|additional|further)\s+'
        r'(?:koop|kopen|aankoop|aankopen|inleg|buy|purchase|investment)\w*|bijkop\w*|bij\s+kopen)\b', re.I,
    )
    rule_reference = r'(?:die|deze|vaste|this|that)\s+(?:(?:bedrag|amount)[- ]?)?(?:regel|rule)'
    denial_statement = re.compile(
        rf'\s*(?:{acquisition.pattern}\s+(?:is\s+geen\s+afwijking\s+van|'
        rf'is\s+not\s+a\s+(?:violation|deviation)\s+of|does\s+not\s+(?:violate|break))\s+{rule_reference}|'
        rf'(?:dat|dit|this|that)\s+is\s+(?:geen\s+bewijs\s+van\s+een\s+verbod\s+op|no\s+proof\s+of\s+a\s+ban\s+on)\s+{acquisition.pattern}|'
        rf'(?:(?:het|the)\s+{fixed.pattern}|dit|dat|this|that)\s+'
        rf'(?:betekent\s+niet\s+dat|does\s+not\s+mean\s+that)\s+'
        rf'(?:je\s+geen\s+{acquisition.pattern}\s+mag\s+doen|you\s+cannot\s+(?:make|place)\s+{acquisition.pattern}))'
        r'[.!]?\s*', re.I,
    )
    independent_prefix = re.compile(
        r'\s*(?:(?:de|je|jouw|mijn)\s+(?:score|benchmark(?:score)?)\s+(?:ligt|valt|is)\s+'
        r'(?:onder|boven|buiten)\s+(?:(?:je|jouw|de|mijn|opgeslagen)\s+)*'
        r'(?:koopzone|koopgrens|scoreband|scorevoorwaarde)|vandaag\s+is\s+geen\s+koopdag)'
        r'\s*[;,:]\s*(?P<fit>(?:(?:daarom|dus|daardoor)\s+)?past\s+)?', re.I,
    )
    independent_reference = r'(?:die\s+regel|(?:die|de|je)\s+(?:scorevoorwaarde|koopzone|koopgrens|instapvoorwaarde))'
    independent_suffix = re.compile(
        rf'\s+(?:zou\s+(?:dus\s+)?een\s+afwijking\s+van\s+{independent_reference}\s+zijn|'
        rf'is\s+(?:(?:dus|daarom|daardoor)\s+)?een\s+afwijking\s+van\s+{independent_reference})[.!]?\s*', re.I,
    )
    independent_fit_suffix = re.compile(
        rf'\s+niet\s+bij\s+{independent_reference}[.!]?\s*', re.I,
    )
    specific_amount = re.compile(
        r'^\s*(?:(?:van|voor|of|for)\s+)?(?:(?P<currency_symbol>[€$])\s*(?P<symbol_amount>\d+(?:[.,]\d+)?)|'
        r'(?P<code_amount>\d+(?:[.,]\d+)?)\s*(?P<currency_code>EUR|USD|USDT)\b)', re.I,
    )
    def amount_unit(match):
        return (match.group('currency_code') or {'€':'EUR','$':'USD'}.get(match.group('currency_symbol')) or '').upper()
    unit_description = re.compile(
        rf'\s*(?:(?:bij|voor)\s+)?{acquisition.pattern}\s+'
        r'(?:geldt|gebruikt|uses)\s+(?:dit|dat|hetzelfde|the\s+same)\s+(?:bedrag|amount)\s+'
        r'(?:per\s+(?:uitvoering|order)|(?:per|for\s+each)\s+execution)[.!]?\s*', re.I,
    )
    restriction = re.compile(
        r'\b(?:geen|niet|no|not|cannot|verbod\w*|afwijk\w*|wijk\w*|overtre\w*|schend\w*|'
        r'beperk\w*|breek\w*|strijd|buiten|violat\w*|break\w*|deviat\w*|'
        r'limit\w*|restrict\w*|prevent\w*|prohibit\w*|forbid\w*|'
        r'alleen|uitsluitend|enige|only|maximaal|maximum)\b', re.I,
    )
    secondary_clause = re.compile(
        r';|\b(?:maar|toch|echter|but|however)\b|\b(?:en|and)\s+(?:je|jij|you|dus|therefore)\b', re.I,
    )
    comparison_claim = re.compile(r'\b(?:is\s+gelijk|komt\s+overeen|equals|matches|wijkt|differs)\b',re.I)
    clauses = re.split(r'(?<=[.!?])\s+|\n+', plain)
    for index, clause in enumerate(clauses):
        nearby = ' '.join(clauses[max(0,index-1):index+1])
        fixed_mentions = list(fixed.finditer(nearby))
        extra_mentions = list(acquisition.finditer(clause))
        if not fixed_mentions or not extra_mentions or not (restriction.search(clause) or comparison_claim.search(clause)):
            continue
        if len(extra_mentions)!=1:
            return 'fixed_execution_amount_extended_to_total_rule'
        extra = extra_mentions[0]
        # This is a bounded relation check, not a list of prohibition verbs:
        # generic further acquisitions cannot acquire a total/frequency rule
        # from execution size. Preserve only independently described scope.
        condition = independent_prefix.fullmatch(clause[:extra.start()])
        if condition:
            suffix = independent_fit_suffix if condition.group('fit') else independent_suffix
            if suffix.fullmatch(clause[extra.end():]):
                continue  # Entire consequence refers to the same condition.
        if denial_statement.fullmatch(clause):
            continue
        size = specific_amount.match(clause[extra.end():])
        if size and comparison_claim.search(clause) and len(fixed_units)!=1:
            return 'fixed_execution_amount_currency_unverified'
        if size and len(fixed_units)==1:
            source_amount,source_currency=next(iter(fixed_units))
            value=Decimal((size.group('symbol_amount') or size.group('code_amount')).replace(',','.'))
            relation=clause[extra.end()+size.end():]
            predicate=(r'\s*(?:wijkt\s+af\s+van|differs\s+from)\s+(?:het|the)\s+'
                       if value!=source_amount else
                       r'\s*(?:is\s+gelijk\s+aan|komt\s+overeen\s+met|equals|matches)\s+(?:het|the)\s+')
            comparison = re.match(predicate+fixed.pattern,relation,re.I)
            source_size = specific_amount.match(relation[comparison.end():]) if comparison else None
            if source_size and not secondary_clause.search(clause):
                declared=Decimal((source_size.group('symbol_amount') or source_size.group('code_amount')).replace(',','.'))
                tail=relation[comparison.end()+source_size.end():]
                if (source_currency not in {'EUR','USD','USDT'} or amount_unit(size)!=source_currency
                        or amount_unit(source_size)!=source_currency):
                    return 'fixed_execution_amount_currency_unverified'
                if (source_currency in {'EUR','USD','USDT'} and amount_unit(size)==source_currency
                        and amount_unit(source_size)==source_currency and declared==source_amount and re.fullmatch(
                        r'\s*(?:per\s+(?:uitvoering|order|execution))?[.!]?\s*',tail,re.I)):
                    continue  # A complete proved size comparison, not permission.
        if unit_description.fullmatch(clause):
            continue  # Describing the same amount per order is not a total rule.
        return 'fixed_execution_amount_extended_to_total_rule'
    return None
