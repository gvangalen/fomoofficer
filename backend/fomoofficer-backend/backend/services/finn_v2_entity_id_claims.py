"""Pure typed ID claims from a current user message, never an action selector."""

from __future__ import annotations

import re


_LABEL = re.compile(
    r"\b(?P<kind>setup|strategie|strategy|bot)(?:"
    r"_id\b\s*[:=]?"
    r"|\b(?:[\s-]+(?:met|with|mit))?[\s-]*"
    r"(?:\b(?:id|nummer|number|nr)(?=\b|[0-9])\.?|#)\s*[:=#]?"
    r")",
    re.IGNORECASE,
)
_TOKEN = re.compile(r"[^\s,;!?]+")
_SECOND_VALUE = re.compile(
    r"^\s*(?:(?:[,/&]|\b(?:en|and|und|of|or|oder)\b)\s*)*"
    r"(?:(?:id|nummer|number|nr)(?=\b|[0-9])\.?\s*[:=#]?\s*|#\s*)?"
    r"[+-]?[0-9]+\b",
    re.IGNORECASE,
)
_MAX_ID = 2**63 - 1


def explicit_entity_id_claims(message: str) -> dict[str, frozenset[int]] | None:
    """Return all labeled setup/strategy/bot IDs; None means malformed.

    This only vetoes an incompatible server reference selected elsewhere. It
    never selects an entity or decides whether the message requests an action.
    """
    found: dict[str, set[int]] = {}
    for label in _LABEL.finditer(str(message or "")):
        kind = "strategy" if label.group("kind").casefold() in {"strategie", "strategy"} else label.group("kind").casefold()
        tail = str(message)[label.end():].lstrip(" \t\r\n:#=")
        match = _TOKEN.match(tail)
        token = match.group(0).rstrip(".") if match else ""
        if not re.fullmatch(r"[1-9][0-9]{0,18}", token):
            return None
        remainder = tail[match.end():] if match else ""
        if _SECOND_VALUE.match(remainder):
            return None
        value = int(token)
        if value > _MAX_ID:
            return None
        found.setdefault(kind, set()).add(value)
        if len(found[kind]) > 1:
            return None
    return {kind: frozenset(values) for kind, values in found.items()}
