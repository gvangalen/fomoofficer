"""Server-owned labels and safe follow-up questions for a narrowed coach read."""

from __future__ import annotations

import re
import math
from collections.abc import Mapping
from typing import Any

from backend.services.finn_v2_coach_source_fallback import _number, _source_moment


SCOPE_LABELS = {
    "nl": {
        "read_profile": "je profiel", "read_active_setup": "je opgeslagen setup",
        "read_linked_strategy": "je strategie", "read_linked_bot": "je botplan",
        "read_review_history": "het botbesluit", "read_bot_status": "de botstatus",
        "read_portfolio": "je portefeuille", "read_asset_scores": "de score",
        "read_market_snapshot": "de koers", "read_latest_report": "het rapport",
    },
    "en": {
        "read_profile": "your profile", "read_active_setup": "your saved setup",
        "read_linked_strategy": "your strategy", "read_linked_bot": "your bot plan",
        "read_review_history": "the bot decision", "read_bot_status": "the bot status",
        "read_portfolio": "your portfolio", "read_asset_scores": "the score",
        "read_market_snapshot": "the quote", "read_latest_report": "the report",
    },
    "de": {
        "read_profile": "dein Profil", "read_active_setup": "dein gespeichertes Setup",
        "read_linked_strategy": "deine Strategie", "read_linked_bot": "dein Bot-Plan",
        "read_review_history": "die Bot-Entscheidung", "read_bot_status": "der Bot-Status",
        "read_portfolio": "dein Portfolio", "read_asset_scores": "der Score",
        "read_market_snapshot": "der Kurs", "read_latest_report": "der Bericht",
    },
}


def verified_paper_asset_positions(bots: list[Any]) -> list[dict[str, Any]]:
    """Aggregate only complete, owner-read Paper bot valuations by base asset."""
    assets: dict[str, dict[str, Any]] = {}
    incomplete: set[str] = set()
    seen: set[tuple[str, int]] = set()
    for row in bots:
        if not isinstance(row, Mapping) or row.get("is_live") is not False:
            continue
        symbol = str(row.get("symbol") or "").upper().split("/", 1)[0]
        if not re.fullmatch(r"[A-Z][A-Z0-9]{0,14}", symbol):
            continue
        qty, value = row.get("position_qty"), row.get("position_value_eur")
        if (row.get("valuation_status") == "unfunded"
                and qty in (None, 0, 0.0) and value in (None, 0, 0.0)):
            continue
        bot_id = row.get("bot_id")
        key = (symbol, bot_id)
        if (type(bot_id) is not int or bot_id <= 0 or key in seen
                or row.get("valuation_status") != "available"
                or type(qty) not in {int, float} or type(value) not in {int, float}
                or not math.isfinite(qty) or not math.isfinite(value)
                or qty < 0 or value < 0):
            incomplete.add(symbol)
            continue
        seen.add(key)
        asset = assets.setdefault(symbol, {"asset": symbol, "position_qty": 0.0,
                                           "position_value_eur": 0.0, "bot_count": 0})
        asset["position_qty"] += qty
        asset["position_value_eur"] += value
        asset["bot_count"] += 1
    return [value for symbol, value in sorted(assets.items()) if symbol not in incomplete]


