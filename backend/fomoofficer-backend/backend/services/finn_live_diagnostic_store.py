"""Ephemeral encrypted evidence for owner-consented FINN runs.

No plaintext model request, result, tool output or answer is stored here.
"""

from __future__ import annotations

import base64
import json
import os
import re
import secrets
from datetime import datetime, timezone
from functools import lru_cache
from hashlib import sha256
from typing import Any

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

from backend.services import finn_live_diagnostic_contract as contract
from backend.services.finn_live_diagnostic_contract import (
    authorized_step, bound_owner_id, activation_seconds, eligible_owner, enabled, lease_seconds, owner_window_max_runs, recipient_public_key,
    series_limit, session_key, source_sha,
)


MAX_EVENT_BYTES = 512 * 1024
MAX_EVENTS_PER_RUN = 96
MAX_RUN_BYTES = 2 * 1024 * 1024
MAX_LEASE_BYTES = 6 * 1024 * 1024
_START = """
local cap = tonumber(ARGV[3])
local max_leases = tonumber(ARGV[6])
local ttl = tonumber(ARGV[1])
local window_ttl = tonumber(ARGV[2])
if (cap ~= 3 and cap ~= 12 and cap ~= 40) or not max_leases
   or max_leases < 1 or max_leases % 1 ~= 0 or (cap == 40 and max_leases ~= 10)
   or (cap ~= 40 and max_leases > cap / 3)
   or not ttl or ttl < 1 or not window_ttl or window_ttl < ttl then return 0 end
local lease = cjson.decode(ARGV[4])
local index = cjson.decode(ARGV[5])
if lease.owner_window_max_runs ~= cap or lease.stopped ~= false
   or #lease.run_ids ~= 0 or lease.lease_id ~= index.lease_id
   or lease.owner_id ~= index.owner_id or lease.session_id ~= index.session_id
   or lease.source_sha ~= index.source_sha
   or lease.recipient_fingerprint ~= index.recipient_fingerprint then return 0 end
if redis.call('EXISTS', KEYS[2]) ~= 0 or redis.call('EXISTS', KEYS[4]) ~= 0 then return 0 end
local active = redis.call('GET', KEYS[1])
if active then
  local old = cjson.decode(active)
  if old.lease_id ~= ARGV[7] or active ~= redis.call('GET', KEYS[6])
     or (cap ~= 12 and cap ~= 40) or old.stopped ~= true or old.owner_window_max_runs ~= cap
     or old.owner_id ~= lease.owner_id or old.session_id ~= lease.session_id
     or old.source_sha ~= lease.source_sha
     or old.recipient_fingerprint ~= lease.recipient_fingerprint then return 0 end
end
local spent = redis.call('GET', KEYS[3])
local count = redis.call('GET', KEYS[5])
-- A full counter is not consent to continue. Only the same session's
-- still-verifiable stopped lease can authorize the next opt-in.
if (spent and not count) or (count and not spent) or (active and not count) then return 0 end
if spent then
  if not active then return 0 end
  local used = tonumber(spent)
  local leases = tonumber(count)
  if not used or tostring(used) ~= spent or used < 0 or used % 1 ~= 0 or used >= cap
     or not leases or tostring(leases) ~= count or leases < 1 or leases % 1 ~= 0 or leases >= max_leases then return 0 end
  -- Opting out early must never advance to another series.
  local prefix = cjson.decode(ARGV[8])
  if #prefix < max_leases then return 0 end
  local previous = cjson.decode(active)
  if previous.series_index ~= leases - 1 or used ~= prefix[leases + 1] then return 0 end
  if cap == 40 and (#previous.run_ids ~= 4 or used ~= leases * 4) then return 0 end
  local qttl = redis.call('TTL', KEYS[3])
  local cttl = redis.call('TTL', KEYS[5])
  if qttl < 1 or cttl < 1 then return 0 end
  ttl = math.min(ttl, qttl, cttl)
end
-- All input and existing-state checks precede writes: Lua errors do not roll back.
if not spent then
  redis.call('SET', KEYS[3], 0, 'EX', window_ttl)
  redis.call('SET', KEYS[5], 0, 'EX', window_ttl)
end
-- Preserve run_ids as [] on Redis versions whose cjson re-encodes [] as {}.
local ordinal = redis.call('INCR', KEYS[5]) - 1
local raw = string.sub(ARGV[4], 1, -2) .. ',"series_index":' .. tostring(ordinal) .. '}'
redis.call('SET', KEYS[1], raw, 'EX', ttl)
redis.call('SET', KEYS[2], ARGV[5], 'EX', ttl)
redis.call('SET', KEYS[4], raw, 'EX', ttl)
return 1
"""
_CLAIM = """
local cap = tonumber(ARGV[6])
if cap ~= 3 and cap ~= 12 and cap ~= 40 then return 0 end
local raw = redis.call('GET', KEYS[1])
local archived = redis.call('GET', KEYS[4])
if not raw or raw ~= archived then return 0 end
local lease = cjson.decode(raw)
if lease.stopped == true or lease.owner_window_max_runs ~= cap then return 0 end
-- Reject any concurrent claim, lease replacement or stop after scope check.
if raw ~= ARGV[7] then return 0 end
if lease.owner_id ~= tonumber(ARGV[1]) or lease.session_id ~= ARGV[2] then return 0 end
if lease.conversation_id ~= cjson.null and lease.conversation_id ~= ARGV[3] then return 0 end
for _, old in ipairs(lease.run_ids) do
  if old == ARGV[4] then
    local prior = redis.call('GET', KEYS[2])
    if not prior then return 0 end
    local row = cjson.decode(prior)
    if row.owner_id ~= lease.owner_id or row.session_id ~= lease.session_id
       or row.lease_id ~= lease.lease_id or row.run_id ~= ARGV[4]
       or row.conversation_id ~= ARGV[3] or row.source_sha ~= lease.source_sha
       or row.recipient_fingerprint ~= lease.recipient_fingerprint then return 0 end
    return 2
  end
end
local limit = tonumber(ARGV[5])
if not limit or limit < 1 or limit % 1 ~= 0 or (cap == 40 and limit ~= 4)
   or (cap ~= 40 and limit > 3) then return 0 end
if #lease.run_ids >= limit or redis.call('EXISTS', KEYS[2]) ~= 0 then return 0 end
local spent = redis.call('GET', KEYS[3])
if not spent or not tonumber(spent) or tostring(tonumber(spent)) ~= spent or tonumber(spent) < 0
   or tonumber(spent) % 1 ~= 0 or tonumber(spent) >= cap then return 0 end
local ttl = math.min(redis.call('TTL', KEYS[1]), redis.call('TTL', KEYS[4]), redis.call('TTL', KEYS[3]))
if ttl < 1 then return 0 end
if lease.conversation_id == cjson.null then lease.conversation_id = ARGV[3] end
table.insert(lease.run_ids, ARGV[4])
local encoded = cjson.encode(lease)
local run = cjson.encode({lease_id=lease.lease_id,owner_id=lease.owner_id,
  session_id=lease.session_id,conversation_id=lease.conversation_id,
  run_id=ARGV[4],recipient_fingerprint=lease.recipient_fingerprint,
  source_sha=lease.source_sha,byte_count=0})
redis.call('SET', KEYS[1], encoded, 'EX', ttl)
redis.call('SET', KEYS[4], encoded, 'EX', ttl)
redis.call('INCR', KEYS[3])
redis.call('SET', KEYS[2], run, 'EX', ttl)
return 1
"""
_STOP = """
local raw = redis.call('GET', KEYS[1])
local archived = redis.call('GET', KEYS[2])
if not raw or raw ~= archived then return 0 end
local lease = cjson.decode(raw)
if lease.owner_id ~= tonumber(ARGV[1]) or lease.session_id ~= ARGV[2] then return 0 end
local ttl = math.min(redis.call('TTL', KEYS[1]), redis.call('TTL', KEYS[2]))
if ttl < 1 then return 0 end
lease.stopped = true
local encoded = cjson.encode(lease)
redis.call('SET', KEYS[1], encoded, 'EX', ttl)
redis.call('SET', KEYS[2], encoded, 'EX', ttl)
return 1
"""
_APPEND = """
local cap = tonumber(ARGV[10])
local raw_spent = redis.call('GET', KEYS[5])
local spent = tonumber(raw_spent)
if (cap ~= 3 and cap ~= 12 and cap ~= 40) or not spent or tostring(spent) ~= raw_spent
   or spent < 0 or spent % 1 ~= 0 or spent > cap then return 0 end
local raw = redis.call('GET', KEYS[1])
local lease_raw = redis.call('GET', KEYS[3])
if not raw or not lease_raw or lease_raw ~= redis.call('GET', KEYS[4]) then return 0 end
local row = cjson.decode(raw)
local lease = cjson.decode(lease_raw)
if row.owner_id ~= tonumber(ARGV[1]) or row.conversation_id ~= ARGV[2]
   or row.run_id ~= ARGV[3] or row.lease_id ~= ARGV[4] then return 0 end
if lease.owner_window_max_runs ~= cap or lease.lease_id ~= row.lease_id
   or lease.owner_id ~= row.owner_id or lease.session_id ~= row.session_id
   or lease.conversation_id ~= row.conversation_id or lease.stopped == true
   or lease.source_sha ~= row.source_sha
   or lease.recipient_fingerprint ~= row.recipient_fingerprint then return 0 end
if redis.call('LLEN', KEYS[2]) >= tonumber(ARGV[5]) then return -1 end
if ARGV[9] == 'client_receipt' and (row.receipt_count or 0) >= 2 then return -1 end
local size = string.len(ARGV[6])
if (row.byte_count or 0) + size > tonumber(ARGV[7])
   or (lease.byte_count or 0) + size > tonumber(ARGV[8]) then return -1 end
local ttl = redis.call('TTL', KEYS[1])
local lease_ttl = math.min(redis.call('TTL', KEYS[3]), redis.call('TTL', KEYS[4]), redis.call('TTL', KEYS[5]))
if ttl < 1 or lease_ttl < 1 then return 0 end
ttl = math.min(ttl, lease_ttl)
row.byte_count = (row.byte_count or 0) + size
if ARGV[9] == 'client_receipt' then row.receipt_count = (row.receipt_count or 0) + 1 end
if ARGV[9] == 'api_entry' then row.api_entry_count = (row.api_entry_count or 0) + 1 end
if ARGV[9] == 'capture_summary' then row.summary_count = (row.summary_count or 0) + 1 end
lease.byte_count = (lease.byte_count or 0) + size
local encoded_run = cjson.encode(row)
local encoded_lease = cjson.encode(lease)
redis.call('RPUSH', KEYS[2], ARGV[6])
redis.call('EXPIRE', KEYS[2], ttl)
redis.call('SET', KEYS[1], encoded_run, 'EX', ttl)
redis.call('SET', KEYS[3], encoded_lease, 'EX', lease_ttl)
redis.call('SET', KEYS[4], encoded_lease, 'EX', lease_ttl)
return 1
"""
_FINALIZE = """
local cap = tonumber(ARGV[6])
local raw_spent = redis.call('GET', KEYS[4])
local spent = tonumber(raw_spent)
if (cap ~= 3 and cap ~= 12 and cap ~= 40) or not spent or tostring(spent) ~= raw_spent
   or spent < 0 or spent % 1 ~= 0 or spent > cap then return 0 end
local raw = redis.call('GET', KEYS[1])
local lease_raw = redis.call('GET', KEYS[2])
if not raw or not lease_raw or lease_raw ~= redis.call('GET', KEYS[3]) then return 0 end
local row = cjson.decode(raw)
local lease = cjson.decode(lease_raw)
if row.owner_id ~= tonumber(ARGV[1]) or row.conversation_id ~= ARGV[2]
   or row.run_id ~= ARGV[3] or row.lease_id ~= ARGV[4]
   or lease.lease_id ~= row.lease_id or lease.stopped == true
   or lease.owner_window_max_runs ~= cap or lease.owner_id ~= row.owner_id
   or lease.session_id ~= row.session_id or lease.conversation_id ~= row.conversation_id
   or lease.source_sha ~= row.source_sha or lease.recipient_fingerprint ~= row.recipient_fingerprint then return 0 end
local ttl = math.min(redis.call('TTL', KEYS[1]), redis.call('TTL', KEYS[2]), redis.call('TTL', KEYS[3]), redis.call('TTL', KEYS[4]))
if ttl < 1 then return 0 end
row.capture_status = ARGV[5]
local encoded_run = cjson.encode(row)
redis.call('SET', KEYS[1], encoded_run, 'EX', ttl)
return 1
"""


