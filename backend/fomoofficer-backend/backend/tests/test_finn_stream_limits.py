import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from backend.services import finn_stream_admission_service as limits
from backend.api import finn_v2_api as api


@pytest.fixture(autouse=True)
def local(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'development')
    limits._LOCAL.clear()
    monkeypatch.setattr(api, 'get_current_user', AsyncMock(return_value={'id': 5}))
    yield
    limits._LOCAL.clear()


def test_local_owner_limit_and_exact_release():
    async def run():
        a, b = await asyncio.gather(limits.acquire_stream(1), limits.acquire_stream(1))
        with pytest.raises(HTTPException) as exc:
            await limits.acquire_stream(1)
        assert exc.value.status_code == 429
        other = await limits.acquire_stream(2)
        await limits.release_stream(a)
        c = await limits.acquire_stream(1)
        await limits.release_stream(a)  # stale token must not release c/b
        with pytest.raises(HTTPException):
            await limits.acquire_stream(1)
        for lease in [b, c, other]:
            await limits.release_stream(lease)
        assert not limits._LOCAL
    asyncio.run(run())


def test_local_expired_leases_are_reclaimed(monkeypatch):
    async def run():
        await limits.acquire_stream(1)
        await limits.acquire_stream(1)
        original = limits.time.monotonic
        now = original()
        monkeypatch.setattr(limits.time, 'monotonic', lambda: now + limits.LEASE_SECONDS + 1)
        assert await limits.acquire_stream(1)
    asyncio.run(run())


def test_production_no_local_fallback(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'production')
    client = SimpleNamespace(eval=AsyncMock(side_effect=ConnectionError()))
    monkeypatch.setattr(limits, '_client', lambda: client)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(limits.acquire_stream(1))
    assert exc.value.status_code == 503
    assert not limits._LOCAL


@pytest.mark.parametrize('kind', ['terminal', 'disconnect', 'exception', 'deadline'])
def test_stream_releases_on_every_exit(monkeypatch, kind):
    async def run():
        initial = SimpleNamespace(status='completed' if kind == 'terminal' else 'running', model_dump=lambda **kwargs: {'status': 'running'})
        loader = AsyncMock(side_effect=[initial, RuntimeError('load failure')])
        monkeypatch.setattr(api, '_load_run_envelope', loader)
        monkeypatch.setattr(limits, 'POLL_SECONDS', 0)
        if kind == 'deadline':
            monkeypatch.setattr(limits, 'MAX_SECONDS', 0)
        req = SimpleNamespace(is_disconnected=AsyncMock(return_value=kind == 'disconnect'))
        response = await api.stream_finn_v2_run('run', req, {'id': 5})
        if kind == 'exception':
            with pytest.raises(RuntimeError):
                events = [event async for event in response.body_iterator]
        else:
            events = [event async for event in response.body_iterator]
            if kind == 'deadline':
                assert 'stream.timeout' in ''.join(events)
        assert not limits._LOCAL
        assert all(call.kwargs['user_id'] == 5 for call in loader.call_args_list)
    asyncio.run(run())


def test_ownership_denial_before_admission(monkeypatch):
    async def run():
        loader = AsyncMock(side_effect=HTTPException(404))
        monkeypatch.setattr(api, '_load_run_envelope', loader)
        admission = AsyncMock()
        monkeypatch.setattr(limits, 'acquire_stream', admission)
        with pytest.raises(HTTPException):
            await api.stream_finn_v2_run('foreign', SimpleNamespace(is_disconnected=AsyncMock(return_value=False)), {'id': 5})
        admission.assert_not_called()
    asyncio.run(run())


def test_shared_admission_and_token_release(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'production')
    class Redis:
        def __init__(self):
            self.entries = {}
        async def eval(self, script, count, key, maximum, ttl, token):
            assert 'ZREMRANGEBYSCORE' in script and "redis.call('TIME')" in script
            assert count == 1 and ttl == limits.LEASE_SECONDS
            entries = self.entries.setdefault(key, set())
            if len(entries) >= maximum:
                return 0
            entries.add(token)
            return 1
        async def zrem(self, key, token):
            self.entries[key].discard(token)
    redis = Redis()
    monkeypatch.setattr(limits, '_client', lambda: redis)
    async def run():
        first, second = await asyncio.gather(limits.acquire_stream(7), limits.acquire_stream(7))
        with pytest.raises(HTTPException) as exc:
            await limits.acquire_stream(7)
        assert exc.value.status_code == 429
        await limits.release_stream(first)
        third = await limits.acquire_stream(7)
        await limits.release_stream(first)
        assert second[1] in redis.entries[second[0]] and third[1] in redis.entries[third[0]]
        assert await limits.acquire_stream(8)
    asyncio.run(run())


def test_logout_closes_stream_and_releases_slot(monkeypatch):
    async def run():
        envelope = SimpleNamespace(status='running', model_dump=lambda **kwargs: {'status': 'running'})
        loader = AsyncMock(return_value=envelope)
        monkeypatch.setattr(api, '_load_run_envelope', loader)
        auth = AsyncMock(side_effect=HTTPException(401))
        monkeypatch.setattr(api, 'get_current_user', auth)
        monkeypatch.setattr(limits, 'POLL_SECONDS', 0)
        response = await api.stream_finn_v2_run('run', SimpleNamespace(is_disconnected=AsyncMock(return_value=False)), {'id': 5})
        with pytest.raises(HTTPException) as exc:
            _ = [e async for e in response.body_iterator]
        assert exc.value.status_code == 401
        assert loader.await_count == 1
        assert not limits._LOCAL
    asyncio.run(run())
