"""Synthetic contract checks; these tests never read protected QA material."""

from __future__ import annotations

import json
import importlib.util
import asyncio
import os
from pathlib import Path
import subprocess
import sys

import pytest
from cryptography.fernet import Fernet

from backend.scripts.read_coach_canary_evidence import (
    EncryptedReadEvidence,
    ReadCoachEvidenceError,
    manifest_contract,
    public_effect_result,
    sanitized_case_result,
)


ROOT = Path(__file__).resolve().parents[4]


def test_read_tool_names_are_one_side_effect_free_product_contract():
    from backend.domain.finn_v2_read_tool_names import READ_TOOL_NAMES
    from backend.services.finn_v2_data_only_read import READ_TOOL_NAMES as product_names
    from backend.scripts import read_coach_canary_evidence as evidence_module

    assert product_names is READ_TOOL_NAMES
    assert evidence_module.READ_TOOL_NAMES is READ_TOOL_NAMES
    assert len(READ_TOOL_NAMES) == 17
    probe = subprocess.run(
        [sys.executable, "-c", "import sys; from backend.domain.finn_v2_read_tool_names "
         "import READ_TOOL_NAMES; from backend.scripts.read_coach_canary_evidence "
         "import EncryptedReadEvidence; assert len(READ_TOOL_NAMES)==17; "
         "assert 'pydantic' not in sys.modules"],
        cwd=ROOT, env={**os.environ, "PYTHONPATH": str(ROOT / "backend/fomoofficer-backend")},
        capture_output=True, timeout=10,
    )
    assert probe.returncode == 0


def _terminal(answer: str = "De bron vermeldt een opgeslagen waarde.") -> dict:
    return {
        "run_id": "run-1", "conversation_id": "conversation-1",
        "status": "completed", "mode": "READ",
        "response": {"content": answer, "mode": "READ", "verifier_status": "not_run",
                     "response_source": "v2_runtime",
                     "proposal_id": None, "confirmation_required": False,
                     "reasoning_provenance": {"reasoning_source": "production_qa_read_canary",
                                              "read_coach_qa_canary": True}},
        "runtime_trace": {"initial_operation_id": None, "final_operation_id": None,
                          "terminal_status": "completed", "final_mode": "READ"},
    }


def _admission() -> dict:
    return {"version": 1, "run_id": "run-1", "conversation_id": "conversation-1",
            "user_id": 71, "route_source": "production_qa_read_canary"}


def _trace() -> list[dict]:
    return [{"name": "get_owner_resource_by_id", "status": "completed",
             "result": {"status": "completed", "data": {"bot_id": 9,
                                                     "owner_user_id": 71,
                                                     "budget_total_eur": 100}}}]


def test_manifest_is_bounded_read_only_and_key_remains_private(tmp_path):
    key = Fernet.generate_key()
    manifest = tmp_path / "qa-manifest.json"
    manifest.write_text(json.dumps({"public_profile_marker": "read_coach_canary_v1",
                                    "evidence_key": key.decode(),
                                    "cases": [{"case_id": "one", "message": "Lees mijn bot.",
                                               "fixture_action": "read_only",
                                               "conversation_key": "thread"}]}))
    loaded_key, cases = manifest_contract(manifest)
    assert loaded_key == key
    assert cases[0]["message"] == "Lees mijn bot."
    for changed in ({"fixture_action": "safe_execution"}, {"message": "x", "owner_user_id": 71},
                    {"expected_terminal_statuses": ["completed", "confirmed"]}):
        payload = json.loads(manifest.read_text())
        payload["cases"][0].update(changed)
        manifest.write_text(json.dumps(payload))
        with pytest.raises(ReadCoachEvidenceError, match="qa_read_manifest_invalid"):
            manifest_contract(manifest)
    assert key.decode() not in (ROOT / ".github/workflows/finn-production-qa.yml").read_text()


def test_encrypted_evidence_roundtrip_private_permissions_and_no_plaintext(tmp_path):
    key = Fernet.generate_key()
    output = tmp_path / "evidence.enc"
    writer = EncryptedReadEvidence(path=output, key=key, owner_id=71)
    phases = []
    summary = writer.append(read_admission=_admission(), case_id="one", terminal=_terminal(),
                            sse_terminal=_terminal(), tool_trace=_trace(),
                            phase_probe=phases.append)
    writer.close()
    assert phases == ["evidence_guard", "privacy", "encode", "encrypt", "write"]
    assert summary["evidence_status"] == "encrypted"
    assert summary["tool_count"] == 1
    assert "answer" not in summary
    assert "answer_sha256" not in summary and "trace_sha256" not in summary
    assert output.stat().st_mode & 0o777 == 0o600
    encrypted = output.read_bytes()
    assert b"De bron vermeldt" not in encrypted
    assert b"budget_total_eur" not in encrypted
    recovered = json.loads(Fernet(key).decrypt(encrypted.strip()))
    assert recovered["answer"] == _terminal()["response"]["content"]
    assert recovered["tool_trace"][0]["result"]["data"]["budget_total_eur"] == 100
    assert "owner_user_id" not in recovered["tool_trace"][0]["result"]["data"]
    with pytest.raises(FileExistsError):
        EncryptedReadEvidence(path=output, key=key, owner_id=71)


