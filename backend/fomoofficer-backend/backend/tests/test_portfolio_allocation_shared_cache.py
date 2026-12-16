import asyncio
import json
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from backend.services import portfolio_allocation_cache_service as cache
from backend.services import portfolio_allocation_proposal_service as proposals


def ready(cash=20):
    return {"status": "ready", "proposal": {"environment": "live", "cash": cash, "stocks": 0, "crypto": 100-cash,
        "explanation": "Selected account target.", "assumptions": "Holdings are unknown."},
        "portfolio_snapshot": {"environment": "live", "available": False}, "setup_count": 0, "crypto_asset": "BTC"}


def validate(result):
    return proposals.validate_allocation_result(result, "live", {"stocks": 0})


class Redis:
    def __init__(self, shared): self.shared = shared
    async def get(self, key): return self.shared.get(key)
    async def set(self, key, value, *, nx=False, ex=None):
        assert ex in {90, 3600}
        if nx and key in self.shared: return False
        self.shared[key] = value
        return True
    async def eval(self, script, count, *args):
        if count == 2:
            lock, key, token, payload, ttl = args
            assert ttl == 3600
            if self.shared.get(lock) != token: return 0
            self.shared[key] = payload
            return 1
        lock, token = args
        if self.shared.get(lock) == token:
            del self.shared[lock]
            return 1
        return 0


@pytest.fixture
def shared(monkeypatch):
    store = {}
    monkeypatch.setenv("APP_ENV", "production")
    # Separate client objects stand for separate API-worker connections.
    monkeypatch.setattr(cache, "_redis_client", lambda: Redis(store))
    return store


def test_separate_workers_reuse_one_validated_proposal_and_id(shared):
    first = AsyncMock(return_value=ready(20)); other = AsyncMock(return_value=ready(25))
    a = asyncio.run(cache.get_or_create_allocation("identity", 7, "live", first, validate))
    proposals._CACHE.clear()  # A different process has no first worker's memory.
    b = asyncio.run(cache.get_or_create_allocation("identity", 7, "live", other, validate))
    assert a == b and a["proposal"]["cash"] == 20 and a["proposal_id"]
    first.assert_awaited_once(); other.assert_not_awaited()


def test_concurrent_misses_coalesce_instead_of_calling_model_twice(shared):
    calls = []
    async def make():
        calls.append(True)
        await asyncio.sleep(0.01)
        return ready()
    async def run():
        return await asyncio.gather(*(cache.get_or_create_allocation("same", 7, "live", make, validate) for _ in range(2)))
    a, b = asyncio.run(run())
    assert a == b and len(calls) == 1


def test_expired_lock_holder_cannot_overwrite_or_release_new_holder(shared):
    async def make():
        shared["portfolio-allocation:production:v3:key:lock"] = "replacement-owner"
        return ready()
    with pytest.raises(HTTPException) as error:
        asyncio.run(cache.get_or_create_allocation("key", 7, "live", make, validate))
    assert error.value.status_code == 503
    assert shared == {"portfolio-allocation:production:v3:key:lock": "replacement-owner"}


def test_follower_times_out_without_generating_a_second_result(shared, monkeypatch):
    shared["portfolio-allocation:production:v3:key:lock"] = "other"
    monkeypatch.setattr(cache, "_WAIT_ATTEMPTS", 2)
    monkeypatch.setattr(cache.asyncio, "sleep", AsyncMock())
    make = AsyncMock(return_value=ready())
    with pytest.raises(HTTPException) as error:
        asyncio.run(cache.get_or_create_allocation("key", 7, "live", make, validate))
    assert error.value.status_code == 503
    make.assert_not_awaited()


@pytest.mark.parametrize("change", [{"owner": 8}, {"owner": True}, {"environment": "paper"}, {"version": 2}, {"result": ready(101)}])
def test_cache_context_and_content_are_revalidated(shared, change):
    stored = {"owner": 7, "environment": "live", "version": 3,
              "result": {**ready(), "proposal_id": "same-id", "created_at": "2026-12-16T18:00:00Z"}, **change}
    shared["portfolio-allocation:production:v3:key"] = json.dumps(stored)
    make = AsyncMock(return_value=ready())
    with pytest.raises(HTTPException) as error:
        asyncio.run(cache.get_or_create_allocation("key", 7, "live", make, validate))
    assert error.value.status_code == 503
    make.assert_not_awaited()


def test_redis_failure_does_not_fall_back_to_worker_local_generation(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    def broken(): raise RuntimeError("Redis unavailable")
    monkeypatch.setattr(cache, "_redis_client", broken)
    make = AsyncMock(return_value=ready())
    with pytest.raises(HTTPException) as error:
        asyncio.run(cache.get_or_create_allocation("key", 7, "live", make, validate))
    assert error.value.status_code == 503
    make.assert_not_awaited()


def test_wrong_scope_from_provider_is_not_cached(shared):
    result = ready(); result["proposal"]["explanation"] = "For the fictitious Paper portfolio of 10,000."
    with pytest.raises(HTTPException):
        asyncio.run(cache.get_or_create_allocation("key", 7, "live", AsyncMock(return_value=result), validate))
    assert shared == {}


def test_generation_deadline_releases_lock_without_publishing(shared, monkeypatch):
    monkeypatch.setattr(cache, "_CREATE_TIMEOUT", 0.001)
    async def slow():
        await asyncio.sleep(0.1)
        return ready()
    with pytest.raises(HTTPException) as error:
        asyncio.run(cache.get_or_create_allocation("slow", 7, "live", slow, validate))
    assert error.value.status_code == 503 and shared == {}
