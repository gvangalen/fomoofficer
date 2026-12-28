"""A bounded, source-only answer when a multi-source clock claim fails.

The model's rejected wording is never reused here. Only completed reads from
the current turn can contribute account facts; ambiguous facts stay open.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re
from typing import Any

from backend.services.asset_catalog_service import (
    mentioned_catalog_symbols, positive_trading_pair_mentions,
)


_PAIR = re.compile(r"\b([A-Z][A-Z0-9]*)/(EUR|USD|USDT)\b", re.I)
_BOT_ID = re.compile(r"\bbot\s*#?\s*(\d+)\b", re.I)
_FACTUAL_SCORE_PROJECTED_FIELDS = frozenset({"benchmark_score", "oldest_indicator_source", "availability"})
_MEASUREMENT_RECENCY_QUESTION = re.compile(
    r"[.!?]\s*(?:zijn\s+(?:dit|dat|deze)(?:\s+scores)?\s+"
    r"(?:nieuwe?\s+)?(?:actuele?\s+)?metingen|"
    r"zijn\s+deze\s+metingen\s+(?:nieuw|actueel))\s*\?[\s.!?]*$", re.I,
)


def is_mixed_bot_position_question(question: str) -> bool:
    """A named bot and another asset's position need one bounded source answer."""
    assets = mentioned_catalog_symbols(question)
    bot_assets = {
        match.group(1).upper() for match in re.finditer(
            r"\b([A-Z]{2,10})[-\s]+bot\s*#?\s*\d+\b", question, re.I,
        )
    }
    position_assets = {
        match.group(1).upper() for match in re.finditer(
            r"\b([A-Z]{2,10})[-\s]+(?:Paper[-\s]+)?(?:positie|position)\b",
            question, re.I,
        )
    }
    return bool(_BOT_ID.search(question) and bot_assets & assets
                and position_assets & assets and len(assets) > 1
                and any(bot != position for bot in bot_assets for position in position_assets))


def _quantity(value: Any) -> str | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not number.is_finite() or number < 0:
        return None
    if number == 0:
        return "0"
    return format(number.normalize(), "f").replace(".", ",")


def _score(value: Any) -> str | None:
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    if not number.is_finite() or not 0 <= number <= 100:
        return None
    return format(number.normalize(), "f").replace(".", ",")


def _single(rows: list[Any]) -> Any | None:
    """Use a fact only when repeated reads agree exactly."""
    return rows[0] if rows and all(row == rows[0] for row in rows) else None


def _safe_reason(value: Any) -> str | None:
    # Match only fixed phrases emitted by our bot engine. Never echo source text.
    return {
        "Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.":
            "de opgeslagen setupvoorwaarden niet bij de actuele benchmark passen",
        "Opgeslagen setupvoorwaarden passen niet bij de actuele scores.":
            "de opgeslagen setupvoorwaarden niet bij de actuele scores passen",
    }.get(value) if isinstance(value, str) else None


def _multi_bot_pair_followup_question(completed: list[dict[str, Any]], bot_ids: set[int]) -> str:
    """Ask only for a relation that the two owner decisions did not prove."""
    unbound = {row.get("bot_id") for item in completed
        if item.get("scope") == "read_review_history" and item.get("status") == "completed"
        and isinstance(item.get("data"), dict)
        for row in item["data"].get("latest_bot_decisions") or []
        if isinstance(row, dict) and row.get("bot_id") in bot_ids
        and row.get("bot_pair_bound") is not True}
    if len(unbound) == 1:
        bot_id = next(iter(unbound))
        return (f"Wil je het ontbrekende vaste handelspaar van bot #{bot_id} in de "
                "opgeslagen botconfiguratie laten controleren?")
    return "Welke opgeslagen planrelatie wil je voor deze afzonderlijke besluiten laten controleren?"