def test_evidence_encode_failure_has_fixed_stage_and_no_ciphertext(tmp_path, monkeypatch):
    from backend.scripts import read_coach_canary_evidence as evidence_module

    writer = EncryptedReadEvidence(path=tmp_path / "evidence.enc",
                                   key=Fernet.generate_key(), owner_id=71)
    phases = []
    real_dumps = json.dumps
    calls = 0

    def failing_encode(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise ValueError("synthetic-private-encoding-detail")
        return real_dumps(*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(evidence_module.json, "dumps", failing_encode)
        with pytest.raises(ValueError):
            writer.append(read_admission=_admission(), case_id="one", terminal=_terminal(),
                          sse_terminal=_terminal(), tool_trace=_trace(),
                          phase_probe=phases.append)
    writer.close()
    assert phases == ["evidence_guard", "privacy", "encode"]
    assert (tmp_path / "evidence.enc").read_bytes() == b""


@pytest.mark.parametrize("terminal,trace,code", [
    (_terminal("QA owner 71 heeft een bot."), _trace(), "qa_read_evidence_privacy"),
    (_terminal("mail@example.com"), _trace(), "qa_read_evidence_privacy"),
    (_terminal(), [{"name": "get_owner_resource_by_id", "status": "completed",
                    "result": {"note": "owner 71"}}],
     "qa_read_evidence_privacy"),
    ({**_terminal(), "response": {**_terminal()["response"],
                                  "reasoning_provenance": {"reasoning_source": "model"}}},
     _trace(), "qa_read_evidence_route_unverified"),
    ({**_terminal(), "response": {**_terminal()["response"],
                                  "verifier_status": "passed"}},
     _trace(), "qa_read_evidence_route_unverified"),
    ({**_terminal(), "runtime_trace": {**_terminal()["runtime_trace"],
                                      "initial_operation_id": "create_order"}},
     _trace(), "qa_read_evidence_action_boundary"),
    (_terminal(), [{"name": "create_order", "status": "completed"}],
     "qa_read_evidence_action_boundary"),
])
def test_privacy_source_route_and_action_fail_closed(tmp_path, terminal, trace, code):
    writer = EncryptedReadEvidence(path=tmp_path / "evidence.enc",
                                   key=Fernet.generate_key(), owner_id=71)
    with pytest.raises(ReadCoachEvidenceError, match=code):
        writer.append(read_admission=_admission(), case_id="one", terminal=terminal,
                      sse_terminal=terminal, tool_trace=trace)
    writer.close()
    assert (tmp_path / "evidence.enc").read_bytes() == b""


def test_full_answer_transport_mismatch_withholds_evidence(tmp_path):
    writer = EncryptedReadEvidence(path=tmp_path / "evidence.enc",
                                   key=Fernet.generate_key(), owner_id=71)
    with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_transport_mismatch"):
        writer.append(read_admission=_admission(), case_id="one", terminal=_terminal(),
                      sse_terminal=_terminal("Ander antwoord"), tool_trace=_trace())
    writer.close()
    assert (tmp_path / "evidence.enc").read_bytes() == b""


def test_source_free_clarification_is_encrypted_and_marked_unproved(tmp_path):
    key = Fernet.generate_key()
    writer = EncryptedReadEvidence(path=tmp_path / "evidence.enc", key=key, owner_id=71)
    terminal = _terminal("Welke bron bedoel je?")
    terminal["status"] = "clarification_required"
    terminal["mode"] = terminal["response"]["mode"] = "CLARIFICATION"
    terminal["runtime_trace"].update(terminal_status="clarification_required",
                                     final_mode="CLARIFICATION")
    summary = writer.append(read_admission=_admission(), case_id="one", terminal=terminal,
                            sse_terminal=terminal, tool_trace=[])
    writer.close()
    assert summary["source_status"] == "no_completed_read"
    assert summary["tool_count"] == 0
    decrypted = json.loads(Fernet(key).decrypt((tmp_path / "evidence.enc").read_bytes().strip()))
    assert decrypted["answer"] == "Welke bron bedoel je?"
    assert decrypted["source_status"] == "no_completed_read"
    assert decrypted["tool_trace"] == []


def test_build_identity_literal_is_not_exported(tmp_path):
    writer = EncryptedReadEvidence(path=tmp_path / "evidence.enc",
                                   key=Fernet.generate_key(), owner_id=71,
                                   protected_ids=(82,))
    with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_privacy"):
        writer.append(read_admission=_admission(), case_id="one", terminal=_terminal("Gebruiker 82"),
                      sse_terminal=_terminal("Gebruiker 82"), tool_trace=_trace())
    writer.close()
    assert (tmp_path / "evidence.enc").read_bytes() == b""


def test_public_case_checkpoint_excludes_ids_targets_and_plaintext():
    row = {"case_id": "one", "case_status": "completed",
           "run_id": "protected-run", "conversation_id": "protected-conversation",
           "terminal": {"status": "completed", "response": {"content": "private answer"},
                        "runtime_trace": {"canonical_target": "private-bot"}},
           "read_evidence": {"ciphertext_sha256": "a" * 64, "tool_count": 1,
                             "source_status": "completed_read",
                             "evidence_status": "encrypted", "answer_sha256": "guessable",
                             "answer_origin": "private-origin"}}
    public = sanitized_case_result(row)
    assert public["case_id"] == "one"
    assert public["terminal_status"] == "completed"
    assert sanitized_case_result(public)["terminal_status"] == "completed"
    assert public["read_evidence"] == {"ciphertext_sha256": "a" * 64,
                                       "tool_count": 1, "source_status": "completed_read",
                                       "evidence_status": "encrypted"}
    assert all(value not in json.dumps(public) for value in (
        "protected-run", "protected-conversation", "private answer", "private-bot", "guessable",
        "private-origin"))


def test_read_route_predicate_is_fixed_and_publicly_bounded(tmp_path):
    writer = EncryptedReadEvidence(path=tmp_path / "evidence.enc",
                                   key=Fernet.generate_key(), owner_id=71)
    with pytest.raises(ReadCoachEvidenceError) as caught:
        writer.append(case_id="one", terminal=_terminal(),
                      sse_terminal=_terminal(), tool_trace=[], read_admission=None)
    writer.close()
    assert caught.value.code == "qa_read_evidence_route_unverified"
    assert caught.value.predicate == "admission"
    public = sanitized_case_result({"case_id": "one", "case_status": "completed",
                                    "terminal_status": "completed",
                                    "read_route_predicate": caught.value.predicate,
                                    "private_value": "not-exported"})
    assert public["read_route_predicate"] == "admission"
    assert "not-exported" not in json.dumps(public)


def test_public_effect_result_does_not_export_owner_state_fingerprints():
    before = {"sha256": "a" * 64, "row_count": 9}
    assert public_effect_result(before, dict(before), 66) == {
        "unchanged": True, "table_count": 66,
    }
    assert public_effect_result(before, {"sha256": "b" * 64, "row_count": 9}, 66) == {
        "unchanged": False, "table_count": 66,
    }


def test_owner_effect_fingerprint_covers_all_declared_tables_and_changes(monkeypatch):
    script = ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py"
    spec = importlib.util.spec_from_file_location("qa_runner_effect_test", script)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    from backend.infrastructure import database

    states = {table: {"value": 0} for table in module._READ_CANARY_EFFECT_TABLES}
    optional_states = {table: {"value": 0} for table in module._READ_CANARY_OPTIONAL_REPORT_TABLES}
    present_optional = set()
    visited = []

    class Result:
        def __init__(self, value):
            self.value = value

        def scalars(self):
            return self

        def all(self):
            return self.value

        def scalar_one_or_none(self):
            return self.value

    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def execute(self, statement, params=None):
            query = str(statement)
            if query.startswith("SET TRANSACTION"):
                return Result(None)
            if query.startswith("SELECT to_regclass"):
                assert params["table_name"] in {
                    f"public.{table}" for table in module._READ_CANARY_OPTIONAL_REPORT_TABLES
                }
                return Result(params["table_name"] if params["table_name"].split(".")[-1]
                              in present_optional else None)
            assert params == {"owner": 71}
            if "FROM users" in query:
                return Result({"qa_fixture": "finn_production_qa_v1"})
            for table in (*states, *optional_states):
                if f"FROM {table} AS t" in query:
                    visited.append(table)
                    return Result([(states | optional_states)[table]])
            raise AssertionError(query)

        async def rollback(self):
            return None

    monkeypatch.setattr(database, "async_session_factory", lambda: Session())
    monkeypatch.setenv("FINN_QA_USER_ID", "71")
    first = asyncio.run(module._read_canary_owner_effect_snapshot())
    assert set(visited) == set(module._READ_CANARY_EFFECT_TABLES)
    assert first["row_count"] == len(states)
    states["bot_ledger"] = {"value": 1}
    second = asyncio.run(module._read_canary_owner_effect_snapshot())
    assert second["sha256"] != first["sha256"]
    present_optional.add("weekly_reports")
    third = asyncio.run(module._read_canary_owner_effect_snapshot())
    assert third["sha256"] != second["sha256"]
    assert third["row_count"] == second["row_count"] + 1


def test_effect_snapshot_includes_owner_learning_review_and_action_state():
    script = (ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py")
    source = script.read_text()
    for table in ("finn_memory_candidates", "finn_memory_items", "finn_advice_decisions",
                  "finn_advice_trade_links", "finn_coach_feed_items", "finn_trade_review_lessons",
                  "finn_trade_review_messages", "finn_trade_review_screenshots",
                  "finn_weekly_trade_reflections", "paper_cash_transfers", "bot_ledger",
                  "finn_v2_confirmations", "finn_v2_executions", "exchange_keys"):
        assert f'"{table}"' in source


def test_owned_early_denial_without_exchange_preserves_empty_trace(monkeypatch):
    script = ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py"
    spec = importlib.util.spec_from_file_location("qa_runner_no_trace_test", script)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    from backend.infrastructure import database

    state = {}

    class Result:
        def one_or_none(self):
            exchange = state.get("responses_exchange")
            state_type = "null" if state.get("__json_root_null__") else "object"
            if exchange is None and "responses_exchange" not in state:
                return (state_type, None, None, None)
            exchange_type = ("object" if isinstance(exchange, dict) else "null"
                             if exchange is None else "string"
                             if isinstance(exchange, str) else "array"
                             if isinstance(exchange, list) else "number")
            trace = exchange.get("tool_trace") if isinstance(exchange, dict) else None
            trace_type = ("array" if isinstance(trace, list) else "null"
                          if isinstance(exchange, dict) and "tool_trace" in exchange else None)
            return (state_type, exchange_type, trace_type, trace)

    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def execute(self, statement, params):
            assert "finn_v2_conversations" in str(statement)
            assert "state_json #> '{responses_exchange,tool_trace}'" in str(statement)
            assert "SELECT c.state_json" not in str(statement)
            assert params == {"run_id": "run-1", "conversation_id": "conversation-1",
                              "owner_id": 71}
            return Result()

        async def rollback(self):
            return None

    monkeypatch.setattr(database, "async_session_factory", lambda: Session())
    monkeypatch.setenv("FINN_QA_USER_ID", "71")
    assert asyncio.run(module._owned_read_trace("run-1", "conversation-1")) == []
    state["responses_exchange"] = {}
    assert asyncio.run(module._owned_read_trace("run-1", "conversation-1")) == []
    state["responses_exchange"] = {"tool_trace": "malformed"}
    with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_source_unavailable"):
        asyncio.run(module._owned_read_trace("run-1", "conversation-1"))
    state["responses_exchange"] = None
    assert asyncio.run(module._owned_read_trace("run-1", "conversation-1")) == []
    state["responses_exchange"] = "malformed"
    with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_source_unavailable"):
        asyncio.run(module._owned_read_trace("run-1", "conversation-1"))
    state.clear()
    state["__json_root_null__"] = True
    with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_source_unavailable"):
        asyncio.run(module._owned_read_trace("run-1", "conversation-1"))


def test_owned_read_admission_requires_matching_terminal_and_identity(monkeypatch):
    script = ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py"
    spec = importlib.util.spec_from_file_location("qa_runner_admission_test", script)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    from backend.infrastructure import database

    values = {"admission": _admission(), "run_status": "completed",
              "contract_status": "completed"}

    class Result:
        def one_or_none(self):
            if values.get("missing_row"):
                return None
            return (values["admission"], values["run_status"],
                    values["contract_status"], values.get("initial_operation_id"),
                    values.get("final_operation_id"))

    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def execute(self, statement, params):
            sql = str(statement)
            assert "finn_v2_conversations" in sql
            assert "c.conversation_id = r.conversation_id" in sql
            assert "read_route_admission" in sql
            assert params == {"run_id": "run-1", "conversation_id": "conversation-1",
                              "owner_id": 71}
            return Result()

        async def rollback(self):
            return None

    monkeypatch.setattr(database, "async_session_factory", lambda: Session())
    monkeypatch.setenv("FINN_QA_USER_ID", "71")
    assert asyncio.run(module._owned_read_admission(
        "run-1", "conversation-1", "completed")) == _admission()
    for changed in ({"admission": None}, {"run_status": "failed"},
                    {"contract_status": "unavailable"},
                    {"initial_operation_id": "create_order"},
                    {"final_operation_id": "create_order"},
                    {"admission": {**_admission(), "user_id": 72}},
                    {"missing_row": True}):
        values.update({"admission": _admission(), "run_status": "completed",
                       "contract_status": "completed", "missing_row": False,
                       "initial_operation_id": None, "final_operation_id": None})
        values.update(changed)
        with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_route_unverified"):
            asyncio.run(module._owned_read_admission(
                "run-1", "conversation-1", "completed"))


def test_owned_trace_decoder_value_error_is_typed_source_unavailable(monkeypatch):
    script = ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py"
    spec = importlib.util.spec_from_file_location("qa_runner_trace_decode_test", script)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    from backend.infrastructure import database

    class Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def execute(self, statement, params):
            assert "state_json #> '{responses_exchange,tool_trace}'" in str(statement)
            assert "SELECT c.state_json" not in str(statement)
            assert params["owner_id"] == 71
            raise ValueError("synthetic-private-numeric-decoder-detail")

    monkeypatch.setattr(database, "async_session_factory", lambda: Session())
    monkeypatch.setenv("FINN_QA_USER_ID", "71")
    with pytest.raises(ReadCoachEvidenceError, match="qa_read_evidence_source_unavailable"):
        asyncio.run(module._owned_read_trace("run-1", "conversation-1"))


def test_profile_is_opt_in_and_workflow_transfers_only_ciphertext():
    workflow = (ROOT / ".github/workflows/finn-production-qa.yml").read_text()
    wrapper = (ROOT / "ops/qa/run_finn_production_qa.sh").read_text()
    assert "read_coach_canary" in workflow and "read_coach_canary" in wrapper
    assert 'remote_evidence="${remote_report%.json}.enc"' in workflow
    assert 'if [ "$QA_PROFILE" = read_coach_canary ]; then' in workflow
    assert 'test -s "qa-artifacts/${evidence_name}"' in workflow
    no_resume_guard = 'if [[ $(printf \'%q\' "$qa_profile") = read_coach_canary || $(printf \'%q\' "$qa_profile") = profile_strategy_repair_journey ]]; then'
    assert no_resume_guard in workflow
    one_shot_launch, boundary, _ = workflow.split(no_resume_guard, 1)[1].partition("\n          else\n")
    assert boundary and "--matrix-deadline-seconds 4800" in one_shot_launch
    assert "--resume" not in one_shot_launch
    assert '--matrix-deadline-seconds 4800 --resume >"$state_dir/runner.log"' in workflow


def test_optional_terminal_callback_receives_untruncated_answer_before_public_projection(monkeypatch):
    script = ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py"
    spec = importlib.util.spec_from_file_location("qa_runner_evidence_test", script)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    seen = []

    def request(**kwargs):
        if kwargs.get("method") == "POST":
            return 200, {"run_id": "run-1", "conversation_id": "conversation-1",
                         "status": "created"}, 1.0, None
        return 200, {"run_id": "run-1", "conversation_id": "conversation-1",
                     **_terminal()}, 1.0, None

    monkeypatch.setattr(module, "request_json", request)
    monkeypatch.setattr(module, "request_sse_terminal", lambda **_kwargs: (
        {"run_id": "run-1", "conversation_id": "conversation-1", **_terminal()}, None))

    def callback(case, terminal, sse, run_id, conversation_id):
        seen.append((terminal["response"]["content"], sse["response"]["content"],
                     run_id, conversation_id))
        return {"ciphertext_sha256": "a" * 64, "tool_count": 1}

    result = module.run_cases(
        base_url="https://fomoofficer.com", token="synthetic", terminal_evidence=callback,
        cases=[{"case_id": "one", "message": "Lees de bron.",
                "expected_terminal_statuses": ["completed"]}],
    )
    assert seen == [(_terminal()["response"]["content"],) * 2
                    + ("run-1", "conversation-1")]
    assert result[0]["read_evidence"] == {"ciphertext_sha256": "a" * 64, "tool_count": 1}
    assert "content" not in result[0]["terminal"]["response"]
