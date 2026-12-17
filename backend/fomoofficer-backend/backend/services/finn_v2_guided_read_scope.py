"""Server-owned labels and safe follow-up questions for a narrowed coach read."""

from __future__ import annotations

import re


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
