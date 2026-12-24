"""Synthetic owner-bound admission through the real repository and terminal model."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import MethodType, SimpleNamespace

import pytest
from cryptography.fernet import Fernet

from backend.domain.finn_v2_runtime_contract import new_runtime_contract_state
from backend.domain.finn_v2_read_route_contract import (
    read_admission_matches, read_terminal_route_predicate,
)
from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import (
    FinnV2RuntimeContractRepository, RuntimeContractConflictError,
)
from backend.schemas.finn_v2_schema import VerifiedResponse
from backend.scripts.read_coach_canary_evidence import (
    EncryptedReadEvidence, ReadCoachEvidenceError,
)
from backend.services.finn_v2_run_service import FinnV2RunService


def _repository():
    run = SimpleNamespace(id="synthetic-run", conversation_id="synthetic-conversation",
                          trace_id="synthetic-trace", user_id=71,
                          message="Lees mijn eigen gegevens.")
    row = SimpleNamespace(run_id=run.id, conversation_id=run.conversation_id,
                          trace_id=run.trace_id, user_id=run.user_id,
                          contract_id="synthetic-contract", contract_version="v1",
                          revision=0, created_at=datetime.now(timezone.utc),
                          state_json=new_runtime_contract_state(
                              run=run, contract_id="synthetic-contract"),
                          terminal_projection_json=None)
    # Keep the actual domain transition and repository methods; only storage
    # I/O is replaced by one synthetic row.
    row.contract_version = row.state_json["contract_version"]
    repo = FinnV2RuntimeContractRepository.__new__(FinnV2RuntimeContractRepository)

    async def required(_self, _run_id):
        assert _run_id == row.run_id
        return row

    async def write(_self, *, row, state):
        row.revision += 1
        state["contract_revision"] = row.revision
        row.state_json = state
        return row

    async def flush(_self, **_kwargs):
        return None

    repo._required_for_update = MethodType(required, repo)
    repo._write_revision = MethodType(write, repo)
    repo._flush_with_rollback = MethodType(flush, repo)
    return repo, row


@pytest.mark.parametrize("changed", [
    {"run_id": None}, {"conversation_id": None}, {"user_id": True},
    {"user_id": 0}, {"version": True}, {"route_source": []},
    {"route_source": "unknown"}, {"unexpected": "client_marker"},
])
def test_admission_rejects_malformed_or_client_supplied_shape(changed):
    admission = {"version": 1, "run_id": "synthetic-run",
                 "conversation_id": "synthetic-conversation", "user_id": 71,
                 "route_source": "production_qa_read_canary", **changed}
    assert read_admission_matches(admission, run_id="synthetic-run",
                                  conversation_id="synthetic-conversation",
                                  user_id=71) is False
    assert read_admission_matches(admission, run_id=None,
                                  conversation_id="synthetic-conversation",
                                  user_id=71) is False


def _placeholder():
    service = FinnV2RunService.__new__(FinnV2RunService)
    return service._terminal_placeholder_response(
        interaction_mode="UNAVAILABLE", terminal_status="unavailable",
        orchestrator={}, verifier={}, reasoning={}, delivery_envelope={},
    )


def _envelope(row):
    projection = row.terminal_projection_json
    return {"run_id": row.run_id, "conversation_id": row.conversation_id,
            "status": projection["terminal_status"], "mode": projection["final_mode"],
            "runtime_trace": projection,
            "response": VerifiedResponse(**projection["response"]).model_dump(mode="json")}


@pytest.mark.parametrize("change,expected", [
    ({"status": "unknown"}, "status_mode"),
    ({"mode": "CLARIFICATION"}, "status_mode"),
    ({"verifier_status": "passed"}, "verifier"),
    ({"reasoning_source": "model"}, "provenance"),
])
def test_terminal_route_contract_rejects_noncanonical_predicate(change, expected):
    admission = {"version": 1, "run_id": "synthetic-run",
                 "conversation_id": "synthetic-conversation", "user_id": 71,
                 "route_source": "production_qa_read_canary"}
    terminal = {"run_id": "synthetic-run", "conversation_id": "synthetic-conversation",
                "status": "completed", "mode": "READ",
                "runtime_trace": {"terminal_status": "completed", "final_mode": "READ"},
                "response": {"mode": "READ", "response_source": "v2_runtime",
                             "verifier_status": "not_run",
                             "reasoning_provenance": {
                                 "reasoning_source": "production_qa_read_canary",
                                 "read_coach_qa_canary": True}}}
    for key, value in change.items():
        if key in {"verifier_status", "reasoning_source"}:
            target = (terminal["response"]["reasoning_provenance"]
                      if key == "reasoning_source" else terminal["response"])
            target[key] = value
        else:
            terminal[key] = value
    assert read_terminal_route_predicate(terminal, admission, user_id=71) == expected


def test_admitted_provider_failure_keeps_route_but_never_claims_model_answer():
    repo, row = _repository()
    asyncio.run(repo.record_read_route_admission(
        run_id=row.run_id, user_id=71, conversation_id=row.conversation_id,
        route_source="production_qa_read_canary"))
    asyncio.run(repo.materialize_terminal(
        run_id=row.run_id, status="unavailable", mode="UNAVAILABLE",
        response=_placeholder(), error_code="data_only_read_provider_failed"))
    terminal = _envelope(row)
    assert terminal["response"]["reasoning_provenance"] == {
        "reasoning_source": "runtime_failure",
        "selected_read_route": "production_qa_read_canary",
        "answer_origin": "runtime_failure",
    }
    assert terminal["response"]["verifier_status"] == "not_run"
    assert terminal["mode"] == "UNAVAILABLE"
    with TemporaryDirectory() as directory:
        writer = EncryptedReadEvidence(path=Path(directory) / "e.enc",
                                       key=Fernet.generate_key(), owner_id=71)
        summary = writer.append(case_id="synthetic", terminal=terminal,
                                sse_terminal=terminal, tool_trace=[],
                                read_admission=row.state_json["read_route_admission"])
        writer.close()
    assert summary["source_status"] == "no_completed_read"
    assert summary["evidence_status"] == "encrypted"


def test_no_admission_or_foreign_or_action_can_never_create_read_route_proof():
    repo, row = _repository()
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(repo.record_read_route_admission(
            run_id=row.run_id, user_id=72, conversation_id=row.conversation_id,
            route_source="production_qa_read_canary"))
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(repo.record_read_route_admission(
            run_id=row.run_id, user_id=71, conversation_id="foreign-conversation",
            route_source="production_qa_read_canary"))
    row.state_json["initial_operation_id"] = "create_order"
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(repo.record_read_route_admission(
            run_id=row.run_id, user_id=71, conversation_id=row.conversation_id,
            route_source="production_qa_read_canary"))
    row.state_json["initial_operation_id"] = None
    row.state_json["terminal_status"] = "unavailable"
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(repo.record_read_route_admission(
            run_id=row.run_id, user_id=71, conversation_id=row.conversation_id,
            route_source="production_qa_read_canary"))
    row.state_json["terminal_status"] = "pending"
    asyncio.run(repo.materialize_terminal(
        run_id=row.run_id, status="unavailable", mode="UNAVAILABLE",
        response=_placeholder(), error_code="synthetic_failure"))
    assert row.terminal_projection_json["response"]["reasoning_provenance"] == {}
    terminal = _envelope(row)
    with TemporaryDirectory() as directory:
        writer = EncryptedReadEvidence(path=Path(directory) / "e.enc",
                                       key=Fernet.generate_key(), owner_id=71)
        with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_route_unverified"):
            writer.append(case_id="synthetic", terminal=terminal,
                          sse_terminal=terminal, tool_trace=[], read_admission=None)
        writer.close()
