import asyncio
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_private_observation import (
    append_private_observation, PRIVATE_COACH_AUDIT_KEY, MAX_EVENT_BYTES, MAX_EVENTS,
)
from backend.services.finn_v2_responses_loop import FinnResponsesLoop
from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
from backend.domain.finn_v2_runtime_contract import new_runtime_contract_state, RuntimeContractConflictError
from backend.services.finn_v2_run_service import _trusted_cursor_previous_response


def event(text="private draft", kind="model_draft"):
    return {"kind": kind, "content": text,
            "metadata": {"provider_response_id": "resp-1", "Authorization": "not-retained"}}


def test_append_is_immutable_bounded_and_excludes_unknown_metadata():
    original = {"public": 1}
    first = append_private_observation(original, event())
    second = append_private_observation(first, event("repaired draft"))
    assert original == {"public": 1}
    assert len(first[PRIVATE_COACH_AUDIT_KEY]["events"]) == 1
    assert [e["content"] for e in second[PRIVATE_COACH_AUDIT_KEY]["events"]] == ["private draft", "repaired draft"]
    assert "Authorization" not in json.dumps(second)
    big = append_private_observation(second, event("x" * (MAX_EVENT_BYTES + 1)))
    retained = big[PRIVATE_COACH_AUDIT_KEY]["events"][-1]
    assert retained["content_retained"] is False and "content" not in retained
    assert retained["sha256"] == hashlib.sha256(("x" * (MAX_EVENT_BYTES + 1)).encode()).hexdigest()
    for _ in range(MAX_EVENTS):
        big = append_private_observation(big, event("x"))
    assert len(big[PRIVATE_COACH_AUDIT_KEY]["events"]) == MAX_EVENTS
    assert big[PRIVATE_COACH_AUDIT_KEY]["dropped_events"] > 0


@pytest.mark.parametrize("bad", [event(kind="encrypted_reasoning"), {"kind": "model_draft", "content": {"reasoning": "never"}}])
def test_only_visible_typed_events_are_accepted(bad):
    with pytest.raises(ValueError):
        append_private_observation({}, bad)


class Provider:
    def __init__(self, outputs):
        self.outputs = outputs
        self.requests = []
        self.responses = self

    async def create(self, **kwargs):
        self.requests.append(deepcopy(kwargs))
        return self.outputs.pop(0)


def response(identifier, text="", calls=()):
    return SimpleNamespace(id=identifier, status="completed", output_text=text, output=list(calls))


@pytest.mark.parametrize("projected", [{}, {"status": "unavailable", "reason": "source_unknown"}])
def test_loop_captures_exact_falsey_projection_before_send_and_original_draft(projected):
    call = SimpleNamespace(type="function_call", call_id="call-1", name="get_my_profile_and_risk_style", arguments="{}")
    provider = Provider([response("p1", calls=[call]), response("p2", "  Originele coachtekst.  ")])
    observations = []

    async def execute(_):
        return {"status": "completed", "raw_marker": "must-not-be-model-view", "_model_output": projected}

    async def observe(item):
        # The model view must be durably handed off before the next provider call.
        if item["kind"] == "tool_model_view":
            assert len(provider.requests) == 1
        observations.append(deepcopy(item))

    result = asyncio.run(FinnResponsesLoop(client=provider, executor=execute,
        on_private_observation=observe).run(message="Lees mijn profiel. Lees alleen.",
        instructions="Antwoord helder.", model_led_coach=True, read_only_turn=True))
    sent = next(x["output"] for x in provider.requests[1]["input"] if x.get("type") == "function_call_output")
    assert observations[0]["content"] == sent == json.dumps(projected, default=str)
    assert "must-not-be-model-view" not in observations[0]["content"]
    assert observations[-1]["kind"] == "model_draft"
    assert observations[-1]["content"] == "  Originele coachtekst.  "
    assert "on_private_observation" not in repr(provider.requests)
    assert all("model_visible_output" not in repr(t) for t in result.tool_trace)
    assert result.text == "Originele coachtekst."


def test_observer_failure_does_not_change_model_answer_or_log_private_text(caplog):
    provider = Provider([response("p1", "Correct antwoord.")])

    async def broken(_):
        raise ValueError("private-secret-do-not-log")

    result = asyncio.run(FinnResponsesLoop(client=provider, executor=AsyncMock(),
        on_private_observation=broken).run(message="Hallo", instructions="Antwoord.", model_led_coach=True))
    assert result.text == "Correct antwoord."
    assert "private-secret-do-not-log" not in caplog.text