def known_read_facts(
    message: str, evidence: tuple[dict[str, Any], ...], locale: str,
    user_time_zone: str | None = None,
) -> list[str]:
    """State only small, unambiguous facts from this turn's completed owner reads."""
    language = str(locale or "nl").split("-", 1)[0].lower()
    if language != "nl":
        return []
    pairs = {pair.upper() for pair in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", message, re.I,
    )}
    if len(pairs) > 1:
        return []
    pair = next(iter(pairs)) if pairs else None
    bots = set(re.findall(r"\bbot\s*#?\s*(\d+)\b", message, re.I))
    bot_id = int(next(iter(bots))) if len(bots) == 1 else None
    rows = [item for item in evidence if item.get("status") == "completed"
            and isinstance(item.get("data"), Mapping)]
    facts: list[str] = []
    if pair:
        setups = {str(data.get("name") or "").strip() for item in rows
                  if item.get("scope") == "read_active_setup"
                  for data in [item["data"]]
                  if str(data.get("pair") or "").upper() == pair
                  and isinstance(data.get("name"), str)
                  and 0 < len(data["name"].strip()) <= 100
                  and not re.search(r"[\x00-\x1f\x7f]", data["name"])}
        if len(setups) == 1:
            facts.append(f"Opgeslagen {pair}-setup: ‘{next(iter(setups))}’.")
        elif len(setups) > 1:
            facts.append(f"Voor {pair} zijn {len(setups)} verschillende opgeslagen setups gelezen; ik kies er niet één zonder koppeling.")
        scores = {(float(data["benchmark_score"]), str(
            data.get("oldest_indicator_source_observed_at") or ""
        )) for item in rows if item.get("scope") == "read_asset_scores"
                  for data in [item["data"]]
                  if str(data.get("pair") or "").upper() == pair
                  and data.get("source_status") == "available"
                  and type(data.get("benchmark_score")) in {int, float}
                  and 0 <= data["benchmark_score"] <= 100}
        if len(scores) == 1:
            score, raw_moment = next(iter(scores))
            moment = _source_moment(raw_moment, user_time_zone)
            facts.append(f"Laatst gelezen score voor {pair}: {score:g}/100"
                         + (f"; oudste indicatorbron {moment}." if moment else "; bronmoment onbekend."))
        elif len(scores) > 1:
            facts.append(f"De gelezen scores voor {pair} spreken elkaar tegen; ik kies geen score zonder nieuwe controle.")
        elif re.search(r"\b(?:score\w*|benchmark\w*)\b", message, re.I):
            facts.append(f"Een geverifieerde score voor {pair} ontbreekt in deze lezing.")
    if bot_id is not None:
        decisions = {(
            str(decision.get("action") or "").lower(),
            str(decision.get("decision_at") or ""),
            str(decision.get("pair") or "").upper() if decision.get("bot_pair_bound") is True else "",
            decision.get("is_live"),
        ) for item in rows if item.get("scope") == "read_review_history"
             for decision in item["data"].get("latest_bot_decisions") or []
             if isinstance(decision, Mapping) and decision.get("bot_id") == bot_id
             and isinstance(decision.get("action"), str)}
        if len(decisions) == 1:
            action, raw_moment, decision_pair, is_live = next(iter(decisions))
            moment = _source_moment(raw_moment, user_time_zone)
            environment = "Live" if is_live is True else "Paper" if is_live is False else ""
            relation = (f"voor {decision_pair}" if decision_pair
                        else "zonder bevestigd handelspaar")
            facts.append(f"{environment + ' ' if environment else ''}bot {bot_id}: "
                         f"laatste opgeslagen besluit ‘{action}’ {relation}"
                         + (f" van {moment}." if moment else "; beslismoment onbekend."))
        asset = pair.split("/", 1)[0] if pair else None
        positions = [bot for item in rows if item.get("scope") == "read_portfolio"
                     for bot in item["data"].get("bots") or []
                     if isinstance(bot, Mapping) and bot.get("bot_id") == bot_id
                     and bot.get("is_live") is False
                     and (asset is None or str(bot.get("symbol") or "").upper().split("/", 1)[0] == asset)]
        if len(positions) == 1:
            quantity = _number(positions[0].get("position_qty"))
            symbol = str(positions[0].get("symbol") or "").upper().split("/", 1)[0]
            if quantity is not None and re.fullmatch(r"[A-Z][A-Z0-9]{0,14}", symbol):
                facts.append(f"Paper-positie van bot {bot_id}: {quantity} {symbol}; "
                             "deze positielezing bewijst geen handelspaar voor het botbesluit.")
    if pair and re.search(r"\b(?:positie\w*|portefeuille|portfolio)\b", message, re.I):
        asset = pair.split("/", 1)[0]
        asset_positions = []
        for item in rows:
            if item.get("scope") != "read_portfolio":
                continue
            data = item["data"]
            summaries = data.get("paper_asset_positions")
            if not isinstance(summaries, list):
                summaries = verified_paper_asset_positions(data.get("bots") or [])
            asset_positions.extend(position for position in summaries
                                   if isinstance(position, Mapping)
                                   and position.get("asset") == asset)
        distinct_positions = {(position.get("position_qty"),
                               position.get("position_value_eur"), position.get("bot_count"))
                              for position in asset_positions}
        if len(distinct_positions) == 1:
            quantity = _number(asset_positions[0].get("position_qty"))
            raw_value = asset_positions[0].get("position_value_eur")
            value = (f"{raw_value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                     if type(raw_value) in {int, float} and math.isfinite(raw_value) else None)
            if quantity is not None and value is not None:
                facts.append(f"Alle Paper-bots samen hebben {quantity} {asset} "
                             f"in positie, met een gelezen waarde van €{value}.")
        elif bot_id is not None and re.search(r"\bPaper\b", message, re.I):
            facts.append(f"De positie van bot {bot_id} zegt niet hoeveel {asset} "
                         "je in je totale Paper-botportefeuille hebt; die moet ik apart controleren.")
    return facts[:6]


def complete_score_source_moments(
    text: str, evidence: tuple[dict[str, Any], ...], user_time_zone: str | None = None,
    *, question: str | None = None,
) -> str:
    """Complete only source provenance already attested by this owner's read.

    This cannot turn an unavailable score into a current observation. The
    ordinary fact/claim verifier still checks the resulting answer and advice.
    """
    from backend.services.finn_v2_source_moment_claims import score_claim_contexts, score_positive_pair_mentions
    from backend.services.asset_catalog_service import mentioned_catalog_symbols
    positive_trading_pair_mentions = score_positive_pair_mentions
    if not re.search(r"\b(?:benchmark(?:score)?|score(?:meting|componenten|s)?)\b", text, re.I):
        return text
    # Never append a second clock to wash an existing (possibly wrong) claim.
    if re.search(r"\b(?:oudste\s+indicatorbron|oldest\s+(?:indicator\s+)?source)\b", text, re.I):
        return text
    from backend.services.finn_v2_source_moment_claims import _DATED_MOMENT
    for marker in re.finditer(r"\bbronmetingen\b", text, re.I):
        clause = re.split(r"(?<=[.!?])\s+|\n+|;", text[marker.start():], maxsplit=1)[0][:200]
        if _DATED_MOMENT.search(clause):
            return text
    requested_assets = mentioned_catalog_symbols(question or "")
    requested_pairs = positive_trading_pair_mentions(question or "")
    rows = {}
    for item in evidence:
        data = item.get("data") or {}
        context = item.get("score_temporality") or {}
        if (item.get("scope") not in {"read_asset_scores", "read_setup_market_matches"}
                or item.get("status") != "completed" or not isinstance(data, dict)
                or context.get("source_clock_valid") is not True
                or context.get("policy_status") != "available"):
            continue
        value = data.get("benchmark_score")
        if type(value) not in {int, float} or not math.isfinite(value):
            continue
        pair = str(data.get("pair") or "").upper()
        identity = tuple(pair.split("/"))
        if requested_assets and str(data.get("symbol") or "").upper() not in requested_assets:
            continue
        if requested_pairs and identity not in requested_pairs:
            continue
        if not re.fullmatch(r"[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)", pair):
            continue
        if not score_claim_contexts(text, value, tuple(pair.split("/")),
                                    ambiguous=len(positive_trading_pair_mentions(text)) > 1):
            continue
        rows.setdefault((pair, data.get("market_id")), []).append(item)
    # Map the parser's plain-text spans back to the original Markdown so a
    # source clock stays beside its own score clause, not another pair later.
    plain = text.replace("*", "").replace("`", "")
    offsets = [index for index, char in enumerate(text) if char not in "*`"]
    replacements = {}
    for (pair, _market), candidates in rows.items():
        sources = {(row["data"].get("benchmark_score"), row["score_temporality"].get(
            "oldest_indicator_source_observed_at")) for row in candidates}
        if len(sources) != 1:
            continue
        value, raw = next(iter(sources))
        moment = _source_moment(raw, user_time_zone)
        if not moment:
            continue
        contexts = score_claim_contexts(text, value, tuple(pair.split("/")),
                                        ambiguous=len(positive_trading_pair_mentions(text)) > 1)
        for context in contexts or []:
            start = plain.find(context)
            if start < 0 or not context:
                continue
            first, last = offsets[start], offsets[start + len(context)-1] + 1
            original = text[first:last]
            replacement, notes = replacements.get((first, last), (original, []))
            if len(positive_trading_pair_mentions(context)) <= 1:
                replacement = re.sub(r"\b(?:actuele|huidige|verse?)\s+((?:geverifieerde\s+)?"
                                     r"(?:benchmarkscore|scoremeting|scorecomponenten|score))\b",
                                     r"laatst beschikbare \1", replacement, flags=re.I)
            note = f" De oudste indicatorbron voor de laatst beschikbare {pair}-score is van {moment}."
            if moment not in context and note not in notes:
                notes.append(note)
            replacements[(first, last)] = replacement, notes
    revised = text
    for (first, last), (replacement, notes) in sorted(replacements.items(), reverse=True):
        revised = revised[:first] + replacement + "".join(notes) + revised[last:]
    return revised


def qualify_current_score_wording(
    text: str, evidence: tuple[dict[str, Any], ...],
    user_time_zone: str | None = None,
) -> str:
    """Keep a verified score from sounding newer than its oldest input."""
    text = complete_score_source_moments(text, evidence, user_time_zone)
    current = re.search(
        r"\b(?:actuele|huidige)\s+(?:geverifieerde\s+)?benchmarkscore\b",
        text, re.I,
    )
    if not current:
        return text
    score_rows = [item for item in evidence
                  if item.get("scope") == "read_asset_scores"
                  and item.get("status") == "completed"
                  and isinstance(item.get("data"), Mapping)
                  and item["data"].get("source_status") == "available"]
    if len(score_rows) != 1:
        return text
    score_data = score_rows[0]["data"]
    pair = str(score_data.get("pair") or "").upper()
    mentioned_pairs = {value.upper() for value in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", text, re.I,
    )}
    if not pair or mentioned_pairs != {pair}:
        return text
    score = score_data.get("benchmark_score")
    if type(score) not in {int, float} or not 0 <= score <= 100:
        return text
    score_repr = f"{score:g}"
    nearby = text[current.end():current.end() + 100]
    if not any(re.search(rf"(?<!\d){re.escape(value)}(?!\d)", nearby)
               for value in {score_repr, score_repr.replace(".", ",")}):
        return text
    source = score_rows[0]["data"].get("oldest_indicator_source_observed_at")
    moment = _source_moment(source, user_time_zone)
    revised = text[:current.start()] + "laatst beschikbare benchmarkscore" + text[current.end():]
    if moment and moment not in revised:
        revised += f" De oudste indicatorbron voor die score is van {moment}."
    return revised