@lru_cache(maxsize=1)
def _redis():
    import redis.asyncio as redis
    url = os.getenv("REDIS_URL") or os.getenv("CELERY_BROKER_URL")
    if not url:
        raise RuntimeError("diagnostic_redis_unavailable")
    return redis.from_url(url, socket_connect_timeout=1, socket_timeout=1)


def _run_key(run_id: str) -> str:
    return f"finn:live-diagnostic:v1:run:{run_id}"


def _events_key(run_id: str) -> str:
    return f"finn:live-diagnostic:v1:events:{run_id}"


def _lease_state_key(lease_id: str) -> str:
    return f"finn:live-diagnostic:v1:lease-state:{lease_id}"


def _lease_quota_key(owner_id: int) -> str:
    return f"finn:live-diagnostic:v1:lease-quota:{owner_id}"


def _quota_key(owner_id: int) -> str:
    return f"finn:live-diagnostic:v1:quota:{owner_id}"


def _index_key(lease_ref: str) -> str:
    return f"finn:live-diagnostic:v1:index:{lease_ref}"


def recipient_fingerprint() -> str | None:
    key = recipient_public_key()
    return sha256(key).hexdigest() if key is not None else None


def encrypt_event(event: dict[str, Any], *, run_id: str,
                  lease_id: str, sequence: int,
                  forbidden_values: tuple[str, ...] = ()) -> str:
    from backend.services.finn_live_diagnostic_sdk import _safe_json
    event = _safe_json(event, forbidden_values=forbidden_values)
    plain = json.dumps(event, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")).encode("utf-8")
    if not plain or len(plain) > MAX_EVENT_BYTES:
        raise ValueError("diagnostic_event_over_budget")
    key_bytes = recipient_public_key()
    if key_bytes is None:
        raise ValueError("diagnostic_recipient_unavailable")
    ephemeral = X25519PrivateKey.generate()
    shared = ephemeral.exchange(X25519PublicKey.from_public_bytes(key_bytes))
    key = HKDF(algorithm=hashes.SHA256(), length=32, salt=None,
               info=b"finn-live-diagnostic-v1").derive(shared)
    nonce = secrets.token_bytes(12)
    fingerprint = sha256(key_bytes).hexdigest()
    aad = f"{run_id}:{lease_id}:{sequence}:{fingerprint}".encode("utf-8")
    cipher = AESGCM(key).encrypt(nonce, plain, aad)
    return json.dumps({
        "version": 1,
        "ephemeral_public_key": base64.b64encode(ephemeral.public_key().public_bytes(
            encoding=serialization.Encoding.Raw,
            format=serialization.PublicFormat.Raw,
        )).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
        "ciphertext": base64.b64encode(cipher).decode("ascii"),
        "recipient_fingerprint": fingerprint,
        "run_id": run_id,
        "lease_id": lease_id,
        "sequence": sequence,
    }, separators=(",", ":"))


async def start_lease(*, owner_id: int, session_id: str) -> str | None:
    if not enabled() or type(owner_id) is not int or owner_id != bound_owner_id():
        return None
    cap = owner_window_max_runs()
    fingerprint = recipient_fingerprint()
    ttl = lease_seconds()
    release = source_sha()
    if fingerprint is None or release is None or ttl < 1:
        return None
    lease_id = secrets.token_urlsafe(24)
    row = {"lease_id": lease_id, "owner_id": owner_id, "session_id": session_id,
           "conversation_id": None, "run_ids": [], "recipient_fingerprint": fingerprint,
           "source_sha": release, "stopped": False, "byte_count": 0,
           "owner_window_max_runs": cap}
    index = {"owner_id": owner_id, "session_id": session_id,
             "lease_id": lease_id, "source_sha": release,
             "recipient_fingerprint": fingerprint}
    previous_raw = await _redis().get(session_key(owner_id, session_id))
    previous_id = ""
    if previous_raw:
        previous = json.loads(previous_raw)
        previous_id = previous.get("lease_id")
        if (not isinstance(previous_id, str)
                or not re.fullmatch(r"[A-Za-z0-9_-]{32}", previous_id)):
            return None
    # Redis must atomically match the exact number of completed turns before
    # a new opt-in. The deployment ceiling cannot add a conversation or turn.
    grants = contract.consent_slots(cap)
    if not grants:
        return None
    prefix = [0]
    for ordinal in range(grants - 1):
        prefix.append(prefix[-1] + series_limit(ordinal))
    admitted = await _redis().eval(
        _START, 6, session_key(owner_id, session_id), _index_key(lease_id),
        _quota_key(owner_id), _lease_state_key(lease_id), _lease_quota_key(owner_id),
        _lease_state_key(previous_id or lease_id), ttl, activation_seconds(), cap,
        json.dumps(row, separators=(",", ":")),
        json.dumps(index, separators=(",", ":")), grants, previous_id, json.dumps(prefix),
    )
    if admitted:
        return lease_id
    existing = await lease_for_session(owner_id=owner_id, session_id=session_id)
    return existing["lease_id"] if existing is not None and not existing.get("stopped") else None


async def stop_lease(*, owner_id: int, session_id: str) -> bool:
    raw = await _redis().get(session_key(owner_id, session_id))
    if not raw:
        return False
    row = json.loads(raw)
    lease_id = row.get("lease_id")
    if (row.get("owner_id") != owner_id or row.get("session_id") != session_id
            or not isinstance(lease_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{32}", lease_id)):
        return False
    return bool(await _redis().eval(_STOP, 2, session_key(owner_id, session_id),
                                    _lease_state_key(lease_id), owner_id, session_id))


async def lease_for_session(*, owner_id: int, session_id: str) -> dict[str, Any] | None:
    if type(owner_id) is not int or owner_id != bound_owner_id():
        return None
    raw = await _redis().get(session_key(owner_id, session_id))
    if not raw:
        return None
    row = json.loads(raw)
    if (not enabled() or row.get("owner_window_max_runs") != owner_window_max_runs()
            or row.get("owner_id") != owner_id or row.get("session_id") != session_id
            or not isinstance(row.get("lease_id"), str)
            or not isinstance(row.get("run_ids"), list)
            or row.get("stopped") is True
            or row.get("source_sha") != source_sha()
            or row.get("recipient_fingerprint") != recipient_fingerprint()):
        return None
    archived = await _redis().get(_lease_state_key(row["lease_id"]))
    return row if archived == raw else None


async def _saved_setup_matches(owner: int, selected: tuple[int, str]) -> bool:
    """Compare the exact visible setup hint without reading any saved text."""
    from sqlalchemy import select
    from backend.infrastructure.database import async_session_factory
    from backend.infrastructure.models import Setup
    setup_id, label = selected
    async with async_session_factory() as session:
        found = await session.execute(select(Setup.id).where(
            Setup.user_id == owner, Setup.id == setup_id, Setup.name == label))
        return found.scalar_one_or_none() == setup_id


async def claim_run(*, owner_id: int, session_id: str,
                    conversation_id: str, run_id: str, previous_run: str | None = None,
                    workspace_setup: tuple[int, str] | None = None,
                    submitted: dict | None = None, message: str = "", fresh: bool = False) -> str | None:
    if (not enabled() or type(owner_id) is not int or owner_id != bound_owner_id()
            or not await session_active(owner_id=owner_id, session_id=session_id)):
        return None
    if not fresh and (not isinstance(submitted, dict)
                      or submitted.get("session_id") != conversation_id):
        return None
    key = session_key(owner_id, session_id)
    lease = await lease_for_session(owner_id=owner_id, session_id=session_id)
    if (lease is None or (lease["conversation_id"] is not None
                          and conversation_id != lease["conversation_id"])):
        return None
    if not authorized_step(
            series_index=lease.get("series_index"), run_ids=lease["run_ids"],
            submitted=submitted, message=message, previous_run=previous_run, fresh=fresh):
        return None
    if workspace_setup is not None and not await _saved_setup_matches(owner_id, workspace_setup):
        return None
    raw = await _redis().get(key)
    if not raw or json.loads(raw) != lease:
        return None
    result = await _redis().eval(_CLAIM, 4, key, _run_key(run_id), _quota_key(owner_id),
                                 _lease_state_key(lease["lease_id"]), owner_id, session_id,
                                 conversation_id, run_id, series_limit(lease["series_index"]),
                                 owner_window_max_runs(), raw)
    if result not in (1, 2):
        return None
    row = await _redis().get(_run_key(run_id))
    if row is None:
        return None
    parsed = json.loads(row)
    return parsed.get("lease_id") if isinstance(parsed.get("lease_id"), str) else None


async def run_binding(*, owner_id: int, conversation_id: str,
                      run_id: str, lease_id: str) -> dict[str, Any] | None:
    raw = await _redis().get(_run_key(run_id))
    if not raw:
        return None
    row = json.loads(raw)
    if (row.get("owner_id") != owner_id or row.get("conversation_id") != conversation_id
            or row.get("run_id") != run_id or row.get("lease_id") != lease_id
            or row.get("recipient_fingerprint") != recipient_fingerprint()
            or row.get("source_sha") != source_sha()):
        return None
    return row


async def lookup_run_binding(*, owner_id: int, conversation_id: str,
                             run_id: str) -> dict[str, Any] | None:
    if not enabled():
        return None
    raw = await _redis().get(_run_key(run_id))
    if not raw:
        return None
    row = json.loads(raw)
    if (row.get("owner_id") != owner_id or row.get("conversation_id") != conversation_id
            or row.get("run_id") != run_id or not isinstance(row.get("lease_id"), str)
            or not isinstance(row.get("session_id"), str)
            or row.get("source_sha") != source_sha()):
        return None
    lease = await lease_for_session(owner_id=owner_id, session_id=row["session_id"])
    if (lease is None or lease.get("lease_id") != row["lease_id"]
            or lease.get("conversation_id") != conversation_id
            or run_id not in lease.get("run_ids", ())):
        return None
    if not await session_active(owner_id=owner_id, session_id=row["session_id"]):
        return None
    return await run_binding(owner_id=owner_id, conversation_id=conversation_id,
                             run_id=run_id, lease_id=row["lease_id"])


async def session_active(*, owner_id: int, session_id: str) -> bool:
    """Use the same persisted SID owner and revocation boundary as ordinary auth."""
    from sqlalchemy import select
    from backend.infrastructure.database import async_session_factory
    from backend.infrastructure.models import AuthRefreshSession, User

    async with async_session_factory() as session:
        result = await session.execute(
            select(AuthRefreshSession.jti, User.role, User.is_active,
                   User.email_verified_at, User.email,
                   User.email_verification_blocked_at, User.deletion_requested_at)
            .join(User, User.id == AuthRefreshSession.user_id)
            .where(AuthRefreshSession.jti == session_id,
                   AuthRefreshSession.user_id == owner_id,
                   AuthRefreshSession.revoked_at.is_(None),
                   AuthRefreshSession.rotated_at.is_(None),
                   AuthRefreshSession.expires_at > datetime.now(timezone.utc).replace(tzinfo=None),
                   User.role == "user", User.is_active.is_(True),
                   User.email_verified_at.is_not(None))
        )
        row = result.one_or_none()
        if (row is None or row.email_verification_blocked_at is not None
                or row.deletion_requested_at is not None):
            return False
        return eligible_owner(
            owner_id=owner_id, role=row.role, active=row.is_active,
            verified=row.email_verified_at is not None, email=row.email,
        )


async def consent_denial_reason(*, owner_id: int, session_id: str) -> str:
    """Classify a denied own-consent without granting or exposing SID details.

    The admission decision remains ``session_active``. This extra read runs
    only after its denial and never supplies an alternative allow decision.
    """
    from sqlalchemy import select
    from backend.infrastructure.database import async_session_factory
    from backend.infrastructure.models import AuthRefreshSession, User
    from backend.services.finn_live_diagnostic_contract import (
        is_diagnostic_test_email, activation_seconds, excluded_owner_ids, matches_target,
        recipient_public_key, source_sha,
    )

    if type(owner_id) is not int or owner_id <= 0 or not isinstance(session_id, str) or not session_id:
        return "SESSION_UNAVAILABLE"
    async with async_session_factory() as session:
        result = await session.execute(
            select(AuthRefreshSession.user_id, AuthRefreshSession.revoked_at,
                   AuthRefreshSession.rotated_at, AuthRefreshSession.expires_at,
                   User.role, User.is_active, User.email_verified_at, User.email,
                   User.email_verification_blocked_at, User.deletion_requested_at)
            .join(User, User.id == AuthRefreshSession.user_id)
            .where(AuthRefreshSession.jti == session_id,
                   AuthRefreshSession.user_id == owner_id)
        )
        row = result.one_or_none()
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if (row is None or row.user_id != owner_id or row.revoked_at is not None
            or row.rotated_at is not None or row.expires_at is None
            or row.expires_at <= now):
        return "SESSION_UNAVAILABLE"
    if (row.role != "user" or row.is_active is not True or row.email_verified_at is None
            or row.email_verification_blocked_at is not None or row.deletion_requested_at is not None):
        return "OWNER_ACCOUNT_UNAVAILABLE"
    if not is_diagnostic_test_email(row.email):
        return "OWNER_TEST_DOMAIN_UNAVAILABLE"
    if not enabled() or activation_seconds() <= 0:
        return "CAPTURE_INACTIVE"
    excluded = excluded_owner_ids()
    if (recipient_public_key() is None or source_sha() is None or excluded is None):
        return "CAPTURE_CONFIG_UNAVAILABLE"
    # Do not expose whether any other test account is the designated recipient.
    if owner_id in excluded:
        return "OWNER_RESERVED"
    if not matches_target(owner_id, row.email):
        return "OWNER_ACCOUNT_UNAVAILABLE"
    return "SESSION_UNAVAILABLE"


async def append_event(event: dict[str, Any], *, owner_id: int,
                       conversation_id: str, run_id: str, lease_id: str) -> bool:
    if not enabled():
        return False
    binding = await run_binding(owner_id=owner_id, conversation_id=conversation_id,
                                run_id=run_id, lease_id=lease_id)
    if binding is None:
        return False
    if not await session_active(owner_id=owner_id, session_id=binding["session_id"]):
        return False
    encrypted = encrypt_event(event, run_id=run_id,
                              lease_id=lease_id, sequence=secrets.randbits(64),
                              forbidden_values=(binding["session_id"],))
    return (await _redis().eval(
        _APPEND, 5, _run_key(run_id), _events_key(run_id),
        session_key(owner_id, binding["session_id"]), _lease_state_key(lease_id),
        _quota_key(owner_id), owner_id,
        conversation_id, run_id, lease_id, MAX_EVENTS_PER_RUN, encrypted,
        MAX_RUN_BYTES, MAX_LEASE_BYTES, str(event.get("kind") or ""), owner_window_max_runs(),
    )) == 1


async def finalize_run(*, owner_id: int, conversation_id: str,
                       run_id: str, lease_id: str, complete: bool) -> bool:
    binding = await run_binding(owner_id=owner_id, conversation_id=conversation_id,
                                run_id=run_id, lease_id=lease_id)
    if binding is None:
        return False
    if not await session_active(owner_id=owner_id, session_id=binding["session_id"]):
        return False
    return (await _redis().eval(
        _FINALIZE, 4, _run_key(run_id), session_key(owner_id, binding["session_id"]),
        _lease_state_key(lease_id), _quota_key(owner_id), owner_id, conversation_id, run_id, lease_id,
        "complete" if complete else "incomplete", owner_window_max_runs(),
    )) == 1


def _checked_envelope(raw: bytes, *, run_id: str, lease_ref: str, fingerprint: str) -> str:
    """Only the bounded, canonical writer schema can leave the protected host."""
    invalid = "diagnostic_export_record_invalid"
    if not isinstance(raw, bytes) or len(raw) > MAX_RUN_BYTES:
        raise ValueError(invalid)
    try:
        envelope = json.loads(raw)
        if (type(envelope) is not dict or set(envelope) != {
                "version", "ephemeral_public_key", "nonce", "ciphertext",
                "recipient_fingerprint", "run_id", "lease_id", "sequence"}
                or type(envelope["version"]) is not int or envelope["version"] != 1
                or type(envelope["sequence"]) is not int or not 0 <= envelope["sequence"] < 2**64
                or envelope["run_id"] != run_id or envelope["lease_id"] != lease_ref
                or envelope["recipient_fingerprint"] != fingerprint):
            raise ValueError(invalid)
        for key, lower, upper in (("ephemeral_public_key", 32, 32), ("nonce", 12, 12),
                                  ("ciphertext", 17, MAX_EVENT_BYTES + 16)):
            decoded = base64.b64decode(envelope[key], validate=True)
            if (not lower <= len(decoded) <= upper
                    or base64.b64encode(decoded).decode("ascii") != envelope[key]):
                raise ValueError(invalid)
        # Reject duplicate names, alternate spellings and trailing material.
        canonical = json.dumps(envelope, separators=(",", ":"))
        if canonical.encode("ascii") != raw:
            raise ValueError(invalid)
        return canonical
    except (ValueError, TypeError, RecursionError):
        raise ValueError(invalid) from None


async def export_snapshot(*, lease_ref: str, expected_source_sha: str,
                          expected_recipient_fingerprint: str) -> dict[str, Any]:
    """Protected QA transport reads one exact encrypted lease, never an owner scan."""
    if not enabled():
        raise ValueError("diagnostic_export_inactive")
    if (not re.fullmatch(r"[A-Za-z0-9_-]{32}", lease_ref)
            or not re.fullmatch(r"[0-9a-f]{40}", expected_source_sha)
            or not re.fullmatch(r"[0-9a-f]{64}", expected_recipient_fingerprint)):
        raise ValueError("diagnostic_export_reference_invalid")
    raw_index = await _redis().get(_index_key(lease_ref))
    if not raw_index:
        raise ValueError("diagnostic_export_expired")
    index = json.loads(raw_index)
    owner_id = index.get("owner_id")
    sid = index.get("session_id")
    if (type(owner_id) is not int or owner_id <= 0 or not isinstance(sid, str)
            or not sid or index.get("lease_id") != lease_ref
            or index.get("source_sha") != expected_source_sha
            or index.get("recipient_fingerprint") != expected_recipient_fingerprint
            or expected_source_sha != source_sha()
            or expected_recipient_fingerprint != recipient_fingerprint()):
        raise ValueError("diagnostic_export_binding_invalid")
    raw_lease = await _redis().get(_lease_state_key(lease_ref))
    if not raw_lease or not await session_active(owner_id=owner_id, session_id=sid):
        raise ValueError("diagnostic_export_owner_unavailable")
    lease = json.loads(raw_lease)
    run_ids = lease.get("run_ids")
    conversation_id = lease.get("conversation_id")
    limit = series_limit(lease.get("series_index"))
    if (lease.get("stopped") is not False
            or lease.get("owner_window_max_runs") != owner_window_max_runs()
            or lease.get("lease_id") != lease_ref or lease.get("owner_id") != owner_id
            or lease.get("session_id") != sid
            or lease.get("source_sha") != expected_source_sha
            or lease.get("recipient_fingerprint") != expected_recipient_fingerprint
            or not limit or not isinstance(run_ids, list) or len(run_ids) > limit
            or len(set(run_ids)) != len(run_ids)
            or (run_ids and not isinstance(conversation_id, str))):
        raise ValueError("diagnostic_export_lease_invalid")
    runs = []
    total_bytes = 0
    for run_id in run_ids:
        if not isinstance(run_id, str) or not re.fullmatch(r"finn-v2-run-[0-9a-f]{32}", run_id):
            raise ValueError("diagnostic_export_run_invalid")
        raw_run = await _redis().get(_run_key(run_id))
        if not raw_run:
            raise ValueError("diagnostic_export_run_expired")
        row = json.loads(raw_run)
        if (row.get("run_id") != run_id or row.get("owner_id") != owner_id
                or row.get("session_id") != sid
                or row.get("conversation_id") != conversation_id
                or row.get("lease_id") != lease_ref
                or row.get("source_sha") != expected_source_sha
                or row.get("recipient_fingerprint") != expected_recipient_fingerprint):
            raise ValueError("diagnostic_export_run_binding_invalid")
        records = await _redis().lrange(_events_key(run_id), 0, MAX_EVENTS_PER_RUN)
        if len(records) > MAX_EVENTS_PER_RUN:
            raise ValueError("diagnostic_export_event_count_invalid")
        encoded = []
        for raw in records:
            total_bytes += len(raw)
            if total_bytes > MAX_LEASE_BYTES:
                raise ValueError("diagnostic_export_over_budget")
            encoded.append(_checked_envelope(raw, run_id=run_id, lease_ref=lease_ref,
                                             fingerprint=expected_recipient_fingerprint))
        receipts = row.get("receipt_count", 0)
        if type(receipts) is not int or not 0 <= receipts <= 2:
            raise ValueError("diagnostic_export_record_invalid")
        chain_complete = (row.get("capture_status") == "complete"
                          and type(row.get("api_entry_count")) is int
                          and row["api_entry_count"] == 1
                          and type(row.get("summary_count")) is int
                          and row["summary_count"] == 1
                          and type(row.get("receipt_count")) is int
                          and row["receipt_count"] >= 1)
        runs.append({"run_id": run_id,
                     "capture_status": "complete" if chain_complete else "incomplete",
                     "record_count": len(encoded),
                     "receipt_count": receipts,
                     "ciphertext_records": encoded})
    # Never release the assembled projection if the grant changed during the read.
    if (not await session_active(owner_id=owner_id, session_id=sid)
            or await _redis().get(_index_key(lease_ref)) != raw_index
            or await _redis().get(session_key(owner_id, sid)) != raw_lease
            or await _redis().get(_lease_state_key(lease_ref)) != raw_lease
            or not enabled() or expected_source_sha != source_sha()
            or expected_recipient_fingerprint != recipient_fingerprint()):
        raise ValueError("diagnostic_export_owner_unavailable")
    return {"version": 1, "lease_reference": lease_ref,
            "source_sha": expected_source_sha,
            "recipient_fingerprint": expected_recipient_fingerprint,
            "run_count": len(runs),
            "event_count": sum(run["record_count"] for run in runs),
            "capture_status": "complete" if runs and all(
                run["capture_status"] == "complete" and run["record_count"] > 0
                for run in runs) else "incomplete",
            "runs": runs}