def repository_and_row():
    run = SimpleNamespace(id="run-1", conversation_id="conv-1", trace_id="trace-1", user_id=7, message="Lees alleen.")
    state = new_runtime_contract_state(run=run, contract_id="contract-1")
    row = SimpleNamespace(run_id=run.id, conversation_id=run.conversation_id, trace_id=run.trace_id,
        user_id=7, contract_id="contract-1", contract_version=state["contract_version"],
        state_json=state, revision=0, updated_at=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc), terminal_projection_json=None)
    repo = FinnV2RuntimeContractRepository(object())
    repo._required_for_update = AsyncMock(return_value=row)
    repo._flush_with_rollback = AsyncMock()
    return repo, row


def test_private_repository_write_is_owner_bound_and_does_not_revise_public_contract():
    repo, row = repository_and_row()
    before = deepcopy(row.state_json)
    with pytest.raises(RuntimeContractConflictError, match="owner_mismatch"):
        asyncio.run(repo.record_private_coach_observation(run_id=row.run_id, user_id=8, event=event()))
    assert row.state_json == before
    asyncio.run(repo.record_private_coach_observation(run_id=row.run_id, user_id=7, event=event()))
    assert row.revision == 0
    assert {k: v for k, v in row.state_json.items() if k != PRIVATE_COACH_AUDIT_KEY} == before
    assert row.terminal_projection_json is None


def test_terminal_materialization_keeps_audit_private_and_prior_context_excludes_it():
    repo, row = repository_and_row()
    row.state_json = append_private_observation(row.state_json, event("private-original-marker"))
    asyncio.run(repo.materialize_terminal(run_id=row.run_id, status="completed", mode="READ",
        response={"content": "Publiek antwoord."}, error_code=None))
    assert len(row.state_json[PRIVATE_COACH_AUDIT_KEY]["events"]) == 2
    assert "private-original-marker" not in json.dumps(row.terminal_projection_json)
    assert PRIVATE_COACH_AUDIT_KEY not in json.dumps(row.terminal_projection_json)
    row.state_json["responses_exchange"] = {"response_id": "resp-1", "tool_trace": []}
    previous = _trusted_cursor_previous_response(row, {"response_id": "resp-1", "locale": "nl"},
        user_id=7, conversation_id="conv-1", locale="nl")
    assert previous is not None
    assert "private-original-marker" not in json.dumps(previous)
    assert PRIVATE_COACH_AUDIT_KEY not in json.dumps(previous)


def test_ordinary_read_terminal_does_not_create_private_answer_audit():
    repo, row = repository_and_row()
    asyncio.run(repo.materialize_terminal(run_id=row.run_id, status="completed", mode="READ",
        response={"content": "Ordinary owner answer."}, error_code=None))
    assert PRIVATE_COACH_AUDIT_KEY not in row.state_json
    assert row.terminal_projection_json is not None


@pytest.mark.parametrize("message_days,trace_days", [(7, 30), (30, 7)])
def test_private_audit_retention_uses_shorter_existing_policy(monkeypatch, message_days, trace_days):
    from datetime import timedelta
    from backend.services import finn_v2_run_service
    now = datetime(2026, 12, 22, 12, tzinfo=timezone.utc)

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return now

    monkeypatch.setattr(finn_v2_run_service, "datetime", FrozenDatetime)
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(rowcount=0,all=lambda:[])))
    service = finn_v2_run_service.FinnV2RunService.__new__(finn_v2_run_service.FinnV2RunService)
    service.session = session
    service.runs = SimpleNamespace(redact_quality_metadata_older_than=AsyncMock(return_value=0),
        redact_messages_older_than=AsyncMock(return_value=0),
        delete_traces_older_than=AsyncMock(return_value=0))
    service.tools = SimpleNamespace(apply_retention=AsyncMock(return_value={}))
    result = asyncio.run(service.apply_retention(message_days=message_days, trace_days=trace_days))
    audit_calls = [c for c in session.execute.call_args_list if "_private_coach_audit" in str(c.args[0])]
    assert len(audit_calls) == 1
    assert audit_calls[0].args[1]["cutoff"] == now - timedelta(days=min(message_days, trace_days))
    assert result["private_coach_audits_redacted"] == 0
