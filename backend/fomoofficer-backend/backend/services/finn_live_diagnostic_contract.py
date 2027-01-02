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


MAX_RUNS = 4  # Fixed per-lease and export cap, never the owner-window budget.


def owner_window_max_runs() -> int | None:
    raw = os.getenv("FINN_LIVE_DIAGNOSTIC_OWNER_WINDOW_MAX_RUNS", "3")
    return int(raw) if raw in {"3", "12", "40"} else None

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
QA_RECIPIENT_SHA256 = "1a3cac15fc56dc4b0a7b2d2b45aa758cb2ba2eff8b6163bbda05e09c6430a287"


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
# Independent QA commitments, in conversation and submission order.
CONSENT_SERIES = (
    (
        "cc82486a8e265b1abaadc2bd1e0174b62efc0289f2b31a5cfda9c939ff4cbe6a",
        "ff865c00e7116a219baeb2b0e7538889b3393aa93a10d59c2fdf55f4c5e77d28",
        "cf501633650b2ea9e57236e723d56045c4108f78565824d98569b48e66b210b2",
        "03700f79ed3af65c8476f247886ffd67a5cc9857bce1fa302ea8989c21627d6f",
    ),
    (
        "f90802949a78fe6868900bdb0a47e3464a5fe20912c35bfdfb84084517a7797a",
        "1bbfa65dd1d5e8792fc8d2236626701457b8102fe30c32c172bc867078e3ee4f",
        "3bf10d1f9ee458f33e7c3f8ff8cc4bddbd181dc232f6b476e01c9490e5682f1a",
        "40bf8a53c293a6c538469474406c91978f7ff5e1075ea341aa0167d7e19c63f2",
    ),
    (
        "6c77115f09a24960e5ab3bbf0a7b918822a70e147cbd1a413f0a21a8c7132063",
        "31120307440c9222b64a35552c546dba1680688a069e906aef6376e8b013673f",
        "df1a21e171d16042d2c7aea6cf3d7abae2e529df03d21c31b0fd073a462d89b4",
        "1320528d37b452d533513b34c115dd99e90e5acd88f20623f27d4014609366c8",
    ),
    (
        "67813ace2c3b7779d6dead2feb07c14623b390202d83d199bbf89edded5ffd2a",
        "cda7a335611d008bb0e2c159eaf10c4ad0620a7cfea9208778852d5a35e94eb8",
        "5d95150667add969a82635f484e6788f94d7d743057ad055ab4c850690443bb2",
        "15b29528c751740e298af3c3561aec7e423ba52f1c3fd12f382a9f162e073e3c",
    ),
    (
        "c39bfe89c47e9f578ff321404e07f1c9ffbc0cb884be15f9617686105b44ee7b",
        "35781d27f54b8ed0e6a06acd7bf58f94b42aa9fd5ac7f92acefe22c959fe4dc8",
        "a02d98c7c4234cf4aa994f23e33ce3d09a06e28943c954e1fa9e915ff708f98f",
        "663076b86ce6f3288497411989ca543f31ae03af0a7d8696dd389ae33bfd1389",
    ),
    (
        "2b931be00af7dbfaca86dafa2d90013fd0b8f0486c91cbea509ca8ead5247e91",
        "7d9eec98f1d4e7d06843e60281dad6c0d51bfb508f9bc0dd8f0af8f069c958ff",
        "a44c9d74bbe3c163d95f24d22423054e19a0286f6d6b12be6a56a13e95ba1083",
        "fe041d263ed21a1c842696df2f7a23bb923519a12248afc14eaa0fad57252c48",
    ),
    (
        "716e83077f543973cb143aa9c613f6d37ca974c4e1818203cd599315eab5a396",
        "6bb533352b964a7b4cd754bf71f33247e34076927ff08076eb1e77dd9c17dcf5",
        "8771069a98d0cba81781ebdd1080cc38504907e29ea56dc2b7eafda760abbdaf",
        "edf86173a6cf06670452a3201a54e77a5df14a53f76fb93348759c96c9731bf7",
    ),
    (
        "28a9aa2412331f4abf8a221c83588e4f848c3d3439344706bbec30b9fb3c2780",
        "5934d33c039ccc7c0e4c5173e1b469ae8bea0764d4b8349d76dc338ce6014252",
        "2403565aec5beefa01e2d604e45ea99bee55cc824fa096689cbbe9ebc9029dd2",
        "dd2a9bf854f100e2ace35a1550257b125b3575f7501b45fd54e4988aef3bf958",
    ),
    (
        "8791120c246bb8bf17dd6f2b157d18e4b838339dbb8cf9f0887e5c3cb6389e58",
        "da85fe90065d7b8edab1d8b23fcef51536546f5d545c8a284ae94f30b8f704e3",
        "bca03634a93ef2265bf5d4f3867c08e0cb2c9f6856bdaf5efe8e3715e92586cd",
        "bf8ec4483e05d99f87fe787938c5a58f8c1861e22bcabe3d5ba838466649f31d",
    ),
    (
        "096fdc9b62486f7271c561ea00e63a6e73513bf727bd66fdeb62039e833958d3",
        "e03817ed1cc584ba542dc0aa8176e1cba440220549067f06d435289598b46c83",
        "c26bf7469582f836e0f0b980426c560bd80d963180084048fe9d2c995cc89658",
        "31bb527deaa0382393441bd8ec3853f972b8fd5503b8da5e260563d314cdb261",
    ),
)


def series_limit(index: int) -> int:
    """The frozen consent is narrower than the operational storage ceiling."""
    if type(index) is not int or not 0 <= index < len(CONSENT_SERIES):
        return 0
    return min(MAX_RUNS, len(CONSENT_SERIES[index]))


def consent_slots(cap: int) -> int:
    """Never split a consent or reinterpret a smaller historical grant."""
    sizes = [len(group) for group in CONSENT_SERIES]
    if cap == 40:
        digests = [item for group in CONSENT_SERIES for item in group]
        if (sizes != [4] * 10 or len(set(digests)) != 40
                or any(not re.fullmatch(r"[a-f0-9]{64}", item) for item in digests)):
            return 0
        return 10
    if cap not in (3, 12) or any(not 1 <= size <= 3 for size in sizes):
        return 0
    return min(cap // 3, len(sizes))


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
    if (not series_limit(series_index)
            or not isinstance(submitted, dict) or type(message) is not str
            or set(submitted) - {"query", "session_id", "feed_item_id"}
            or submitted.get("query") != message or submitted.get("feed_item_id") is not None
            or type(run_ids) is not list):
        return False
    series = CONSENT_SERIES[series_index]
    step = len(run_ids)
    if step >= series_limit(series_index) or hashlib.sha256(message.encode("utf-8")).hexdigest() != series[step]:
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