def render_guided_score_read(
    message: str, tool_trace: tuple[dict[str, Any], ...], locale: str,
    user_time_zone: str | None = None,
) -> str | None:
    """Answer an exact selected score read from its verified source moment."""
    pairs = {pair.upper() for pair in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", message, re.I,
    )}
    if len(pairs) != 1:
        return None
    pair = next(iter(pairs))
    score_rows = [item for call in tool_trace
                  for item in (call.get("result") or {}).get("results") or []
                  if isinstance(item, Mapping)
                  and item.get("scope") == "read_asset_scores"
                  and item.get("status") == "completed"
                  and isinstance(item.get("data"), Mapping)
                  and item["data"].get("source_status") == "available"
                  and str(item["data"].get("pair") or "").upper() == pair]
    values = {(
        float(item["data"]["benchmark_score"]),
        str(item["data"].get("oldest_indicator_source_observed_at") or ""),
    ) for item in score_rows
        if type(item["data"].get("benchmark_score")) in {int, float}
        and math.isfinite(item["data"]["benchmark_score"])
        and 0 <= item["data"]["benchmark_score"] <= 100}
    language = str(locale or "nl").split("-", 1)[0].lower()
    if language not in SCOPE_LABELS:
        return None
    if len(values) != 1:
        if language == "nl":
            return (f"De scorelezingen voor {pair} spreken elkaar tegen. Wil je dat ik in plaats daarvan je plan controleer?"
                    if values else f"Ik heb nu geen verifieerbare score voor {pair}. Wil je dat ik in plaats daarvan je plan controleer?")
        if language == "de":
            return (f"Die gelesenen Scores für {pair} widersprechen sich. Soll ich stattdessen deinen Plan prüfen?"
                    if values else f"Für {pair} liegt gerade kein verifizierbarer Score vor. Soll ich stattdessen deinen Plan prüfen?")
        return (f"The score reads for {pair} conflict. Would you like me to check your plan instead?"
                if values else f"I do not have a verifiable score for {pair} right now. Would you like me to check your plan instead?")
    score, raw_moment = next(iter(values))
    score_text = f"{score:g}"
    if language in {"nl", "de"}:
        score_text = score_text.replace(".", ",")
    moment = _source_moment(raw_moment, user_time_zone)
    if language == "nl":
        return (f"Voor {pair} is de laatst beschikbare benchmarkscore {score_text}/100. "
                + (f"De oudste indicatorbron voor die score is van {moment}." if moment
                   else "Het bronmoment van de indicatoren is niet bekend."))
    if language == "de":
        return (f"Für {pair} beträgt der zuletzt verfügbare Benchmark-Score {score_text}/100. "
                + (f"Die älteste Indikatorquelle für diesen Score stammt vom {moment}." if moment
                   else "Der Zeitpunkt der Indikatorquellen ist nicht bekannt."))
    return (f"The latest available benchmark score for {pair} is {score_text}/100. "
            + (f"Its oldest indicator source is from {moment}." if moment
               else "The indicator source time is unknown."))


