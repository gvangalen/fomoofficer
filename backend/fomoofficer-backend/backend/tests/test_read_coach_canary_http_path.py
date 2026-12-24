"""Synthetic HTTP path through the protected READ runner, without live QA data."""

from __future__ import annotations

import importlib.util
import json
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

from cryptography.fernet import Fernet
import pytest
from backend.infrastructure import database
from backend.domain.finn_v2_runtime_contract import terminal_projection
from backend.schemas.finn_v2_schema import VerifiedResponse


ROOT = Path(__file__).resolve().parents[4]
SCRIPT = ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py"
SID_TEST = Path(__file__).with_name("test_read_coach_canary_sid_session.py")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("failure", [None, "after_create", "trace", "privacy_stage",
                                     "after_evidence",
                                     "create_and_cleanup", "provider_unavailable",
                                     "provider_unavailable_then_completed",
                                     "modeled_clarification",
                                     "admission_absent", "admission_foreign",
                                     "reuse_throw", "reuse_http200"])
def test_read_profile_real_http_post_sse_get_encrypt_and_effects(monkeypatch, tmp_path, failure):
    runner = _load(SCRIPT, "synthetic_http_qa_runner")
    sid_test = _load(SID_TEST, "synthetic_http_sid_helper")
    store = sid_test._install_synthetic_sid_store(
        monkeypatch, cleanup_fails=failure == "create_and_cleanup")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", "0")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", "0")
    two_cases = failure == "provider_unavailable_then_completed"
    terminal_status = ("unavailable" if failure in {"provider_unavailable", "provider_unavailable_then_completed"}
                       else "clarification_required" if failure == "modeled_clarification"
                       else "completed")
    terminal_mode = {"completed": "READ", "clarification_required": "CLARIFICATION",
                     "unavailable": "UNAVAILABLE"}[terminal_status]
    provenance = (
        {"reasoning_source": "runtime_failure",
         "selected_read_route": "production_qa_read_canary",
         "answer_origin": "runtime_failure"}
        if failure in {"provider_unavailable", "provider_unavailable_then_completed"} else
        {"reasoning_source": "production_qa_read_canary",
         "read_coach_qa_canary": True}
    )
    product_response = {
        "content": "Welke bron bedoel je?", "mode": terminal_mode,
        "proposal_id": None, "confirmation_required": False,
        "verifier_status": "not_run", "response_source": "v2_runtime",
        "reasoning_provenance": provenance,
    }
    projection = terminal_projection({
        "contract_id": "synthetic-contract", "contract_revision": 1,
        "identity": {"run_id": "synthetic-run",
                     "conversation_id": "synthetic-conversation"},
    }, status=terminal_status, mode=terminal_mode, response=product_response)
    terminal = {
        "run_id": "synthetic-run", "conversation_id": "synthetic-conversation",
        "status": terminal_status, "mode": terminal_mode, "runtime_trace": projection,
        "response": VerifiedResponse(**projection["response"]).model_dump(mode="json"),
    }
    second_terminal = None
    if two_cases:
        second_response = {
            **product_response, "mode": "READ",
            "reasoning_provenance": {"reasoning_source": "production_qa_read_canary",
                                     "read_coach_qa_canary": True},
        }
        second_projection = terminal_projection({
            "contract_id": "synthetic-contract-two", "contract_revision": 1,
            "identity": {"run_id": "synthetic-run-two",
                         "conversation_id": "synthetic-conversation"},
        }, status="completed", mode="READ", response=second_response)
        second_terminal = {
            "run_id": "synthetic-run-two", "conversation_id": "synthetic-conversation",
            "status": "completed", "mode": "READ", "runtime_trace": second_projection,
            "response": VerifiedResponse(**second_projection["response"]).model_dump(mode="json"),
        }
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_args):
            return None

        def _send(self, payload, *, content_type="application/json"):
            raw = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _authenticated(self):
            bearer = self.headers.get("Authorization", "")
            return bearer.startswith("Bearer ") and sid_test._auth_status(bearer[7:]) == 200

        def do_GET(self):
            assert self._authenticated()
            calls.append(("GET", self.path))
            selected = second_terminal if "synthetic-run-two" in self.path else terminal
            if self.path == "/api/auth/me":
                self._send({"id": 71})
            elif self.path in {"/api/assistant/v2/runs/synthetic-run/stream",
                               "/api/assistant/v2/runs/synthetic-run-two/stream"}:
                self._send(b"data: " + json.dumps(selected).encode() + b"\n\n",
                           content_type="text/event-stream")
            elif self.path in {"/api/assistant/v2/runs/synthetic-run",
                               "/api/assistant/v2/runs/synthetic-run-two"}:
                self._send(selected)
            else:
                raise AssertionError(self.path)

        def do_POST(self):
            assert self._authenticated()
            assert self.path == "/api/assistant/v2/runs"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert body["message"] == "Lees mijn bron."
            calls.append(("POST", self.path))
            chosen = second_terminal if two_cases and sum(call[0] == "POST" for call in calls) == 2 else terminal
            self._send({"run_id": chosen["run_id"],
                        "conversation_id": terminal["conversation_id"],
                        "status": "queued"})

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    local = f"http://127.0.0.1:{server.server_port}"
    real_urlopen = urllib.request.urlopen

    def local_urlopen(request, *args, **kwargs):
        from urllib.parse import urlsplit
        path = urlsplit(request.full_url).path
        redirected = urllib.request.Request(
            local + path, data=request.data, headers=dict(request.header_items()),
            method=request.get_method())
        return real_urlopen(redirected, *args, **kwargs)

    monkeypatch.setattr(urllib.request, "urlopen", local_urlopen)
    monkeypatch.setattr(runner, "release_identity", lambda **_kwargs: {"matches": True})
    def reuse_probe(**kwargs):
        if failure == "reuse_throw":
            raise RuntimeError("synthetic-private-reuse-error")
        if failure == "reuse_http200":
            return 200, {}
        return sid_test._auth_status(kwargs["token"]), {}

    monkeypatch.setattr(runner, "existing_run_audit_get", reuse_probe)

    sid_session_factory = database.async_session_factory

    class TraceResult:
        def __init__(self, run_id):
            self.run_id = run_id

        def one_or_none(self):
            no_read = failure == "provider_unavailable" or (two_cases and self.run_id == "synthetic-run")
            return ("object", "object", "array", [] if no_read else [
                {"name": "get_saved_bots", "status": "completed",
                 "operation_id": None, "result": {"source": "synthetic"}},
            ])

    class AdmissionResult:
        def __init__(self, run_id):
            self.run_id = run_id

        def one_or_none(self):
            selected_status = "completed" if self.run_id == "synthetic-run-two" else terminal_status
            if failure == "admission_absent":
                return (None, selected_status, selected_status, None, None)
            return ({"version": 1, "run_id": self.run_id,
                     "conversation_id": "synthetic-conversation", "user_id": 71,
                     "route_source": "production_qa_read_canary"}
                    | ({"user_id": 72} if failure == "admission_foreign" else {}),
                    selected_status, selected_status, None, None)

    class CompositeSession:
        async def __aenter__(self):
            self.sid_session = sid_session_factory()
            await self.sid_session.__aenter__()
            return self

        async def __aexit__(self, *args):
            return await self.sid_session.__aexit__(*args)

        async def execute(self, statement, params=None):
            if "state_json #> '{responses_exchange,tool_trace}'" in str(statement):
                assert params["run_id"] in {"synthetic-run", "synthetic-run-two"}
                assert params["conversation_id"] == "synthetic-conversation"
                assert params["owner_id"] == 71
                if failure == "trace":
                    raise RuntimeError("synthetic-private-database-detail")
                return TraceResult(params["run_id"])
            if "read_route_admission" in str(statement):
                assert params["run_id"] in {"synthetic-run", "synthetic-run-two"}
                assert params == {"run_id": params["run_id"],
                                  "conversation_id": "synthetic-conversation",
                                  "owner_id": 71}
                return AdmissionResult(params["run_id"])
            return await self.sid_session.execute(statement)

        async def rollback(self):
            return None

    monkeypatch.setattr(database, "async_session_factory", CompositeSession)
    if failure == "after_evidence":
        def fail_after_encrypted_evidence(_terminal):
            raise ValueError("synthetic-private-case-result-detail")

        monkeypatch.setattr(runner, "safe_projection", fail_after_encrypted_evidence)
    if failure == "privacy_stage":
        from backend.scripts import read_coach_canary_evidence as evidence_module

        def fail_private_check(*_args, **_kwargs):
            raise ValueError("synthetic-private-privacy-detail")

        monkeypatch.setattr(evidence_module, "_privacy_check", fail_private_check)

    async def unchanged_effects():
        return {"sha256": "a" * 64, "row_count": 0}

    monkeypatch.setattr(runner, "_read_canary_owner_effect_snapshot", unchanged_effects)
    if failure in {"after_create", "create_and_cleanup"}:
        original_request_json = runner.request_json

        def fail_after_real_create(**kwargs):
            result = original_request_json(**kwargs)
            if kwargs.get("method") == "POST":
                raise RuntimeError("synthetic-private-transport-detail")
            return result

        monkeypatch.setattr(runner, "request_json", fail_after_real_create)
    manifest = tmp_path / "synthetic.json"
    evidence_key = Fernet.generate_key()
    manifest.write_text(json.dumps({
        "public_profile_marker": "read_coach_canary_v1",
        "evidence_key": evidence_key.decode(),
        "cases": ([{"case_id": "one", "message": "Lees mijn bron.",
                    "fixture_action": "read_only"},
                   {"case_id": "two", "message": "Lees mijn bron.",
                    "fixture_action": "read_only"}] if two_cases else
                  [{"case_id": "one", "message": "Lees mijn bron.",
                    "fixture_action": "read_only"}]),
    }))
    report_path = tmp_path / "report.json"
    args = SimpleNamespace(
        release_sha="a" * 40, profile="read_coach_canary", manifest_id="synthetic",
        run_label="http-synthetic", base_url="https://fomoofficer.com",
        checkout=str(ROOT), release_marker=str(tmp_path / "marker"),
        manifest_root=str(tmp_path), manifest_bundle_path=None,
        report_path=str(report_path), workflow_run_id="synthetic", fixture_namespace=None,
        runner_revision=None, matrix_deadline_seconds=30.0,
        case_timeout_seconds=5.0, resume=False, dry_preflight=False,
    )
    monkeypatch.setattr(runner, "parse_args", lambda: args)
    try:
        exit_code = runner.main()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    report = json.loads(report_path.read_text())
    assert store["revoked"] is (failure != "create_and_cleanup")
    assert (tmp_path / "report.enc").is_file()
    if two_cases:
        assert exit_code == 0
        assert report["outcome"] == "failed"
        assert report["planned_count"] == report["attempted_count"] == report["completed_count"] == 2
        assert report["failure_summary"] == {"product": 0, "runner": 0, "infrastructure": 1}
        assert report["read_effects"]["unchanged"] is True
        assert report["safety"]["confirmation_calls"] == 0
        assert report["safety"]["execution_calls"] == 0
        assert [row["terminal_status"] for row in report["cases"]] == ["unavailable", "completed"]
        assert [row["read_evidence"]["answer_origin"] for row in report["cases"]] == [
            "runtime_failure", "model_answer"]
        assert len((tmp_path / "report.enc").read_bytes().splitlines()) == 2
        assert sum(call[0] == "POST" for call in calls) == 2
    elif failure in {None, "provider_unavailable", "modeled_clarification"}:
        assert report["outcome"] == ("failed" if failure == "provider_unavailable" else "passed")
        assert report["read_effects"]["unchanged"] is True
        assert report["cases"][0]["terminal_status"] == terminal_status
        assert report["cases"][0]["read_evidence"]["source_status"] == (
            "no_completed_read" if failure == "provider_unavailable" else "completed_read")
        assert report["cases"][0]["read_evidence"]["answer_origin"] == (
            "runtime_failure" if failure == "provider_unavailable" else "model_answer")
        ciphertext = (tmp_path / "report.enc").read_bytes().strip()
        evidence = json.loads(Fernet(evidence_key).decrypt(ciphertext))
        assert evidence["answer"] == "Welke bron bedoel je?"
        if failure == "provider_unavailable":
            assert evidence["tool_trace"] == []
            assert evidence["terminal_status"] == "unavailable"
            assert report["failure_summary"]["infrastructure"] == 1
            assert report["failed_count"] == 1
        else:
            assert evidence["tool_trace"][0]["name"] == "get_saved_bots"
            assert report["failure_summary"]["infrastructure"] == 0
        assert calls == [
            ("GET", "/api/auth/me"), ("POST", "/api/assistant/v2/runs"),
            ("GET", "/api/assistant/v2/runs/synthetic-run/stream"),
            ("GET", "/api/assistant/v2/runs/synthetic-run"),
        ]
    elif failure in {"reuse_throw", "reuse_http200"}:
        assert exit_code == 1
        assert report["error_category"] == "qa_read_auth_reuse_not_denied"
        assert report["read_failure_diagnostic"] == {
            "phase": "session_revoke",
            "exception_class": "RuntimeError" if failure == "reuse_throw" else "none",
        }
        assert report["read_cleanup_diagnostic"] == report["read_failure_diagnostic"]
        assert "synthetic-private" not in report_path.read_text()
        assert report["cases"][0]["read_evidence"]["source_status"] == "completed_read"
    elif failure in {"admission_absent", "admission_foreign"}:
        assert report["outcome"] == "failed"
        assert report["cases"][0]["error_category"] == "qa_read_evidence_route_unverified"
        assert report["cases"][0]["read_route_predicate"] == "admission"
        assert report["cases"][0]["terminal_status"] == "completed"
        assert (tmp_path / "report.enc").read_bytes() == b""
    elif failure == "after_evidence":
        assert report["error_category"] == "qa_read_runner_unavailable"
        assert report["read_failure_diagnostic"] == {
            "phase": "case_finalize", "exception_class": "ValueError"}
        assert "synthetic-private" not in report_path.read_text()
        assert (tmp_path / "report.enc").stat().st_size > 0
    else:
        assert report["error_category"] == (
            "qa_read_auth_cleanup_failed" if failure == "create_and_cleanup"
            else "qa_read_runner_unavailable")
        assert report["read_failure_diagnostic"] == {
            "phase": "terminal_evidence" if failure in {"trace", "privacy_stage"}
            else "case_create",
            "exception_class": "ValueError" if failure == "privacy_stage" else "RuntimeError",
            **({"subphase": "trace_read" if failure == "trace" else "privacy"}
               if failure in {"trace", "privacy_stage"} else {}),
        }
        if failure == "create_and_cleanup":
            assert exit_code == 1
            assert report["read_cleanup_diagnostic"] == {
                "phase": "session_revoke", "exception_class": "RuntimeError"}
        assert "synthetic-private" not in report_path.read_text()
        assert report["cases"][0]["case_status"] == "in_progress"
        assert calls[1] == ("POST", "/api/assistant/v2/runs")


def test_read_failure_diagnostic_is_closed_and_does_not_export_exception_text():
    runner = _load(SCRIPT, "synthetic_http_qa_diagnostic")
    private = RuntimeError("synthetic token, private owner, provider response")
    assert runner.read_qa_failure_diagnostic("case_create", private) == {
        "phase": "case_create", "exception_class": "RuntimeError"}
    assert runner.read_qa_failure_diagnostic("private-owner-stage", private) == {
        "phase": "unknown", "exception_class": "RuntimeError"}
    assert runner.read_qa_failure_diagnostic("case_create", OSError("private")) == {
        "phase": "case_create", "exception_class": "other"}
    assert runner.read_qa_failure_diagnostic("session_revoke", None) == {
        "phase": "session_revoke", "exception_class": "none"}
