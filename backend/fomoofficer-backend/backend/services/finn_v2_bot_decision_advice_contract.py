"""Read-only evidence contract for coaching about an owner's bot decision.

This selects a decision question, not an asset or an executable operation.
The catalog resolver and owner-scoped tools still establish the actual bot,
pair, plan and account state before an answer can be rendered.
"""

from __future__ import annotations

import re


BOT_DECISION_ADVICE_READS = (
    "read_review_history",
    "read_saved_setup_inventory",
    "read_profile",
)

BOT_DECISION_PERSONAL_READS = ("read_profile",)

_BOT = re.compile(r"\b(?:weekbot|bots?|bot\s*#?\s*\d+|bot(?:voorstel|besluit|beslissing))\b", re.I)
_DECISION = re.compile(
    r"\b(?:koop\w*|bijkopen|wacht\w*|voorstel\w*|besluit\w*|besliss\w*|"
    r"bot(?:voorstel|besluit|beslissing)\w*|"
    r"geblokkeerd|blokkade\w*|uitgevoerd|gevuld|aankoop|gekocht|"
    r"buy|wait|proposal|decision|blocked|filled)\b", re.I,
)
_PERSONAL = re.compile(r"\b(?:mijn|ik|me|my|mein\w*|ons|onze)\b", re.I)
_ADVICE = re.compile(
    r"\b(?:wat\s+(?:doe|moet|kan|zou)\s+ik|wat\s+is\s+(?:mijn|de)\s+volgende\s+stap|"
    r"welke\s+(?:volgende\s+)?stap|"
    r"hoe\s+keur\s+ik|hoe\s+verder|hoe\s+kijk\s+je|wat\s+(?:vind|denk|raad)\s+je|"
    r"wat\s+raad\s+je\s+(?:me|mij)\s+aan|wat\s+betekent|"
    r"(?:zal|zou)\s+ik|ik\s+twijfel|kopen\s+of\s+wachten|"
    r"(?:kan|mag|moet|zou)\s+ik|verstandig|advies|advis\w*|"
    r"should\s+i|what\s+should\s+i|next\s+step)\b", re.I,
)
_CAPABILITY = re.compile(
    r"\b(?:automatisch|automated?|uitvoeren|execut\w*|activeer\w*|"
    r"plaats\w*|order\s+plaatsen|configureer\w*|instellen)\b", re.I,
)
_NEGATED_ACTION = re.compile(
    r"\b(?:plaats\s+geen\s+(?:(?:paper|live)[-\s]?)?orders?|"
    r"geen\s+(?:(?:paper|live)[-\s]?)?orders?\s+plaatsen|"
    r"activeer\s+geen\s+bot|voer\s+niets\s+uit|niet\s+automatisch\s+uitvoeren|"
    r"do\s+not\s+place\s+an?\s+order|don't\s+place\s+an?\s+order)\b",
    re.I,
)
_OTHER_SOURCE_DOMAINS = re.compile(
    r"\b(?:benchmark\w*|score\w*|koers\w*)\b", re.I,
)
_SAVED_BOT_DATA_GAP = re.compile(
    r"\b(?:benchmark\w*|gegevens|data)\s+(?:(?:zijn|is)\s+)?(?:onvoldoende|ontbrekend\w*|ontbreken|ontbreekt|niet\s+compleet)\b"
    r"|\b(?:onvoldoende|ontbrekend\w*|geen)\s+(?:actuele\s+)?"
    r"(?:benchmark\w*|gegevens|data)\b", re.I,
)
_SCORE_MISSING = re.compile(
    r"\bscore\w*\s+(?:zijn\s+)?(?:ontbreekt|ontbreken|ontbrekend\w*)\b"
    r"|\b(?:geen|ontbrekende\w*)\s+(?:actuele\s+)?score\w*\b", re.I,
)
_REPORT_COMPARISON = re.compile(r"\b(?:vergelijk\w*|verschil\w*|tegenover|versus)\b", re.I)
_REPORT = re.compile(r"\b(?:dagrapport|ochtendrapport|rapport|report)\b", re.I)
_REPORT_PRIMARY = re.compile(
    r"\bwat\s+betekent\b[^.!?\n]{0,100}\b(?:voor|in)\s+(?:mijn|het|de)\s+"
    r"(?:dagrapport|ochtendrapport|rapport|report)\b", re.I,
)


def _bot_score_gap_clause(text: str) -> bool:
    """The missing score must concern the bot in the same user sentence."""
    return any(
        _BOT.search(clause) and re.search(r"\b(?:\w*score\w*|benchmark\w*)\b", clause, re.I)
        and (_SAVED_BOT_DATA_GAP.search(clause)
             or _SCORE_MISSING.search(clause)
             or re.search(r"\b(?:blokkade\w*|geblokkeerd)\b", clause, re.I))
        for sentence in re.split(r"[.!?;\n]+", text)
        if (clause := re.split(r"\b(?:als|if|wenn)\b", sentence, maxsplit=1, flags=re.I)[0])
    )


def asks_bot_decision_advice(message: str, *, allow_other_domains: bool = False) -> bool:
    """Recognize a personal decision review across assets and natural phrasings.

    The decision and advice cues are independent of any asset or exact bot
    name. Pure historical readback stays on the narrower source route.
    Explicit automation or order-capability requests remain on their action
    contracts and cannot be answered by this read-only coach route.
    """
    text = str(message or "")
    return bool(_PERSONAL.search(text) and _BOT.search(text)
                and _DECISION.search(text) and _ADVICE.search(text)
                and not _CAPABILITY.search(_NEGATED_ACTION.sub("", text))
                and (allow_other_domains or (
                    (not _OTHER_SOURCE_DOMAINS.search(text)
                     or _bot_score_gap_clause(text))
                    and not (_REPORT.search(text)
                             and (_REPORT_COMPARISON.search(text)
                                  or _REPORT_PRIMARY.search(text))))))


