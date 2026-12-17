"""Minimize only structured tool evidence sent to the model, not stored user data."""
from __future__ import annotations

import re
from typing import Any

_PROFILE_TEXT_KEYS = {"trader_context", "portfolio_goal"}
_SECRET_KEYS = {"email", "first_name", "last_name", "password", "password_hash",
                "api_key", "api_secret", "access_token", "refresh_token"}
_EMAIL = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)
_LINK = re.compile(r"https?://\S+", re.I)


def minimize_provider_tool_payload(value: Any) -> Any:
    """Keep typed trading facts; cap optional profile prose and omit contact/secrets.

    This is a projection for selected tool output. It does not rewrite user chat,
    saved profile preferences, audit evidence, or local confirmed action records.
    """
    if isinstance(value, dict):
        projected = {}
        for key, item in value.items():
            if isinstance(key, str) and key.lower() in _SECRET_KEYS:
                continue
            if key in _PROFILE_TEXT_KEYS and isinstance(item, str):
                item = _LINK.sub("[link omitted]", _EMAIL.sub("[email omitted]", item))[:500]
            projected[key] = minimize_provider_tool_payload(item)
        return projected
    if isinstance(value, (list, tuple)):
        return [minimize_provider_tool_payload(item) for item in value]
    return value
