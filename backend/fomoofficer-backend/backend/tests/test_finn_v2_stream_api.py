import asyncio
from types import SimpleNamespace

import pytest

from backend.api import finn_v2_api


class _TrackingSession:
    def __init__(self):
        self.entered = 0
        self.exited = 0

    async def __aenter__(self):
        self.entered += 1
        return self

    async def __aexit__(self, _exc_type, _exc, _traceback):
        self.exited += 1


def _install_envelope_loader(monkeypatch, envelopes):
    session = _TrackingSession()
    remaining = iter(envelopes)

    class _Gateway:
        def __init__(self, _session):
            pass

        async def get_run(self, **_kwargs):
            return SimpleNamespace(id="run-1")

    class _RunService:
        def __init__(self, _session):
            pass

        async def envelope_from_run(self, _run):
            return next(remaining)

    monkeypatch.setattr(finn_v2_api, "async_session_factory", lambda: session)
    monkeypatch.setattr(finn_v2_api, "FinnV2GatewayService", _Gateway)
    monkeypatch.setattr(finn_v2_api, "FinnV2RunService", _RunService)
    return session


def test_finn_v2_stream_closes_session_before_terminal_sse_delivery(monkeypatch):
    """The terminal event must not retain a checked-out request DB connection."""

    envelope = SimpleNamespace(status="completed", model_dump=lambda **kwargs: {"run_id": "run-1", "status": "completed"})
    session = _install_envelope_loader(monkeypatch, [envelope])

    class _Request:
        async def is_disconnected(self):
            return False

    monkeypatch.setattr(finn_v2_api, "get_current_user", lambda: {"id": 7})

    async def exercise():
        response = await finn_v2_api.stream_finn_v2_run(
            run_id="run-1",
            raw_request=_Request(),
            current_user={"id": 7},
        )
        events = [event async for event in response.body_iterator]
        return events, response.headers

    events, headers = asyncio.run(exercise())

    assert events == ['event: run.completed\ndata: {"run_id": "run-1", "status": "completed"}\n\n']
    assert headers["x-accel-buffering"] == "no"
    assert headers["cache-control"] == "no-cache, no-transform"
    assert session.entered == session.exited == 1


def test_finn_v2_stream_preserves_the_terminal_next_step_from_polling(monkeypatch):
    polling_envelope = {
        "run_id": "run-next-step",
        "status": "completed",
        "response": {
            "mode": "EVALUATE",
            "next_step": {
                "title": "Leg een beslisregel vast",
                "instruction": "Leg eerst een toetsbare beslisregel vast.",
                "requires_confirmation": False,
            },
        },
    }
    envelope = SimpleNamespace(status="completed", model_dump=lambda **kwargs: polling_envelope)
    _install_envelope_loader(monkeypatch, [envelope])

    class _Request:
        async def is_disconnected(self):
            return False

    async def exercise():
        response = await finn_v2_api.stream_finn_v2_run(
            run_id="run-next-step", raw_request=_Request(), current_user={"id": 7}
        )
        return [event async for event in response.body_iterator]

    event = asyncio.run(exercise())[0]
    assert '"next_step": {"title": "Leg een beslisregel vast"' in event
    assert '"instruction": "Leg eerst een toetsbare beslisregel vast."' in event


def test_finn_v2_stream_disconnects_before_opening_a_session(monkeypatch):
    session = _install_envelope_loader(monkeypatch, [])

    class _Request:
        async def is_disconnected(self):
            return True

    async def exercise():
        response = await finn_v2_api.stream_finn_v2_run(
            run_id="run-1",
            raw_request=_Request(),
            current_user={"id": 7},
        )
        return [event async for event in response.body_iterator]

    assert asyncio.run(exercise()) == []
    assert session.entered == session.exited == 0


