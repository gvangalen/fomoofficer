"""Bounded, opt-in measurement contract for an owner's test conversation.

This module intentionally has no product routing or model dependencies.
"""

from __future__ import annotations

import base64
import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterator


MAX_RUNS = 3  # Fixed per-lease and export cap, never the owner-window budget.

def owner_window_max_runs() -> int | None:
    raw = os.getenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS", "3")
    return int(raw) if raw in {"3", "12"} else None

LEASE_SECONDS = 20 * 60
MAX_ACTIVATION_WINDOW_SECONDS = 2 * 60 * 60
_LOCAL_PART = re.compile(r"[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*\Z")
_DNS_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\Z")
_RESERVED_TEST_TLDS = frozenset({"example", "invalid", "test"})
_RESERVED_EXAMPLE_DOMAINS = frozenset({"com", "net", "org"})
_CURRENT: ContextVar["DiagnosticBinding | None"] = ContextVar("finn_live_diagnostic", default=None)


@dataclass(frozen=True)
class DiagnosticBinding:
    owner_id: int
    session_id: str
    conversation_id: str | None = None
    run_id: str | None = None
    lease_id: str | None = None
    client_request: dict[str, Any] | None = None
    server_selection: dict[str, Any] | None = None


def enabled() -> bool:
    return (os.getenv("FINN_LIVE_DIAGNOSTIC_ENABLED") == "1"
            and owner_window_max_runs() is not None and activation_seconds() > 0)


def activation_seconds() -> int:
    """An abandoned Ops enablement expires even when no lease was created."""
    raw = os.getenv("FINN_LIVE_DIAGNOSTIC_UNTIL_UTC", "")
    try:
        until = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return 0
    if until.tzinfo is None or until.utcoffset() is None:
        return 0
    remaining = (until.astimezone(timezone.utc) - datetime.now(timezone.utc)).total_seconds()
    if remaining <= 1 or remaining > MAX_ACTIVATION_WINDOW_SECONDS:
        return 0
    return int(remaining)


def lease_seconds() -> int:
    return min(LEASE_SECONDS, activation_seconds())


def recipient_public_key() -> bytes | None:
    """Ops pins a 32-byte X25519 public key; the browser cannot choose one."""
    raw = os.getenv("FINN_LIVE_DIAGNOSTIC_QA_PUBLIC_KEY", "")
    try:
        value = base64.b64decode(raw, validate=True)
    except (ValueError, TypeError):
        return None
    return value if len(value) == 32 else None


def source_sha() -> str | None:
    value = os.getenv("TRADAMIND_BUILD_COMMIT_SHA", "")
    return value if re.fullmatch(r"[0-9a-f]{40}", value) else None


def excluded_owner_ids() -> set[int] | None:
    """A missing or malformed protected-owner exclusion fails activation closed."""
    raw = os.getenv("FINN_LIVE_DIAGNOSTIC_EXCLUDED_OWNER_IDS", "")
    parts = raw.split(",")
    if not raw or any(not part.isdecimal() or part.startswith("0") for part in parts):
        return None
    values = {int(part) for part in parts}
    return values if len(values) == len(parts) and all(value > 0 for value in values) else None


def is_diagnostic_test_email(value: object) -> bool:
    """Recognize only well-formed ASCII addresses in reserved test namespaces.

    This is a diagnostic cohort check. Admin deletion/list policy has its own
    narrower rule and is deliberately unrelated to this function.
    """
    if not isinstance(value, str) or not value.isascii() or len(value) > 254:
        return False
    parts = value.split("@")
    if len(parts) != 2:
        return False
    local, domain = parts
    if not local or len(local) > 64 or _LOCAL_PART.fullmatch(local) is None:
        return False
    if not domain or len(domain) > 253:
        return False
    labels = domain.lower().split(".")
    if any(_DNS_LABEL.fullmatch(label) is None for label in labels):
        return False
    return (labels[-1] in _RESERVED_TEST_TLDS
            or (len(labels) >= 2 and labels[-2] == "example"
                and labels[-1] in _RESERVED_EXAMPLE_DOMAINS))


def eligible_owner(*, owner_id: int, role: str, active: bool, verified: bool, email: str) -> bool:
    excluded = excluded_owner_ids()
    return (enabled() and recipient_public_key() is not None and source_sha() is not None
            and excluded is not None
            and type(owner_id) is int and owner_id > 0 and owner_id not in excluded
            and role == "user" and active is True and verified is True
            and is_diagnostic_test_email(email))


def session_key(owner_id: int, session_id: str) -> str:
    if type(owner_id) is not int or owner_id <= 0 or not isinstance(session_id, str) or not session_id:
        raise ValueError("diagnostic_session_invalid")
    # One lease per owner, even if the owner signs in on multiple devices.
    # The SID itself is compared against the value by the atomic Redis scripts.
    return f"finn:live-diagnostic:v1:owner:{owner_id}"


@contextmanager
def diagnostic_context(binding: DiagnosticBinding) -> Iterator[None]:
    token = _CURRENT.set(binding)
    try:
        yield
    finally:
        _CURRENT.reset(token)


def current_binding() -> DiagnosticBinding | None:
    return _CURRENT.get()
