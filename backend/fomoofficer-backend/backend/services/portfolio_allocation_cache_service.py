"""Owner-bound proposal reuse across API workers; cache availability never invents a new draft."""
import asyncio
import json
import os
import secrets
from datetime import datetime, timezone
from functools import lru_cache

from fastapi import HTTPException

from backend.services.portfolio_allocation_proposal_service import cached_allocation, cache_allocation

_TTL = 3600
_MAX_BYTES = 16384
_WAIT_ATTEMPTS = 260
_CREATE_TIMEOUT = 60
_LOCK_TTL = 90
_COMMIT = """
if redis.call('GET', KEYS[1]) ~= ARGV[1] then return 0 end
redis.call('SET', KEYS[2], ARGV[2], 'EX', ARGV[3])
return 1
"""
_RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end
return 0
"""


@lru_cache(maxsize=1)
def _redis_client():
    import redis.asyncio as redis
    url = os.getenv("REDIS_URL") or os.getenv("CELERY_BROKER_URL")
    if not url:
        raise RuntimeError("Allocation proposal reuse requires Redis")
    return redis.from_url(url, socket_connect_timeout=1, socket_timeout=1)


def _unavailable():
    return HTTPException(503, "Portefeuillevoorstel tijdelijk niet beschikbaar; probeer opnieuw.")


def _stamp(result):
    if result.get("status") != "ready":
        return result
    return {**result, "proposal_id": secrets.token_urlsafe(16),
            "created_at": datetime.now(timezone.utc).isoformat()}


def _decode(raw, owner, environment, validate):
    if (len(raw.encode("utf-8")) if isinstance(raw, str) else len(raw)) > _MAX_BYTES:
        raise ValueError("allocation_cache_oversized")
    envelope = json.loads(raw)
    if (type(envelope.get("owner")) is not int or envelope["owner"] != owner
            or envelope.get("environment") != environment or envelope.get("version") != 3):
        raise ValueError("allocation_cache_context_mismatch")
    result = envelope["result"]
    if (result.get("status") != "ready" or not isinstance(result.get("proposal_id"), str)
            or not result["proposal_id"] or not isinstance(result.get("created_at"), str)):
        raise ValueError("allocation_cache_invalid")
    return validate(result)


async def get_or_create_allocation(key, owner, environment, create, validate):
    app_environment = os.getenv("APP_ENV", "development").lower()
    if app_environment not in {"production", "staging"}:
        existing = cached_allocation(key)
        if existing is not None:
            return validate(existing)
        result = await asyncio.wait_for(create(), timeout=_CREATE_TIMEOUT)
        if result.get("status") == "ready":
            validate(result)
            result = _stamp(result)
            cache_allocation(key, result)
        return result

    identity = f"portfolio-allocation:{app_environment}:v3:{key}"
    lock_key = identity + ":lock"
    token = secrets.token_urlsafe(24)
    acquired = False
    try:
        client = _redis_client()
        raw = await client.get(identity)
        if raw is not None:
            return _decode(raw, owner, environment, validate)
        acquired = await client.set(lock_key, token, nx=True, ex=_LOCK_TTL)
        if not acquired:
            for _ in range(_WAIT_ATTEMPTS):
                await asyncio.sleep(0.25)
                raw = await client.get(identity)
                if raw is not None:
                    return _decode(raw, owner, environment, validate)
            raise _unavailable()  # A follower never starts a competing generation.
        try:
            # A previous holder may have committed between our GET and SET NX.
            raw = await client.get(identity)
            if raw is not None:
                return _decode(raw, owner, environment, validate)
            result = await asyncio.wait_for(create(), timeout=_CREATE_TIMEOUT)
            if result.get("status") != "ready":
                return result
            validate(result)
            result = _stamp(result)
            payload = json.dumps({"owner": owner, "environment": environment, "version": 3, "result": result}, ensure_ascii=False)
            if len(payload.encode("utf-8")) > _MAX_BYTES:
                raise _unavailable()
            committed = await client.eval(_COMMIT, 2, lock_key, identity, token, payload, _TTL)
            if committed != 1:
                raise _unavailable()  # An expired holder cannot publish a different draft.
            return result
        finally:
            await client.eval(_RELEASE, 1, lock_key, token)
    except HTTPException:
        raise
    except Exception as exc:
        raise _unavailable() from exc
