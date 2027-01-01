"""Bounded, opt-in measurement contract for an owner's test conversation.

This module intentionally has no product routing or model dependencies.
"""

from __future__ import annotations

import base64
import hashlib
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
    workspace_setup: tuple[int, str] | None = None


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
    return value if len(value) == 32 and any(value) else None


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


# Fixed measurement audience. Neither a request parameter, a mail domain, nor
# knowledge of this digest is an authorization capability. Deployment resolves
# the unique verified row once, then every access must match both bindings.
OWNER_EMAIL_SHA256 = "31df0e546ca9099f51b26597f07c22477b5b84958c8e3bc1a6cc145c423ed9fc"
QA_RECIPIENT_SHA256 = "5b811eed24cac3340cc209a2e845208c837678617df03ae63633c7bb880dbdf0"


def bound_owner_id() -> int | None:
    raw = os.getenv("FINN_LIVE_DIAGNOSTIC_BOUND_OWNER_ID", "")
    if not re.fullmatch(r"[1-9][0-9]{0,9}", raw) or int(raw) > 2147483647:
        return None
    return int(raw)


def matches_target(owner_id: int, email: str) -> bool:
    return (type(owner_id) is int and owner_id == bound_owner_id()
            and is_diagnostic_test_email(email) and email.isascii()
            and hashlib.sha256(email.encode("ascii")).hexdigest() == OWNER_EMAIL_SHA256)


def eligible_owner(*, owner_id: int, role: str, active: bool, verified: bool, email: str) -> bool:
    excluded = excluded_owner_ids()
    key = recipient_public_key()
    return (bound_owner_id() is not None and enabled() and key is not None and source_sha() is not None
            and hashlib.sha256(key).hexdigest() == QA_RECIPIENT_SHA256
            and excluded is not None
            and type(owner_id) is int and owner_id > 0 and owner_id not in excluded
            and role == "user" and active is True and verified is True
            and matches_target(owner_id, email))


# An observation-only consent manifest, never read by routing or coaching.
# Each tuple is one fresh chat. No address or transcript enters the grant.
CONSENT_SERIES = (
    (
        "4262cf5aa75c0a4064fd979fb32a8d17443a25d98f070c4deea8b17428a45573",
        "9e0a630321b24da0f3c859c382656541f13822554b454656f2966c7b82b3229c",
    ),
    (
        "a7b9c267dff08450e7fd2cc501557063bd251c811f305e658b8f307a13859e43",
        "1ca2edc8214e272a5cc75a8f9c670d8b3a4432af4e1f98205feed1b138122bbf",
        "3b44c52c0ad568b0057947ab5803484b732a95a7e0553ad16274fb628b20b350",
    ),
    (
        "7cdc425cfde772dd43cdeb720cff517197bc5c88ec8cdc1cbaf26fcd057f9abe",
        "bede7415cd55cfa896dceeb23846459f69980aaf70e9925279abde33fedb0aa1",
    ),
    (
        "33f138c69f02ae5c5333f05503275046c9bc345f1c7e86f9ff37931ff8198b34",
        "86e40bf2229484beb67448271f8ce00e5fb8717f2c0bbaa14d11fa4c0292d37c",
    ),
)


def allows_diagnostic_context(context: Any, timeframe: str | None) -> bool:
    """Reject explicit side inputs, independently of the visible assistant state."""
    if timeframe is not None:
        return False
    if context is None:
        return True
    try:
        values = context.model_dump(mode="json", exclude_none=True)
    except Exception:
        return False
    # Do not gate on an empty assistant state: the stock web client spreads
    # visible V2 fields on follow-ups. No transcript or other surface may enter.
    for name, value in values.items():
        if name == "surface":
            if value != "assistant":
                return False
        elif name in {"setup_id", "strategy_id", "bot_id"}:
            if type(value) is not int or value < 1:
                return False
        elif name == "setup_name":
            if (type(values.get("setup_id")) is not int or type(value) is not str
                    or len(value) > 160 or not value.isprintable()):
                return False
        elif name in {"page", "page_type", "locale", "time_zone", "symbol", "quote_currency",
                      "asset_resolution_status", "timeframe", "setup_type", "setup_symbol",
                      "setup_timeframe", "finn_subject_type", "reflection_week",
                      "run_id", "run_status", "current_flow"}:
            if (type(value) is not str or len(value) > 96 or not value.isprintable()
                    or not re.fullmatch(r"[\w /.:+()&_-]*", value)):
                return False
        elif name == "clarification":
            if type(value) is not dict or values.get("surface") != "assistant":
                return False
        elif name == "setup_options":
            if value != []:
                return False
        else:
            return False
    return True


def authorized_step(*, series_index: int, run_ids: list, previous_run: str | None,
                    submitted: dict, message: str, fresh: bool) -> bool:
    """Only these opted-in turns. Reject a gap, client history or old chat."""
    if (type(series_index) is not int or not 0 <= series_index < len(CONSENT_SERIES)
            or not isinstance(submitted, dict) or type(message) is not str
            or set(submitted) - {"query", "session_id", "feed_item_id"}
            or submitted.get("query") != message or submitted.get("feed_item_id") is not None
            or type(run_ids) is not list):
        return False
    series = CONSENT_SERIES[series_index]
    step = len(run_ids)
    if step >= len(series) or hashlib.sha256(message.encode("utf-8")).hexdigest() != series[step]:
        return False
    if step == 0:
        if fresh is not True or previous_run is not None or submitted.get("session_id") != "new":
            return False
    elif (fresh is not False or not previous_run or run_ids[-1] != previous_run
          or not submitted.get("session_id") or submitted["session_id"] == "new"):
        return False
    # The current turn and the server-owned chain are authoritative.
    # No browser-supplied transcript contributes to the observation.
    return True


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
