"""Finite, owner-scoped SSE leases shared by production API workers."""
import asyncio
import os
import secrets
import time
from functools import lru_cache

from fastapi import HTTPException

MAX_STREAMS = 2
MAX_SECONDS = 120
POLL_SECONDS = 1.0
LEASE_SECONDS = MAX_SECONDS + 15
_LOCAL = {}
_ACQUIRE = """
local now = redis.call('TIME')
local seconds = tonumber(now[1]) + tonumber(now[2]) / 1000000
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', seconds)
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[1]) then return 0 end
redis.call('ZADD', KEYS[1], seconds + tonumber(ARGV[2]), ARGV[3])
redis.call('EXPIRE', KEYS[1], ARGV[2])
return 1
"""


@lru_cache(maxsize=1)
def _client():
    import redis.asyncio as redis
    url = os.getenv('REDIS_URL') or os.getenv('CELERY_BROKER_URL')
    if not url:
        raise RuntimeError('Stream admission requires Redis')
    return redis.from_url(url, socket_connect_timeout=1, socket_timeout=1)


async def acquire_stream(owner):
    environment = os.getenv('APP_ENV', 'development').lower()
    key = f'finn-stream:{environment}:v1:{int(owner)}'
    token = secrets.token_urlsafe(24)
    shared = environment in {'production', 'staging'}
    if shared:
        try:
            admitted = await _client().eval(_ACQUIRE, 1, key, MAX_STREAMS, LEASE_SECONDS, token)
        except Exception as exc:
            raise HTTPException(503, 'Stream temporarily unavailable; use polling.') from exc
    else:
        # No await between count and insertion: atomic within the development loop.
        now = time.monotonic()
        leases = {t: expiry for t, expiry in _LOCAL.get(key, {}).items() if expiry > now}
        admitted = len(leases) < MAX_STREAMS
        if admitted:
            leases[token] = now + LEASE_SECONDS
        _LOCAL[key] = leases
    if not admitted:
        raise HTTPException(429, 'Too many active streams.', headers={'Retry-After': '2'})
    return key, token, shared


async def release_stream(lease):
    key, token, shared = lease
    if shared:
        try:
            await asyncio.wait_for(_client().zrem(key, token), timeout=2)
        except Exception:
            # A failed release cannot make an unbounded lease: Redis expires it.
            pass
    else:
        leases = _LOCAL.get(key, {})
        leases.pop(token, None)
        if not leases:
            _LOCAL.pop(key, None)