def asks_explicit_bot_score_gap(message: str) -> bool:
    """Keep a general missing-source instruction out of the bot-score route."""
    text = str(message or "")
    return bool(re.search(r"\bbot\s*#?\s*\d+\b", text, re.I)
                and _bot_score_gap_clause(text))


def asks_bot_execution_readback(message: str, *, allow_other_domains: bool = False,
                                include_inflected_past: bool = False) -> bool:
    """A factual question about whether a named saved bot proposal filled."""
    text = str(message or "")
    return bool(_BOT.search(text) and _DECISION.search(text)
                and re.search(
                    r"\b(?:uitgevoer\w*|gevuld\w*|aangekocht|gekocht|trade)\b"
                    if include_inflected_past else
                    r"\b(?:uitgevoerd|gevuld|aangekocht|gekocht|trade)\b",
                    text, re.I,
                )
                and re.search(r"\b(?:voorstel|besluit|beslissing|koopvoorstel)\w*\b", text, re.I)
                and not _CAPABILITY.search(_NEGATED_ACTION.sub("", text))
                and (allow_other_domains or not _OTHER_SOURCE_DOMAINS.search(text)))


def pair_identifies_bot(message: str, pair: str | None) -> bool:
    if not pair:
        return False
    return bool(
        re.search(rf"\b{re.escape(pair)}[-\s]+bot(?:\b|voorstel\b|besluit\b|beslissing\b)", message, re.I)
        or re.search(rf"\bbot\b[^.!?]{{0,35}}\b(?:voor|op)\s+{re.escape(pair)}\b", message, re.I)
        or re.search(rf"\bbot\s*#?\s*\d*\s+{re.escape(pair)}\b", message, re.I)
    )


def requested_bot_environment(message: str) -> str | None:
    """Resolve an explicit environment restriction; ambiguity fails closed."""
    text = str(message or "")
    exclusion = re.compile(
        r"\b(?:geen|zonder|niet\s+(?:in|op)?|no|without)\s+(?:mijn\s+)?"
        r"(paper|live)(?:[-\s]?bot)?\b(?![-\s]?order)"
        r"|\b(paper|live)[-\s]?bot\b[^.!?;]{0,40}\b"
        r"(?:niet\s+meenemen|buiten\s+beschouwing|uitsluiten|negeren)\b",
        re.I,
    )
    excluded = {(match.group(1) or match.group(2)).lower()
                for match in exclusion.finditer(text)}
    selectable = exclusion.sub("", text)
    selected = {
        (match.group(1) or match.group(2)).lower()
        for match in re.finditer(
            r"\b(?:alleen|uitsluitend|in|op)\s+(?:mijn\s+)?(paper|live)\b"
            r"|\b(paper|live)[-\s]?bot\b",
            selectable, re.I,
        )
        if (match.group(1) or match.group(2))
    }
    allowed = selected - excluded if selected else {"paper", "live"} - excluded
    if len(selected) > 1 or len(allowed) != 1 or selected & excluded:
        return "ambiguous" if selected or excluded else None
    return next(iter(allowed))


def decision_environment(message: str, results: list[dict], asset: str) -> str | None:
    """Resolve one owner's bot before choosing a Paper/Live portfolio read."""
    from backend.services.asset_catalog_service import requested_catalog_trading_pair

    rows = [row for item in results if item.get("scope") == "read_review_history"
            and item.get("status") == "completed"
            for row in ((item.get("data") or {}).get("referenced_bot_decisions")
                        or (item.get("data") or {}).get("latest_bot_decisions") or [])
            if isinstance(row, dict) and str(row.get("symbol") or "").upper().split("/", 1)[0] == asset]
    match = re.search(r"\bbot\s*#?\s*(\d+)\b", message, re.I)
    if match:
        rows = [row for row in rows if row.get("bot_id") == int(match.group(1))]
    requested = requested_catalog_trading_pair(message)
    pair = f"{requested[0]}/{requested[1]}" if requested and requested[0] == asset else None
    if pair and pair_identifies_bot(message, pair):
        rows = [row for row in rows if row.get("bot_pair_bound") is True
                and str(row.get("pair") or "").upper() == pair]
    if re.search(r"\bweekbot\b", message, re.I) and not match:
        weekly_ids = {bot.get("bot_id") for item in results
                      if item.get("scope") == "read_saved_setup_inventory" and item.get("status") == "completed"
                      for setup in (item.get("data") or {}).get("setups") or []
                      if isinstance(setup, dict) and str(setup.get("symbol") or "").upper() == asset
                      and setup.get("setup_type") == "dca" and setup.get("dca_frequency") == "weekly"
                      for bot in setup.get("linked_bots") or [] if isinstance(bot, dict)}
        rows = [row for row in rows if row.get("bot_id") in weekly_ids]
    requested_environment = requested_bot_environment(message)
    if requested_environment == "ambiguous":
        return None
    # This generic bot-decision route can read Paper cash/position. Live account
    # state belongs to the dedicated portfolio read contract; free-text intent
    # cannot authorize a Live account lookup here.
    if requested_environment:
        rows = [row for row in rows if ("live" if row.get("is_live") is True else
                                   "paper" if row.get("is_live") is False else None)
                == requested_environment]
    if len(rows) != 1 or type(rows[0].get("is_live")) is not bool:
        return None
    if rows[0]["is_live"] is True:
        return None
    return "paper"


def asks_bot_score_gap(message: str) -> bool:
    """The owner contrasts a bot's missing data with a visible market score."""
    return _bot_score_gap_clause(str(message or ""))