def _multi_bot_decision_partial(
    question: str, completed: list[dict[str, Any]], bot_ids: set[int],
    user_time_zone: str | None = None, *, allow_single: bool = False,
) -> str | None:
    """Keep a named multi-bot comparison useful when model prose is rejected."""
    if len(bot_ids) < (1 if allow_single else 2) or not re.search(
        r"\b(?:besluit\w*|beslissing\w*|beoordeling\w*|voorstel\w*)\b",
        question, re.I,
    ):
        return None
    historical = bool(re.search(
        r"\b(?:vorige|afgelopen|historisch\w*|op\s+\d{1,2}\s+\w+\s+20\d{2})\b",
        question, re.I,
    ))
    if historical and re.search(r"\b(?:laatst\w*|latest|recent\w*)\b", question, re.I):
        # A mixed latest/historical request needs per-bot time binding.
        return None
    rows_by_bot: dict[int, dict[str, list[dict[str, Any]]]] = {
        bot_id: {"latest_bot_decisions": [], "referenced_bot_decisions": []}
        for bot_id in bot_ids
    }
    for item in completed:
        if item.get("scope") != "read_review_history":
            continue
        for source in ("latest_bot_decisions", "referenced_bot_decisions"):
            for row in item["data"].get(source) or []:
                if isinstance(row, dict) and type(row.get("bot_id")) is int \
                        and row["bot_id"] in bot_ids:
                    rows_by_bot[row["bot_id"]][source].append(row)
    if not any(any(group.values()) for group in rows_by_bot.values()):
        return None
    lines: list[str] = []
    paper_only = bool(re.search(r"\bPaper\b", question, re.I)) \
        and not re.search(r"\bLive\b", question, re.I)
    live_only = bool(re.search(r"\bLive\b", question, re.I)) \
        and not re.search(r"\bPaper\b", question, re.I)
    actions = {
        "hold": "wachten; dit besluit bewijst geen order",
        "buy": "kopen als besluit, niet automatisch een gevulde order",
        "sell": "verkopen als besluit, niet automatisch een gevulde order",
    }
    for bot_id in sorted(bot_ids):
        groups = rows_by_bot[bot_id]
        source = ("referenced_bot_decisions" if historical else "latest_bot_decisions")
        if not groups[source] and not historical:
            source = "referenced_bot_decisions"
        row = _single(groups[source])
        if row is None:
            lines.append(f"Voor bot #{bot_id} kan ik geen eenduidig opgeslagen besluit bevestigen.")
            continue
        is_live = row.get("is_live")
        if (type(is_live) is not bool
                or (paper_only and is_live is not False)
                or (live_only and is_live is not True)):
            requested = (f"{('Paper' if paper_only else 'Live')}-besluit in de gevraagde omgeving"
                         if paper_only or live_only else "besluit met een bevestigde omgeving")
            lines.append(f"Voor bot #{bot_id} kan ik geen {requested} bevestigen.")
            continue
        action = str(row.get("action") or "").lower()
        safety_state = str(row.get("safety_state") or "").lower()
        decision = ("geblokkeerd; een koopvoorstel of order is niet bewezen"
                    if safety_state in {"blocked", "error"}
                    else actions.get(action, "niet eenduidig vastgelegd"))
        moment = "laatste" if source == "latest_bot_decisions" else "gevonden historische"
        environment = "Live" if is_live else "Paper"
        from backend.services.finn_v2_coach_source_fallback import _source_moment
        decision_at = _source_moment(row.get("decision_at"), user_time_zone)
        # Keep bot ID and its clock in one proposition so the common clock
        # verifier cannot lose the actor at a sentence boundary.
        state, separator, note = decision.partition("; ")
        at = f", op {decision_at}" if decision_at else ", beslismoment onbevestigd"
        line = f"Bot #{bot_id} ({environment}): het {moment} opgeslagen besluit is {state}{at}."
        if separator:
            line += f" {note}."
        pair = str(row.get("pair") or "").upper()
        if row.get("bot_pair_bound") is True and _PAIR.fullmatch(pair):
            line += f" Het vaste botpaar is {pair}."
        else:
            line += " Een vast handelspaar voor deze bot is niet bevestigd."
        reason = str(row.get("decision_reason") or row.get("safety_reason") or "").strip()
        if reason:
            line += f" Opgeslagen besluitreden: {' '.join(reason.split())[:300].rstrip('.')}."
        lines.append(line)
    return "\n\n".join(lines)



def _factual_score_request_fields(question: str) -> frozenset[str] | None:
    """Distinguish another request type from uncovered factual score fields."""
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
    from backend.services.finn_v2_source_moment_claims import _DATE_ONLY, _MONTH_PATTERN
    # A current score read cannot answer a requested historical instant.
    if (_DATE_ONLY.search(question)
            or re.search(r"\b\d{1,2}\s+(?:" + _MONTH_PATTERN + r")\b", question, re.I)
            or re.search(r"\b\d{1,2}[-/]\d{1,2}(?:[-/]\d{2,4})?\b|\b(?:gisteren|eergisteren|vorige|afgelopen|historisch\w*|yesterday|previous|historical|last week|gestern|was|waren)\b", question, re.I)):
        return None
    facts = FinnV2RequestPreprocessorService().preprocess(message=question)
    if (facts.action_polarity != "read" or facts.financial_execution_intent or facts.guidance_requested
            or set(facts.explicit_entities) & {"portfolio", "plan", "setup", "strategy", "bot", "profile", "report"}
            or not re.search(r"\b(?:score\w*|benchmark\w*)\b", question, re.I)
            or re.search(r"\b(?:wat is een|wat betekent een|definieer|definition|weging\w*|configur\w*)\b", question, re.I)):
        return None
    fields = _covered_factual_score_fields(question)
    if fields:
        return fields
    text = _factual_score_projection_text(question)
    if text is not None and re.fullmatch(
        r"\s*(?:wat\s+is\s+(?:de\s+)?score|welke\s+score\s+is)\s+van\s+(?:de\s+)?"
        r"oudste\s+(?:onderliggende\s+)?(?:indicatorbron|meting)"
        r"(?:\s+(?:van|voor)\s+@pair@(?:\s*(?:,|en)\s*@pair@)*)?[\s.!?]*", text,
    ):
        return frozenset({"oldest_indicator_score"})
    return frozenset()