def selected_read_scope(
    original: str, reply: str, choices: list[str], locale: str,
) -> tuple[str, str] | None:
    """Resolve only an offered label or ordinal to its safe narrow question."""
    language = str(locale or "nl").split("-", 1)[0].lower()
    labels = SCOPE_LABELS.get(language, {})
    offered = [value for value in choices if isinstance(value, str) and value in labels.values()]
    selected = [scope for scope, label in labels.items()
                if label in offered and label.casefold() == reply.strip().casefold()]
    ordinal = reply.strip().casefold().rstrip(".!")
    if not selected and ordinal in {"eerste", "first", "erste", "1"} and offered:
        selected = [scope for scope, label in labels.items() if label == offered[0]]
    if not selected and ordinal in {"tweede", "second", "zweite", "2"} and len(offered) > 1:
        selected = [scope for scope, label in labels.items() if label == offered[1]]
    narrowed = (narrowed_read_question(original, selected[0], locale)
                if len(selected) == 1 and original else None)
    return (selected[0], narrowed) if narrowed is not None else None


def narrowed_read_question(original: str, scope: str, locale: str) -> str | None:
    """Use only validated pair/bot tokens, never user prose, as the new read request."""
    language = str(locale or "nl").split("-", 1)[0].lower()
    if language not in SCOPE_LABELS or scope not in SCOPE_LABELS[language]:
        return None
    # A timeless "latest" read must never replace a dated or historical
    # question. Those requests require their original time window.
    historical = re.search(
        r"\b(?:gisteren|eergisteren|vorige|afgelopen|eerder|historisch\w*|"
        r"yesterday|previous|last\s+(?:week|month|quarter|year)|historical\w*|"
        r"gestern|letzte\w*\s+(?:Woche|Monat|Quartal|Jahr)|"
        r"maandag|dinsdag|woensdag|donderdag|vrijdag|zaterdag|zondag|"
        r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|"
        r"montag|dienstag|mittwoch|donnerstag|freitag|samstag|sonntag)\b",
        original, re.I,
    )
    dated = re.search(
        r"\b(?:\d{1,2}[-/]\d{1,2}(?:[-/]20\d{2})?|"
        r"20\d{2}[-/]\d{1,2}[-/]\d{1,2}|"
        r"\d{1,2}\s+(?:januari|februari|maart|april|mei|juni|juli|augustus|"
        r"september|oktober|november|december|january|february|march|may|june|"
        r"july|august|october|januar|februar|märz)(?:\s+20\d{2})?)\b",
        original, re.I,
    )
    if historical or dated:
        return None
    pairs = {value.upper() for value in re.findall(
        r"\b[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)\b", original, re.I,
    )}
    bot_ids = set(re.findall(r"\bbot\s*#?\s*(\d+)\b", original, re.I))
    if len(pairs) > 1 or len(bot_ids) > 1:
        return None
    pair = next(iter(pairs)) if pairs else None
    if pair and (
        re.search(
            rf"\b(?:geen|niet|zonder|vermijd\w*|behalve|uitgezonderd|"
            rf"not|no|without|avoid\w*|except|exclude\w*|"
            rf"kein\w*|nicht|ohne|außer|ausser|vermeid\w*)\b"
            rf"[^.!?;\n]{{0,40}}\b{re.escape(pair)}\b",
            original, re.I,
        )
        or re.search(
            rf"\b{re.escape(pair)}\b\s+(?:(?:bedoel|wil)\s+ik\s+)?"
            rf"(?:niet|not|nicht)\b",
            original, re.I,
        )
    ):
        return None
    bot = next(iter(bot_ids)) if bot_ids else None
    paper = bool(re.search(r"\bPaper\b", original, re.I))
    live = bool(re.search(r"\bLive\b", original, re.I))
    if paper and live:
        return None
    environment = "Live" if live else "Paper" if paper else ""
    if scope == "read_profile":
        return {"nl": "Wat staat in mijn opgeslagen traderprofiel? Lees alleen.",
                "en": "What is in my saved trader profile? Read only.",
                "de": "Was steht in meinem gespeicherten Traderprofil? Nur lesen."}[language]
    if scope == "read_portfolio":
        mode = f"{environment}-" if environment else ""
        return {"nl": f"Wat staat in mijn {mode}portefeuille{f' voor {pair}' if pair else ''}? Lees alleen.",
                "en": f"What is in my {environment + ' ' if environment else ''}portfolio{f' for {pair}' if pair else ''}? Read only.",
                "de": f"Was steht in meinem {mode}Portfolio{f' für {pair}' if pair else ''}? Nur lesen."}[language]
    if scope in {"read_linked_bot", "read_bot_status"} and bot is None:
        return None
    if scope == "read_review_history" and bot is None and pair is None:
        return None
    if scope in {"read_active_setup", "read_linked_strategy", "read_asset_scores",
                 "read_market_snapshot", "read_latest_report"} and pair is None:
        return None
    subject = {
        "read_active_setup": {"nl": "mijn opgeslagen setup", "en": "my saved setup", "de": "mein gespeichertes Setup"},
        "read_linked_strategy": {"nl": "mijn gekoppelde strategie", "en": "my linked strategy", "de": "meine verknüpfte Strategie"},
        "read_linked_bot": {"nl": f"het plan van bot #{bot}", "en": f"the plan of bot #{bot}", "de": f"den Plan von Bot #{bot}"},
        "read_review_history": {"nl": f"het laatste besluit van bot #{bot}" if bot else "het laatste botbesluit",
                                "en": f"the latest decision of bot #{bot}" if bot else "the latest bot decision",
                                "de": f"die letzte Entscheidung von Bot #{bot}" if bot else "die letzte Bot-Entscheidung"},
        "read_bot_status": {"nl": f"de status van bot #{bot}", "en": f"the status of bot #{bot}",
                            "de": f"den Status von Bot #{bot}"},
        "read_asset_scores": {"nl": "de laatst beschikbare score", "en": "the latest available score",
                              "de": "den zuletzt verfügbaren Score"},
        "read_market_snapshot": {"nl": "de laatst beschikbare koers", "en": "the latest available quote",
                                 "de": "den zuletzt verfügbaren Kurs"},
        "read_latest_report": {"nl": "het laatste rapport", "en": "the latest report",
                               "de": "den letzten Bericht"},
    }[scope][language]
    if environment and scope in {"read_review_history", "read_bot_status", "read_linked_bot"}:
        subject = f"{environment} {subject}"
    suffix = f" voor {pair}" if pair else ""
    return {"nl": f"Wat zegt {subject}{suffix}? Lees alleen.",
            "en": f"What does {subject}{f' for {pair}' if pair else ''} say? Read only.",
            "de": f"Was sagt {subject}{f' für {pair}' if pair else ''}? Nur lesen."}[language]
