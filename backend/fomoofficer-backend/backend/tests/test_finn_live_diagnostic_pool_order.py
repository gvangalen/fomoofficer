"""The diagnostic SID lookup must not contend with its own run lookup."""

import asyncio
from types import SimpleNamespace

import pytest

from backend.services import finn_v2_run_service, finn_live_diagnostic_worker
from backend.services import finn_live_diagnostic_store


def test_single_slot_pool_released_before_diagnostic_lease_lookup(monkeypatch):
    slot = asyncio.Semaphore(1)
    steps = []

    class Session:
        async def __aenter__(self):
            await slot.acquire()
            steps.append("candidate_session_open")
            return self

        async def __aexit__(self, *_args):
            steps.append("candidate_session_closed")
            slot.release()

    class Runs:
        async def get_by_id_for_user(self, *, run_id, user_id):
            assert (run_id, user_id) == ("own-run", 7)
            steps.append("candidate_read")
            return SimpleNamespace(visibility="visible", conversation_id="own-conversation")

    class Service(finn_v2_run_service.FinnV2RunService):
        def __init__(self, _session):
            self.runs = Runs()

    async def lookup_run_binding(*, owner_id, conversation_id, run_id):
        assert (owner_id, conversation_id, run_id) == (7, "own-conversation", "own-run")
        await slot.acquire()
        try:
            steps.append("lease_lookup_open")
            return {"lease_id": "own-lease"}
        finally:
            steps.append("lease_lookup_closed")
            slot.release()

    monkeypatch.setattr(finn_v2_run_service, "async_session_factory", Session)
    monkeypatch.setattr(finn_live_diagnostic_store, "lookup_run_binding", lookup_run_binding)
    visible, buffer = asyncio.run(Service._visible_run_and_diagnostic_buffer(
        run_id="own-run", user_id=7, diagnostic_observation=True))
    assert visible is True and isinstance(buffer, finn_live_diagnostic_worker.DiagnosticCallBuffer)
    assert (buffer.owner_id, buffer.conversation_id, buffer.run_id, buffer.lease_id) == (
        7, "own-conversation", "own-run", "own-lease")
    assert steps == ["candidate_session_open", "candidate_read",
                     "candidate_session_closed", "lease_lookup_open",
                     "lease_lookup_closed"]


def test_diagnostic_lookup_is_not_attempted_for_invisible_or_missing_run(monkeypatch):
    steps = []
    row = SimpleNamespace(visibility="private", conversation_id="own-conversation")

    class Session:
        async def __aenter__(self):
            steps.append("open")
            return self

        async def __aexit__(self, *_args):
            steps.append("closed")

    class Runs:
        async def get_by_id_for_user(self, **_kwargs):
            return row

    class Service(finn_v2_run_service.FinnV2RunService):
        def __init__(self, _session):
            self.runs = Runs()

    async def forbidden_prepare(**_kwargs):
        pytest.fail("invisible or missing run must not claim a diagnostic lease")

    monkeypatch.setattr(finn_v2_run_service, "async_session_factory", Session)
    monkeypatch.setattr(finn_live_diagnostic_worker, "prepare_buffer", forbidden_prepare)
    assert asyncio.run(Service._visible_run_and_diagnostic_buffer(
        run_id="own-run", user_id=7, diagnostic_observation=True)) == (False, None)
    assert steps == ["open", "closed"]
    row = None
    with pytest.raises(LookupError, match="run not found"):
        asyncio.run(Service._visible_run_and_diagnostic_buffer(
            run_id="own-run", user_id=7, diagnostic_observation=True))
    assert steps == ["open", "closed", "open", "closed"]