def factual_score_read_pairs(question: str, evidence) -> set[str] | None:
    """Resolve only a fully covered factual score read, never plan advice."""
    from backend.services.asset_catalog_service import (
        DEFAULT_ASSET_CATALOG, excluded_trading_pair_mentions, positive_catalog_symbol_mentions,
    )
    fields = _factual_score_request_fields(question)
    if not fields or not fields <= _FACTUAL_SCORE_PROJECTED_FIELDS:
        return None
    pairs = {f"{base}/{quote}" for base, quote in positive_trading_pair_mentions(question)}
    excluded = {f"{base}/{quote}" for base, quote in excluded_trading_pair_mentions(question)}
    if pairs & excluded:
        return None
    completed = [item for item in evidence if item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    scores = [item["data"] for item in completed if item.get("scope") == "read_asset_scores"]
    def identity(row):
        asset, quote, market = row.get("symbol"), row.get("quote_currency"), row.get("market_id")
        pair = row.get("pair")
        catalog = DEFAULT_ASSET_CATALOG.get(asset) or {}
        if not catalog or not isinstance(pair, str) or not _PAIR.fullmatch(pair):
            return None
        bound = (type(market) is int and market > 0) or (
            market is None and catalog.get("asset_class") in {"stock", "etf"}
            and quote == catalog.get("quote_currency"))
        return (asset, quote, market, pair) if bound and pair == f"{asset}/{quote}" else None
    named_assets = positive_catalog_symbol_mentions(question)
    if not pairs:
        if _PAIR.search(question):
            return None  # An explicitly excluded subject is not absent.
        active = [item["data"] for item in completed if item.get("scope") == "read_active_asset"]
        subject = _single(active)
        subject_identity = identity(subject) if subject else None
        if (not subject_identity or (named_assets and named_assets != {subject_identity[0]})
                or subject_identity[3] in excluded
                or any(identity(row) != subject_identity for row in active)):
            return None
        matching = [row for row in scores if identity(row) == subject_identity]
        if not matching or len(matching) != len(scores) or _single(matching) is None:
            return None
        pairs = {subject_identity[3]}
    if named_assets and named_assets != {pair.split('/')[0] for pair in pairs}:
        return None
    for pair in pairs:
        current = [row for row in scores if row.get("pair") == pair]
        if (not current or _single(current) is None or identity(current[0]) is None
                or any(identity(row) != identity(current[0]) for row in current)):
            return None
    return pairs



def _coherent_unavailable_score(data: dict[str, Any]) -> bool:
    if (data.get('source_status') not in {'missing_scores','invalid_weights','stale_sources','unverified_scores'}
            or 'benchmark_score' not in data or data['benchmark_score'] is not None):
        return False
    statuses=data.get('component_source_status')
    scores=data.get('reported_scores')
    if not isinstance(statuses, dict) or not isinstance(scores, dict):
        return False
    keys=('market_score','macro_score','technical_score')
    allowed={'fresh','missing_score','unverified','stale_source','score_rebuild_pending'}
    return all(statuses.get(key) in allowed and key in scores
               and ((_score(scores[key]) is not None and type(scores[key]) is not bool)
                    if statuses[key]=='fresh' else scores[key] is None) for key in keys) and (
        data['source_status']=='invalid_weights' or any(statuses[key]!='fresh' for key in keys))

def has_unverified_factual_score_read(question: str, evidence) -> bool:
    pairs = factual_score_read_pairs(question, evidence)
    return bool(pairs and any(item.get("scope") == "read_asset_scores" and item.get("status") == "completed"
        and isinstance(item.get("data"), dict) and item["data"].get("pair") in pairs
        and _coherent_unavailable_score(item["data"]) for item in evidence))


def _factual_score_projection_text(question: str) -> str | None:
    """Normalize only parsed instruments and complete read-only directives."""
    if any(token in question.casefold() for token in ("@pair@", "@asset@")):
        return None  # A user-supplied placeholder is not a parsed pair.
    text = _PAIR.sub("@pair@", question.casefold())
    # Catalog recognition is syntax only here. The current-read selector
    # still proves that this named asset belongs to the actual exact pair.
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG
    for symbol in mentioned_catalog_symbols(question):
        if (DEFAULT_ASSET_CATALOG.get(symbol) or {}).get("asset_class") not in {"crypto", "stock", "etf"}:
            continue
        text = re.sub(rf"\b{re.escape(symbol.casefold())}\b", "@asset@", text)
    text = re.sub(r"^\s*ik\s+bedoel\s+@pair@\s*,?\s*niet\s+@pair@\s*[.!?]?", " ", text)
    text = re.sub(r"\b(?:lees\s+alleen|alleen\s+lezen|verander\s+niets)\b", " ", text)
    text = re.sub(r"\bhoud\s+beide\s+paren\s+gescheiden\b", " ", text)
    text = re.sub(r",\s*niet\s+@pair@\s*(?=[.!?]|$)", " ", text)
    return text


def _covered_factual_score_fields(question: str) -> frozenset[str]:
    """Prove the independent fields and relations covered by this renderer.

    Callers must separately prove factual intent and the current instrument.
    """
    text = _factual_score_projection_text(question)
    if text is None:
        return frozenset()
    recency = _MEASUREMENT_RECENCY_QUESTION.search(text)
    if recency:
        # Consume a complete independent question, never discard an unknown
        # field or relation merely because it contains a freshness keyword.
        text = text[:recency.start()]
    article = r"(?:(?:de|het|die)\s+)?"
    qualifiers = r"(?:(?:laatst|laatste|meest\s+recent(?:e)?|beschikbare|bekende|huidige|actuele|geverifieerde|geldige)\s+){0,3}"
    benchmark = rf"{article}{qualifiers}(?:benchmarkscores?|benchmark|scores?)(?:\s*/\s*100)?"
    subject = r"(?:@pair@|@asset@)"
    bound_benchmark = rf"{article}{subject}\s*[-–—]?\s*{qualifiers}(?:benchmarkscores?|benchmark|scores?)(?:\s*/\s*100)?"
    oldest = rf"{article}oudste\s+(?:onderliggende\s+)?(?:indicatorbron|indicator(?:bron)?meting|bronmoment|bronmeting|bron|meting)"
    availability = rf"{article}(?:bronstatus|scorestatus|beschikbaarheid)"
    scope = rf"(?:\s+(?:van|voor)\s+{subject}(?:\s*(?:,|en)\s*{subject})*)?"
    field = rf"(?:{bound_benchmark}|{benchmark}|{oldest}|{availability}){scope}"
    # Coordination requests independent fields. Possession ('score van de
    # oudste bron') requests a different quantity and cannot be erased as
    # connector words. Unknown fields/relations remain outside this renderer.
    source_tail = r"(?:\s+met\s+(?:hun|de|het|bijbehorende)\s+oudste\s+(?:indicatorbron|bron|meting|bronmoment))?"
    request = rf"\s*(?:(?:wat|welke)\s+(?:is|zijn)\s+|(?:toon|geef|vergelijk)\s+)?{field}(?:\s*(?:,|en)\s*{field})*{source_tail}[\s.!?]*"
    if not re.fullmatch(request, text):
        return frozenset()
    fields = {name for name, pattern in (
        ("benchmark_score", r"\b(?:benchmarkscores?|benchmark|scores?)\b"),
        ("oldest_indicator_source", r"\boudste\b"),
        ("availability", r"\b(?:bronstatus|scorestatus|beschikbaarheid)\b"),
    ) if re.search(pattern, text)}
    if recency:
        fields.add("availability")
    return frozenset(fields)


def factual_score_answer_needs_recovery(question: str, evidence, answer: str) -> bool:
    """A factual read must expose each verified benchmark, not deny its existence."""
    pairs = factual_score_read_pairs(question, evidence)
    if not pairs:
        return False
    if (_covered_factual_score_fields(question) and re.search(
            r"\b(?:plan\w*|setup\w*|strateg\w*|scoreband\w*|scorezone\w*|koopzone\w*|scoregrens\w*|instapvoorwaard\w*)\b",
            answer, re.I)):
        # A current factual score request must not become dependent on old
        # plan evidence merely because the model appended an unasked clause.
        return True
    if has_unverified_factual_score_read(question, evidence):
        return True
    from backend.services.finn_v2_source_moment_claims import score_claim_contexts
    for pair in pairs:
        data = _single([item['data'] for item in evidence
                        if item.get('scope') == 'read_asset_scores'
                        and item.get('status') == 'completed'
                        and isinstance(item.get('data'), dict)
                        and item['data'].get('pair') == pair])
        value = _score(data.get('benchmark_score')) if data else None
        if value is not None and not score_claim_contexts(
                answer, float(value.replace(',', '.')), tuple(pair.split('/')),
                ambiguous=len(pairs) > 1, assertion_only=True):
            return True
    return False

def render_source_moment_partial(
    *, question: str, evidence: tuple[dict[str, Any], ...], locale: str = "nl",
    require_facts: bool = False, user_time_zone: str | None = None,
) -> str | None:
    """Recover a useful read-only answer without repeating an unverified clock."""
    language = str(locale or "nl").split("-")[0].lower()
    if language != "nl":
        return None
    requested_fields = _factual_score_request_fields(question)
    if requested_fields is not None and (not requested_fields or not requested_fields <= _FACTUAL_SCORE_PROJECTED_FIELDS):
        # Every entry point shares field coverage, including the inherited
        # generic source fallback. A truthful benchmark cannot replace an
        # explicitly requested indicator score or other uncovered quantity.
        return None
    assets = mentioned_catalog_symbols(question)
    mentioned_pairs = {match.group(0).upper() for match in _PAIR.finditer(question)}
    pairs = {f"{base}/{quote}" for base, quote in positive_trading_pair_mentions(question)
             if _PAIR.fullmatch(f"{base}/{quote}")}
    # A correction may name two pairs while requesting only one. Retain the
    # useful source-only recovery, but never render the explicitly excluded
    # market as another analysis merely because its read is also available.
    score_pair_correction = bool(
        len(pairs) == 1 and mentioned_pairs - pairs
        and re.search(r"\b(?:score\w*|benchmark\w*)\b", question, re.I)
    )
    factual_pairs = factual_score_read_pairs(question, evidence)
    from backend.services.finn_v2_bot_subject_claims import positive_bot_ids
    requested_bot_ids = positive_bot_ids(question)
    completed = [item for item in evidence if item.get("status") == "completed"
                 and isinstance(item.get("data"), dict)]
    if len(requested_bot_ids) > 1:
        from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
        facts = FinnV2RequestPreprocessorService().preprocess(message=question)
        if facts.action_polarity in {"read", "evaluate"} and not facts.financial_execution_intent:
            if multi_bot := _multi_bot_decision_partial(
                    question, completed, requested_bot_ids, user_time_zone):
                return multi_bot
    if len(assets) < 2 and len(pairs) < 2 and not score_pair_correction and not factual_pairs:
        return None
    if factual_pairs:
        pairs = factual_pairs
        assets = {pair.split("/", 1)[0] for pair in pairs}
    if not completed:
        if require_facts:
            return None
        if len(pairs) > 1 and len(requested_bot_ids) == 1:
            return f"Welk van de genoemde handelsparen hoort bij bot #{next(iter(requested_bot_ids))}?"
        return "Welk asset of welke bron wil je als eerste laten controleren?"

    lines: list[str] = []
    source_fact_count = 0
    named_bot_assets = {match.group(1).upper() for match in re.finditer(
        r"\b([A-Z]{2,10})[-\s]+bot\s*#?\s*\d+\b", question, re.I,
    )}
    asks_report = bool(re.search(r"\brapport\w*\b|\bdagrapport\b", question, re.I))
    asks_scores = bool(re.search(r"\b(?:score\w*|benchmark\w*)\b", question, re.I))
    asks_bot = bool(re.search(r"\bbot\b|\bbot\s*#?\s*\d+\b|\bbotplan\b", question, re.I))
    asks_position = bool(re.search(r"\bpositie\w*\b|\bportefeuille\b", question, re.I))
    named_position_assets = {
        match.group(1).upper() for match in re.finditer(
            r"\b([A-Z]{2,10})[-\s]+(?:Paper[-\s]+)?(?:positie|position)\b", question, re.I,
        ) if match.group(1).upper() in assets
    }
    asks_preview = bool(re.search(r"\bpreview\b", question, re.I))
    bot_asset = next(iter(named_bot_assets)) if len(named_bot_assets) == 1 else None
    paper_requested = bool(re.search(r"\bPaper\b", question, re.I))
    linked = [item["data"] for item in completed if item.get("scope") == "read_linked_bot"
              and item["data"].get("bot_id") in requested_bot_ids
              and item["data"].get("is_live") is False
              and str(item["data"].get("symbol") or "").upper() == bot_asset]
    selected_bot = _single(linked)
    bot_pair = str((selected_bot or {}).get("trading_pair") or (selected_bot or {}).get("pair") or "").upper()
    pair_bound = not pairs or bot_pair in pairs
    portfolio_reads = [item for item in completed if item.get("scope") == "read_portfolio"]
    portfolio_bot_refs = [
        bot for item in portfolio_reads for bot in item["data"].get("bots") or []
        if isinstance(bot, dict) and bot.get("bot_id") in requested_bot_ids
        and str(bot.get("symbol") or "").upper() == bot_asset
        and bot.get("is_live") is False
    ]
    portfolio_parent_consistent = all(
        (bot.get("setup_id") is None or bot.get("setup_id") == selected_bot.get("setup_id"))
        and (bot.get("strategy_id") is None
             or bot.get("strategy_id") == selected_bot.get("strategy_id"))
        for bot in portfolio_bot_refs
    ) if selected_bot is not None else False
    setups = [item["data"] for item in completed if item.get("scope") == "read_active_setup"
              and str(item["data"].get("symbol") or "").upper() == bot_asset]
    matched_setups = [row for row in setups if selected_bot is not None
                      and row.get("setup_id") == selected_bot.get("setup_id")
                      and row.get("setup_id") is not None]
    setup = _single(matched_setups)
    setup_pair = str((setup or {}).get("pair") or "").upper()
    if not setup_pair and setup is not None and setup.get("quote_currency"):
        setup_pair = f'{bot_asset}/{str(setup["quote_currency"]).upper()}'
    bot_market_id = (selected_bot or {}).get("market_id")
    setup_market_id = (setup or {}).get("market_id")
    same_market = (type(bot_market_id) is int and bot_market_id > 0
                   and bot_market_id == setup_market_id)
    market_id_conflict = (type(bot_market_id) is int and bot_market_id > 0
                          and type(setup_market_id) is int and setup_market_id > 0
                          and bot_market_id != setup_market_id)
    parent_linked = bool(selected_bot is not None and setup is not None
                         and portfolio_parent_consistent
                         and not market_id_conflict
                         and (not bot_pair or not setup_pair or bot_pair == setup_pair))
    verified_bot_plan = bool(selected_bot is not None and setup is not None
                             and portfolio_parent_consistent
                             and bot_pair and setup_pair == bot_pair and same_market)
    unbound_parent_plan = bool(parent_linked and not verified_bot_plan
                               and not bot_pair and not setup_pair
                               and bot_market_id is None and setup_market_id is None)
    linked_pairs = {
        str(row.get("trading_pair") or row.get("pair") or "").upper()
        for row in linked
        if row.get("trading_pair") or row.get("pair")
    }
    portfolio_status_pair_safe = not linked_pairs or (
        len(linked_pairs) == 1 and (pair_bound or verified_bot_plan)
    )
    if len(requested_bot_ids) == 1:
        bot_id = next(iter(requested_bot_ids))
        status_rows = [item["data"] for item in completed
                       if item.get("scope") == "read_bot_status"
                       and item["data"].get("bot_id") == bot_id
                       and str(item.get("asset") or "").upper() == bot_asset
                       and (pair_bound or verified_bot_plan)
                       and (not paper_requested or item["data"].get("is_live") is False)]
        statuses = {str(row.get("operational_status") or "").lower() for row in status_rows}
        if len(statuses) == 1:
            status = next(iter(statuses))
            if status in {"active", "paused"}:
                translated = "actief" if status == "active" else "gepauzeerd"
                lines.append(f"Bot #{bot_id} heeft volgens de gelezen botstatus de status {translated}.")
                source_fact_count += 1
        elif not status_rows and portfolio_status_pair_safe:
            portfolio_bot_rows = [bot for item in portfolio_reads
                                  for bot in item["data"].get("bots") or []
                                  if isinstance(bot, dict) and bot.get("bot_id") == bot_id
                                  and bot.get("is_live") is False
                                  and str(bot.get("symbol") or "").upper().split("/", 1)[0] == bot_asset]
            portfolio_bot = _single(portfolio_bot_rows)
            if portfolio_bot is not None and all(any(
                isinstance(bot, dict) and bot.get("bot_id") == bot_id
                and bot.get("is_live") is False
                for bot in item["data"].get("bots") or []
            ) for item in portfolio_reads):
                status = str(portfolio_bot.get("operational_status") or "").lower()
                if status in {"active", "paused"}:
                    translated = "actief" if status == "active" else "gepauzeerd"
                    lines.append(f"In de gelezen Paper-portefeuille staat bot #{bot_id} op {translated}.")
                    source_fact_count += 1
        decisions = [row for item in completed if item.get("scope") == "read_review_history"
                     for row in item["data"].get("latest_bot_decisions") or []
                     if isinstance(row, dict) and row.get("bot_id") == bot_id
                     and str(row.get("symbol") or "").upper() == bot_asset
                     and (pair_bound or verified_bot_plan)
                     and (not bot_pair or str(row.get("pair") or "").upper() == bot_pair)
                     and (not paper_requested or row.get("is_live") is False)]
        actions = {str(row.get("action") or "").lower() for row in decisions}
        if len(actions) == 1:
            action = next(iter(actions))
            if action in {"hold", "wait", "blocked"}:
                lines.append(f"De laatst gelezen beslissing voor bot #{bot_id} is wachten; dat is geen uitgevoerde koop.")
                source_fact_count += 1

        reasons = [_safe_reason(row.get("safety_reason"))
                   for row in decisions]
        reason = _single(reasons)
        if reason:
            lines.append(f"De opgeslagen botreden is dat {reason}.")
            source_fact_count += 1
        elif actions == {"hold"}:
            lines.append("De concrete reden voor dit wachtbesluit kan ik uit de gecontroleerde velden hier niet bevestigen.")

    reports = [item["data"] for item in completed if item.get("scope") == "read_latest_report"
               and item["data"].get("report_type") == "daily_reports"]
    if asks_report and _single(reports) is not None:
        lines.append("Het gelezen dagrapport is een opgeslagen momentopname. De scores daarin zijn geen actuele botbeslissing.")
        source_fact_count += 1
        report = reports[0]
        snapshot = report.get("score_source_snapshot") or {}
        assets_in_report = snapshot.get("assets") if isinstance(snapshot, dict) else None
        if isinstance(assets_in_report, list):
            for pair in sorted(pairs):
                rows = [row for row in assets_in_report if isinstance(row, dict)
                        and str(row.get("pair") or "").upper() == pair]
                values = [(_score(row.get("benchmark_score")) if row.get("score_status") == "available" else None)
                          for row in rows]
                value = _single(values)
                if value is not None:
                    lines.append(f"In die rapportmomentopname staat voor {pair} benchmarkscore {value}/100.")
                    source_fact_count += 1
    if (asks_report or asks_scores) and len(pairs) > 1 and (
        reports or any(item.get("scope") == "read_asset_scores" for item in completed)
    ):
        lines.append(f"{' en '.join(sorted(pairs))} zijn afzonderlijke handelsparen; hun scores en bronmomenten kunnen verschillen.")
    pair_score_rows: dict[str, set[tuple[int, str] | None]] = {}
    for item in completed:
        if item.get("scope") != "read_asset_scores":
            continue
        data = item["data"]
        pair = str(data.get("pair") or "").upper()
        score = _score(data.get("benchmark_score"))
        market_id = data.get("market_id")
        if pair in pairs:
            valid = (data.get("source_status") == "available" and score is not None
                     and ((type(market_id) is int and market_id > 0)
                          or (factual_pairs and pair in factual_pairs and market_id is None)))
            pair_score_rows.setdefault(pair, set()).add((market_id, score) if valid else None)
    for pair, values in (sorted(pair_score_rows.items()) if asks_report or asks_scores else ()):
        if len(values) == 1 and None not in values:
            _, score = next(iter(values))
            source_rows = [item["data"] for item in completed
                           if item.get("scope") == "read_asset_scores"
                           and str(item["data"].get("pair") or "").upper() == pair]
            moments = {str(row.get("oldest_indicator_source_observed_at") or "") for row in source_rows}
            from backend.services.finn_v2_coach_source_fallback import _source_moment
            moment = (_source_moment(next(iter(moments)), "Europe/Amsterdam")
                      if len(moments) == 1 and next(iter(moments)) else None)
            boundary = f"oudste indicatorbron {moment}" if moment else "oudste indicatorbron onbekend; dit bewijst geen actuele meting"
            lines.append(f"De gelezen paaranalyse voor {pair} heeft benchmarkscore {score}/100; "
                         f"laatst beschikbare momentopname, {boundary}.")
            source_fact_count += 1
    unavailable_pairs = []
    for pair in sorted(pairs) if factual_pairs else ():
        source_rows = [item["data"] for item in completed if item.get("scope") == "read_asset_scores"
                       and item["data"].get("pair") == pair]
        data = _single(source_rows)
        if data is None or not _coherent_unavailable_score(data):
            continue
        statuses = data.get("component_source_status") or {}
        if not isinstance(statuses, dict):
            continue
        labels = {"market_score": "markt", "macro_score": "macro", "technical_score": "technisch"}
        known = {"score_rebuild_pending": "score moet worden bijgewerkt", "stale_source": "bron te oud",
                 "missing_score": "score ontbreekt", "unknown": "bronstatus onbekend", "unverified": "niet geverifieerd"}
        details = [f"{label}: {known.get(statuses.get(key), 'niet geverifieerd in deze uitlezing')}"
                   for key, label in labels.items() if statuses.get(key) != "fresh"]
        line = f"Voor {pair} kan ik de volledige benchmark in deze uitlezing niet verifiëren."
        if details:
            line += " " + "; ".join(details) + "."
        if data.get("source_status") == "invalid_weights":
            line += " De benchmarkwegingen zijn in deze uitlezing niet geverifieerd."
        reported = data.get("reported_scores") or {}
        for key, label in labels.items():
            value = _score(reported.get(key)) if isinstance(reported, dict) and statuses.get(key) == "fresh" else None
            if value is not None:
                line += f" De geverifieerde {label}-score in deze uitlezing is {value}/100."
                component = key.removesuffix("_score")
                clocks = (data.get("component_source_observed_at") or {}).get(component) or {}
                from backend.services.finn_v2_coach_source_fallback import _source_moment
                from backend.services.finn_v2_source_moment_claims import _score_instant
                instants = [_score_instant(moment) for moment in clocks.values()] if isinstance(clocks, dict) else []
                oldest = (_source_moment(min(instants), "Europe/Amsterdam")
                          if instants and all(moment is not None for moment in instants) else None)
                if oldest:
                    line += f" De oudste geverifieerde {label}-bron is {oldest}."
                else:
                    line += f" Het bronmoment van de {label}-score is in deze uitlezing niet geverifieerd."
        lines.append(line)
        source_fact_count += 1
        unavailable_pairs.append(pair)
    if unavailable_pairs:
        lines.append("Wil je dat ik de indicatorbronnen voor " + " en ".join(unavailable_pairs) + " gericht opnieuw controleer?")

    if verified_bot_plan or unbound_parent_plan:
        low = _score(setup.get("min_benchmark_score"))
        high = _score(setup.get("max_benchmark_score"))
        if low is not None and high is not None:
            if verified_bot_plan:
                lines.append(
                    f"Bot #{selected_bot['bot_id']} hoort bij {bot_pair}; de gekoppelde setup "
                    f"vereist voor dat handelspaar een benchmarkscore tussen {low} en {high}."
                )
            else:
                timeframe = str(setup.get("timeframe") or "").strip()
                period = f" op {timeframe}" if timeframe else ""
                lines.append(
                    f"Bot #{selected_bot['bot_id']} is via zijn opgeslagen strategie gekoppeld "
                    f"aan een {bot_asset}-setup{period}. In die setup staat een benchmarkscore "
                    f"tussen {low} en {high}. Het exacte handelspaar of markt-ID van deze "
                    "botconfiguratie is niet bevestigd; ik kan niet bevestigen dat de bot "
                    "deze grens voor een specifiek handelspaar toepast."
                )
            source_fact_count += 1
            if verified_bot_plan:
                lines.append("Die grens hoort bij dit botplan. Een handmatige preview kan een andere setup en dus andere voorwaarden gebruiken.")
    if verified_bot_plan:
        lines.append("Een botplan beoordeelt daarnaast zijn eigen instapvoorwaarden; een rapportscore is geen koopopdracht.")

    positions: dict[tuple[int, str], set[str]] = {}
    known_position_bots: set[tuple[int, str]] = set()
    for item in portfolio_reads:
        for bot in item["data"].get("bots") or []:
            if not isinstance(bot, dict) or bot.get("is_live") is not False:
                continue
            symbol = str(bot.get("symbol") or "").upper().split("/", 1)[0]
            if symbol not in (named_position_assets or assets) or (
                item.get("asset") and str(item["asset"]).upper() != symbol
            ):
                continue
            quantity = _quantity(bot.get("position_qty"))
            if type(bot.get("bot_id")) is not int:
                continue
            positions.setdefault((bot["bot_id"], symbol), set()).add(quantity or "unknown")
    for (bot_id, symbol), quantities in (sorted(positions.items()) if asks_position else ()):
        eligible_reads = [item for item in portfolio_reads
                          if not item.get("asset") or str(item["asset"]).upper() == symbol]
        present_in_all = all(any(
            isinstance(bot, dict) and bot.get("bot_id") == bot_id
            and str(bot.get("symbol") or "").upper().split("/", 1)[0] == symbol
            and bot.get("is_live") is False
            for bot in item["data"].get("bots") or []
        ) for item in eligible_reads)
        if present_in_all and quantities == {"0"} and asks_position:
            lines.append(f"In de gelezen Paper-portefeuille heeft bot #{bot_id} geen open {symbol}-positie (0 {symbol}).")
            source_fact_count += 1
            known_position_bots.add((bot_id, symbol))
        elif present_in_all and len(quantities) == 1 and "unknown" not in quantities and "0" not in quantities:
            quantity = next(iter(quantities))
            lines.append(f"In de gelezen Paper-portefeuille staat bij bot #{bot_id} een open positie van {quantity} {symbol}.")
            source_fact_count += 1
            known_position_bots.add((bot_id, symbol))

    confirmed_position_assets = {
        symbol for symbol in named_position_assets
        if any(key[1] == symbol for key in positions)
        and all(key in known_position_bots for key in positions if key[1] == symbol)
    }

    if lines and len(pairs) == 1 and asks_bot and asks_position and not (asks_report or asks_scores):
        pair = next(iter(pairs))
        if unbound_parent_plan:
            lines.append(f"{pair} is het genoemde analysepaar; voor deze bot is geen eigen handelspaar geverifieerd.")
        else:
            lines.append(f"{pair} is het genoemde analysepaar; de botvoorwaarden horen bij het eigen botpaar.")

    if require_facts and source_fact_count == 0:
        return None
    if not lines:
        requested = []
        if asks_bot:
            requested.append("de bot en zijn plan")
        if re.search(r"\bscore\w*\b", question, re.I):
            requested.append("de scores")
        if asks_position:
            requested.append("de Paper-positie")
        subject = ", ".join(requested) if requested else "de genoemde bronnen"
        if asks_bot and asks_position and len(requested_bot_ids) == 1:
            bot_id = next(iter(requested_bot_ids))
            return (f"Ik kan {subject} hier niet eenduidig teruglezen. "
                    f"Wil je dat ik bot #{bot_id} en de Paper-portefeuille opnieuw controleer?")
        return f"Ik kan {subject} hier niet eenduidig teruglezen. Welk handelspaar wil je eerst laten controleren?"
    if re.search(r"\b(?:kopen|koop|buy|handelen|vervolgstap|wat\s+nu)\b", question, re.I):
        lines.append("Ik kan hiermee geen nieuwe koop onderbouwen. Controleer eerst de actuele score en de voorwaarden van het botplan voor het juiste handelspaar.")
    missing = []
    if asks_report and not reports:
        missing.append("het dagrapport")
    if asks_bot and not (verified_bot_plan or unbound_parent_plan):
        missing.append("de koppeling tussen bot en plan")
    elif asks_bot and unbound_parent_plan:
        missing.append("de exacte uitvoeringsmarkt van de bot")
    for symbol in sorted(named_position_assets - confirmed_position_assets):
        missing.append(f"de {symbol}-positie")
    if missing:
        lines.append("Ik kon " + ", ".join(missing) + " niet eenduidig bevestigen uit de gelezen gegevens.")
        if asks_bot and unbound_parent_plan:
            lines.append("Controleer het handelspaar in de botconfiguratie voordat je deze voor uitvoering gebruikt.")
        elif asks_bot and not pair_bound and requested_bot_ids:
            bot_id = next(iter(requested_bot_ids))
            if bot_pair and len(pairs) == 1:
                lines.append(f"Bot #{bot_id} is gelezen voor {bot_pair}; wil je de voorwaarden voor dat handelspaar apart laten controleren?")
            else:
                lines.append(f"Wil je dat ik de koppeling en het eigen handelspaar van bot #{bot_id} opnieuw controleer?")
        else:
            lines.append("Welk van deze ontbrekende onderdelen wil je eerst laten controleren?")
    elif asks_preview:
        lines.append("Wil je dat ik de handmatige preview en de bijbehorende setup apart controleer?")
    if factual_pairs and "availability" in (requested_fields or ()):
        lines.append("Dit zijn de laatst beschikbare momentopnamen met hun oorspronkelijke bronmomenten. "
                     "Een nieuwe uitlezing of rapportdatum bewijst geen nieuwe actuele indicatormetingen.")
    return "\n\n".join(lines)
