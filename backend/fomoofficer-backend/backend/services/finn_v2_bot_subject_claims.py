"""Keep a correction about a named bot attached to its owner-read bot row."""

from __future__ import annotations

import re
from typing import Any

from backend.services.asset_catalog_service import mentioned_catalog_symbols


_BOT_ID = re.compile(r"\bbot\s*#?\s*(\d+)\b", re.I)
_EXCLUDED_BOT = re.compile(
    r"\b(?:laat|negeer|exclude|ignore|zonder)\b[^.!?\n]{0,80}"
    r"\bbot\s*#?\s*(\d+)\b[^.!?\n]{0,40}"
    r"\b(?:buiten\s+beschouwing|weg|eruit|out|niet\s+meenemen)\b"
    r"|\b(?:niet|not|ohne)\s+(?:(?:de|het|mijn|jouw|die|deze|the|my)\s+)?"
    r"bot\s*#?\s*(\d+)\b"
    r"|\bbot\s*#?\s*(\d+)\b[^.!?\n]{0,25}\b(?:buiten\s+beschouwing|uitsluiten|exclude)\b",
    re.I,
)
_CORRECTION = re.compile(
    r"\b(?:corrigeer|correct(?:ie|ion)?|klopt\s+niet|onjuist|fout|verkeerd|"
    r"wrong|incorrect|mistake|korrigier\w*|falsch)\b",
    re.I,
)


def positive_bot_ids(message: str) -> set[int]:
    """Explicit bot IDs in the user's request, excluding direct exclusions."""
    excluded = {int(group) for match in _EXCLUDED_BOT.finditer(message)
                for group in match.groups() if group is not None}
    return {int(match.group(1)) for match in _BOT_ID.finditer(message)} - excluded


def factual_named_latest_bot_decision(message: str) -> bool:
    """Complete read-only factual request for one explicitly identified bot."""
    return factual_named_latest_bot_fields(message) == frozenset({"decision"})


def factual_two_bot_latest_decisions(message: str) -> bool:
    """Consume the whole bounded two-actor decision question before partial readback."""
    if len(positive_bot_ids(message)) != 2:
        return False
    pair = r"[A-Z][A-Z0-9]*/(?:EUR|USD|USDT)"
    return re.fullmatch(
        rf"\s*vergelijk\s+bot\s*#?\s*\d+\s+met\s+"
        rf"(?:mijn\s+(?:{pair}[-\s]+)?bot|bot)\s*#?\s*\d+"
        rf"(?:\s+voor\s+{pair}(?:\s+en\s+{pair})?)?\s*:\s*"
        rf"wat\s+(?:betekent|was)\s+hun\s+laatste\s+besluit"
        rf"(?:\s+voor\s+mijn\s+plan)?\s*\?\s*(?:lees\s+alleen\s*\.)?\s*",
        message, re.I,
    ) is not None


def factual_named_latest_bot_fields(message: str) -> frozenset[str]:
    """Fields in a fully consumed, single-bot factual latest-decision request."""
    action_context = re.fullmatch(
        r"\s*ik\s+wil\s+niet\s+kopen\s+met\s+bot\s*#?\s*(\d+)\.\s*"
        r"wat\s+was\s+zijn\s+laatste\s+besluit\s*\?\s*"
        r"(?:lees\s+alleen\s*\.)?\s*", message, re.I)
    if action_context and positive_bot_ids(message) == {int(action_context.group(1))}:
        return frozenset({"decision"})
    match = re.fullmatch(
        r"\s*wat\s+was\s+het\s+laatste\s+besluit\s+van\s+bot\s*#?\s*\d+"
        r"(?:\s*,\s*(?:niet|not|ohne)\s+bot\s*#?\s*\d+)?"
        r"(?:\s+en\s+hoeveel\s+(cash|kas)\s+heb\s+ik)?"
        r"\s*\?\s*(?:lees\s+alleen\s*\.)?\s*", message, re.I)
    if not match:
        return frozenset()
    return frozenset({"decision", "cash"}) if match.group(1) else frozenset({"decision"})


def focused_bot_id(message: str, previous_response: dict[str, Any] | None = None) -> int | None:
    excluded = {int(group) for match in _EXCLUDED_BOT.finditer(message)
                for group in match.groups() if group is not None}
    ids = {int(match.group(1)) for match in _BOT_ID.finditer(message)} - excluded
    if len(ids) == 1:
        return next(iter(ids))
    if ids or not _CORRECTION.search(message):
        return None
    previous = previous_response or {}
    if previous.get("terminal_status") != "completed":
        return None
    prior_ids = {int(match.group(1)) for match in _BOT_ID.finditer(
        str(previous.get("user_message") or "")
    )}
    return next(iter(prior_ids)) if len(prior_ids) == 1 else None


def bot_subject_supported(
    answer: str, evidence: tuple[dict[str, Any], ...], *, bot_id: int | None,
) -> bool:
    if bot_id is None:
        return True
    rows = [row for item in evidence if item.get("scope") == "read_review_history"
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)
            for row in item["data"].get("latest_bot_decisions") or [] if isinstance(row, dict)]
    if not rows:
        return True  # Other answer verifiers handle missing read evidence.
    selected = [row for row in rows if row.get("bot_id") == bot_id]
    if len(selected) != 1:
        return False
    excluded = {int(group) for match in _EXCLUDED_BOT.finditer(answer)
                for group in match.groups() if group is not None}
    other_ids = {int(match.group(1)) for match in _BOT_ID.finditer(answer)} - excluded - {bot_id}
    if other_ids:
        return False
    symbol = str(selected[0].get("symbol") or "").upper().split("/", 1)[0]
    target_named = bool(re.search(rf"\bbot\s*#?\s*{bot_id}\b", answer, re.I)) or bool(
        symbol and re.search(
            rf"\b{re.escape(symbol)}\b[^.!?\n]{{0,32}}\bbot\b|"
            rf"\bbot\b[^.!?\n]{{0,32}}\b{re.escape(symbol)}\b",
            answer, re.I,
        )
    )
    if not target_named:
        return False
    return target_named


def bot_status_read_subject_supported(
    answer: str, evidence: tuple[dict[str, Any], ...], *, question: str,
) -> bool:
    """A claimed current status read must belong to the named bot and asset."""
    if not (re.search(r"\bbotstatus\b", question, re.I)
            and re.search(r"\bbotstatus\b[^.!?\n]{0,100}\b(?:gelezen|uitgelezen|opgehaald|read)\b", answer, re.I)):
        return True
    rows = [item for item in evidence if item.get("scope") == "read_bot_status"
            and item.get("status") == "completed" and isinstance(item.get("data"), dict)]
    named_ids = {int(match.group(1)) for value in (question, answer)
                 for match in _BOT_ID.finditer(value)}
    named_assets = mentioned_catalog_symbols(f"{question}\n{answer}")
    if not named_ids and not named_assets:
        return True
    if len(named_ids) > 1 or len(named_assets) > 1:
        return False
    return any(
        (not named_ids or row["data"].get("bot_id") in named_ids)
        and (not named_assets or str(row.get("asset") or "").upper() in named_assets)
        for row in rows
    )