def test_finn_v2_envelope_loader_closes_session_when_reconstruction_fails(monkeypatch):
    session = _TrackingSession()

    class _Gateway:
        def __init__(self, _session):
            pass

        async def get_run(self, **_kwargs):
            raise RuntimeError("reconstruction failed")

    monkeypatch.setattr(finn_v2_api, "async_session_factory", lambda: session)
    monkeypatch.setattr(finn_v2_api, "FinnV2GatewayService", _Gateway)

    with pytest.raises(RuntimeError, match="reconstruction failed"):
        asyncio.run(finn_v2_api._load_run_envelope(run_id="run-1", user_id=7))

    assert session.entered == session.exited == 1


def test_finn_v2_envelope_loader_closes_session_when_cancelled(monkeypatch):
    session = _TrackingSession()

    class _Gateway:
        def __init__(self, _session):
            pass

        async def get_run(self, **_kwargs):
            raise asyncio.CancelledError()

    monkeypatch.setattr(finn_v2_api, "async_session_factory", lambda: session)
    monkeypatch.setattr(finn_v2_api, "FinnV2GatewayService", _Gateway)

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(finn_v2_api._load_run_envelope(run_id="run-1", user_id=7))

    assert session.entered == session.exited == 1


def test_finn_v2_pending_stream_releases_a_session_after_every_poll(monkeypatch):
    pending = SimpleNamespace(status="reasoning", model_dump=lambda **kwargs: {"run_id": "run-1", "status": "reasoning"})
    completed = SimpleNamespace(status="completed", model_dump=lambda **kwargs: {"run_id": "run-1", "status": "completed"})
    session = _install_envelope_loader(monkeypatch, [pending, pending, completed])

    class _Request:
        async def is_disconnected(self):
            return False

    async def exercise():
        response = await finn_v2_api.stream_finn_v2_run(
            run_id="run-1",
            raw_request=_Request(),
            current_user={"id": 7},
        )
        return [event async for event in response.body_iterator]

    events = asyncio.run(exercise())

    assert [event.split("\n", 1)[0] for event in events] == ["event: run.reasoning", "event: run.completed"]
    assert session.entered == session.exited == 3


@pytest.fixture(autouse=True)
def _stream_auth_dependency(monkeypatch):
    from unittest.mock import AsyncMock
    monkeypatch.setattr(finn_v2_api, "get_current_user", AsyncMock(return_value={"id": 7}))


@pytest.mark.parametrize('zone', ['utc', 'naive', 'offset'])
def test_actual_fastapi_polling_and_sse_use_identical_json_projection(monkeypatch, zone):
    """Pydantic's UTC Z/Decimal serializers must survive the SSE boundary."""
    import json
    from datetime import datetime, timezone, timedelta
    from decimal import Decimal
    from unittest.mock import AsyncMock
    from fastapi import FastAPI, Request
    from fastapi.testclient import TestClient
    from backend.schemas.finn_v2_schema import AgentRunStatusEnvelope

    tz = {'utc': timezone.utc, 'naive': None, 'offset': timezone(timedelta(hours=5, minutes=30))}[zone]
    instant = datetime(2026, 12, 17, 19, 14, 59, 767131, tzinfo=tz)
    envelope = AgentRunStatusEnvelope(
        run_id='run-parity', conversation_id='conversation-parity',
        status='completed', visibility='visible', created_at=instant,
        updated_at=instant, completed_at=instant,
        runtime_trace={'source_time': instant, 'exact_amount': Decimal('1.20')},
    )
    monkeypatch.setattr(finn_v2_api, '_load_run_envelope', AsyncMock(return_value=envelope))
    app = FastAPI()

    @app.get('/poll', response_model=AgentRunStatusEnvelope)
    async def poll():
        return envelope

    @app.get('/stream')
    async def stream(request: Request):
        return await finn_v2_api.stream_finn_v2_run('run-parity', request, {'id': 7})

    with TestClient(app) as client:
        polled = client.get('/poll')
        streamed = client.get('/stream')
    assert polled.status_code == streamed.status_code == 200
    event = next(line[6:] for line in streamed.text.splitlines() if line.startswith('data: '))
    assert json.loads(event) == polled.json()
    if zone == 'utc':
        assert polled.json()['created_at'].endswith('Z')
