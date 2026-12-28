"""Synthetic ordinary SID lifecycle for the protected READ QA runner."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from cryptography.fernet import Fernet
from fastapi import HTTPException
import pytest

from backend.infrastructure import database
from backend.utils import auth_utils


ROOT = Path(__file__).resolve().parents[4]
SCRIPT = ROOT / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py"


def _runner():
    spec = importlib.util.spec_from_file_location("qa_sid_runner_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def _install_synthetic_sid_store(monkeypatch, *, cleanup_fails=False):
    store = {"sid": None, "expires_at": None, "revoked": False, "inserts": 0}

    class SyncResult:
        def __init__(self, value=None, rowcount=0):
            self.value = value
            self.rowcount = rowcount

        def mappings(self):
            return self

        def one_or_none(self):
            return self.value

    class SyncSession:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return None

        def execute(self, statement, params):
            sql = str(statement)
            assert params["owner"] == 71
            if "FROM users WHERE id=:owner FOR UPDATE" in sql:
                return SyncResult({"role": "user", "is_active": True,
                                   "email_verified_at": datetime.now(timezone.utc),
                                   "ai_preferences": {"qa_fixture": "finn_production_qa_v1"},
                                   "has_keys": False, "has_live_bots": False})
            if "INSERT INTO auth_refresh_sessions" in sql:
                store.update(sid=params["sid"], expires_at=params["expires"],
                             revoked=False, inserts=store["inserts"] + 1)
                return SyncResult(rowcount=1)
            if "UPDATE auth_refresh_sessions" in sql:
                if cleanup_fails:
                    return SyncResult(rowcount=0)
                assert params["sid"] == store["sid"]
                store["revoked"] = True
                return SyncResult(rowcount=1)
            raise AssertionError(sql)

        def commit(self):
            return None

    class AsyncResult:
        def __init__(self, *, owner_matches=True):
            self.owner_matches = owner_matches

        def scalar_one_or_none(self):
            return (store["sid"] if self.owner_matches and store["sid"] and not store["revoked"]
                    and store["expires_at"] > datetime.now(timezone.utc).replace(tzinfo=None)
                    else None)

    class AsyncSession:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def execute(self, statement):
            # Evaluate the real validator's owner and SID predicates rather
            # than returning 200 for every syntactically valid JWT.
            params = statement.compile().params
            assert "jti_1" in params and "user_id_1" in params
            if params["jti_1"] != store["sid"] or params["user_id_1"] != 71:
                return AsyncResult(owner_matches=False)
            return AsyncResult()

    monkeypatch.setattr(database, "SessionLocal", lambda: SyncSession())
    monkeypatch.setattr(database, "async_session_factory", lambda: AsyncSession())
    monkeypatch.setattr(auth_utils, "SECRET_KEY", "synthetic-read-qa-sid-secret-only")
    monkeypatch.setenv("FINN_QA_USER_ID", "71")
    return store


def _auth_status(token: str) -> int:
    try:
        payload = auth_utils.decode_token(token)
        asyncio.run(auth_utils._validate_access_session(payload))
    except (ValueError, HTTPException):
        return 401
    return 200


@pytest.mark.parametrize("failure", [None, "privacy", "transport", "cleanup"])
def test_read_profile_uses_one_real_sid_validator_across_matrix_and_revokes(
    monkeypatch, tmp_path, failure,
):
    module = _runner()
    store = _install_synthetic_sid_store(monkeypatch, cleanup_fails=failure == "cleanup")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", "0")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", "0")
    manifest = tmp_path / "synthetic.json"
    manifest.write_text(json.dumps({
        "public_profile_marker": "read_coach_canary_v1",
        "evidence_key": Fernet.generate_key().decode(),
        "cases": [{"case_id": "one", "message": "Lees mijn bron.",
                   "fixture_action": "read_only"}],
    }))
    report_path = tmp_path / "report.json"
    args = SimpleNamespace(
        release_sha="a" * 40, profile="read_coach_canary", manifest_id="synthetic",
        run_label="sid-test", base_url="https://fomoofficer.com", checkout=str(ROOT),
        release_marker=str(tmp_path / "release-marker"), manifest_root=str(tmp_path),
        manifest_bundle_path=None, report_path=str(report_path), workflow_run_id="synthetic",
        fixture_namespace=None, runner_revision=None, matrix_deadline_seconds=30.0,
        case_timeout_seconds=5.0, resume=False, dry_preflight=False,
    )
    monkeypatch.setattr(module, "parse_args", lambda: args)
    monkeypatch.setattr(module, "release_identity", lambda **_kwargs: {"matches": True})
    monkeypatch.setattr(module, "issue_fixture_token", lambda **_kwargs: pytest.fail(
        "READ profile must not mint a stateless token"))
    monkeypatch.setattr(module, "fixture_session_auth_preflight", lambda **_kwargs: pytest.fail(
        "READ profile must not revoke a separate preflight session"))
    async def empty_trace(_run_id, _conversation_id):
        return []
    async def admitted(_run_id, _conversation_id, _status):
        return {"version": 1, "run_id": "run-1",
                "conversation_id": "conversation-1", "user_id": 71,
                "route_source": "production_qa_read_canary"}
    async def stable_effects():
        return {"sha256": "a" * 64, "row_count": 0}
    monkeypatch.setattr(module, "_owned_read_trace", empty_trace)
    monkeypatch.setattr(module, "_owned_read_admission", admitted)
    monkeypatch.setattr(module, "_read_canary_owner_effect_snapshot", stable_effects)
    captured = {}

    def request_json(**kwargs):
        if kwargs["url"].endswith("/api/auth/me"):
            return _auth_status(kwargs["token"]), {}, 1.0, None
        raise AssertionError(kwargs["url"])

    def negative_get(**kwargs):
        assert kwargs["negative"] is True
        return _auth_status(kwargs["token"]), {}

    def run_cases(**kwargs):
        captured["token"] = kwargs["token"]
        assert _auth_status(kwargs["token"]) == 200
        assert store["inserts"] == 1 and store["revoked"] is False
        if failure == "privacy":
            raise module.ReadCoachEvidenceError("qa_read_evidence_privacy")
        if failure == "transport":
            raise RuntimeError("synthetic transport failure")
        terminal = {
            "run_id": "run-1", "conversation_id": "conversation-1", "status": "completed",
            "mode": "READ",
            "response": {"content": "Welke bron bedoel je?", "mode": "READ",
                         "response_source": "v2_runtime",
                         "verifier_status": "not_run", "proposal_id": None,
                         "confirmation_required": False,
                         "reasoning_provenance": {"reasoning_source": "production_qa_read_canary",
                                                  "read_coach_qa_canary": True}},
            "runtime_trace": {"terminal_status": "completed", "final_mode": "READ"},
        }
        evidence = kwargs["terminal_evidence"](
            {"case_id": "one"}, terminal, terminal, "run-1", "conversation-1")
        return [{"case_id": "one", "case_status": "completed", "terminal": terminal,
                 "polling_sse_equal": True, "read_evidence": evidence,
                 "fixture_action": {"mode": "read_only"}}]

    monkeypatch.setattr(module, "request_json", request_json)
    monkeypatch.setattr(module, "existing_run_audit_get", negative_get)
    monkeypatch.setattr(module, "run_cases", run_cases)
    code = module.main()
    report = json.loads(report_path.read_text())
    assert store["inserts"] == 1
    assert captured.get("token") is not None
    assert auth_utils.decode_token(captured["token"])["sid"] == store["sid"]
    assert store["expires_at"] == datetime.fromtimestamp(
        auth_utils.decode_token(captured["token"])["exp"], timezone.utc
    ).replace(tzinfo=None)
    if failure == "cleanup":
        assert code == 1
        assert report["error_category"] == "qa_read_auth_cleanup_failed"
        assert report["outcome"] == "failed"
    else:
        assert store["revoked"] is True
        assert _auth_status(captured["token"]) == 401
        assert report["qa_owner_preflight"]["revoked_session_http_status"] == 401
        assert report["qa_owner_preflight"]["auth_session_revoked"] is True
        if failure == "privacy":
            assert report["error_category"] == "qa_read_evidence_privacy"
        elif failure == "transport":
            assert report["error_category"] == "qa_read_runner_unavailable"
        else:
            assert report["outcome"] == "passed"


def test_read_sid_expiry_and_missing_sid_are_rejected_by_real_validator(monkeypatch):
    module = _runner()
    store = _install_synthetic_sid_store(monkeypatch)
    with module._qa_read_auth_session(ttl_minutes=5) as (token, _):
        payload = auth_utils.decode_token(token)
        assert _auth_status(token) == 200
        with pytest.raises(HTTPException) as missing:
            asyncio.run(auth_utils._validate_access_session({**payload, "sid": None}))
        assert missing.value.status_code == 401
        with pytest.raises(HTTPException) as wrong_owner:
            asyncio.run(auth_utils._validate_access_session({**payload, "sub": "72"}))
        assert wrong_owner.value.status_code == 401
        store["expires_at"] = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(seconds=1)
        assert _auth_status(token) == 401
    assert store["revoked"] is True


@pytest.mark.parametrize("failure", [None, "preflight", "probe", "cleanup"])
def test_profile_strategy_qa_uses_one_bound_sid_and_revokes_after_probe(
        monkeypatch, tmp_path, failure):
    from backend.scripts import probe_protected_profile_strategy_repair as probe

    module = _runner()
    store = _install_synthetic_sid_store(monkeypatch, cleanup_fails=failure == "cleanup")
    monkeypatch.setenv("FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR", "1")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", "1")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", "1")
    report_path = tmp_path / "report.json"
    args = SimpleNamespace(
        release_sha="a" * 40, profile="profile_strategy_repair_journey",
        manifest_id="none", run_label="sid-profile-test",
        base_url="https://fomoofficer.com", checkout=str(ROOT),
        release_marker=str(tmp_path / "release-marker"), manifest_root=str(tmp_path),
        manifest_bundle_path=None, report_path=str(report_path),
        workflow_run_id="123456-1", fixture_namespace="qa-synthetic",
        runner_revision=None, matrix_deadline_seconds=30.0,
        case_timeout_seconds=5.0, resume=False, dry_preflight=False,
    )
    monkeypatch.setattr(module, "parse_args", lambda: args)
    monkeypatch.setattr(module, "release_identity", lambda **_kwargs: {"matches": True})
    monkeypatch.setattr(module, "issue_fixture_token", lambda **_kwargs: pytest.fail(
        "profile journey must not mint a SID-less legacy token"))
    seen = {}

    def request_json(**kwargs):
        assert kwargs["url"].endswith("/api/auth/me")
        seen["token"] = kwargs["token"]
        return (401 if failure == "preflight" else _auth_status(kwargs["token"])), {}, 1.0, None

    def negative_get(**kwargs):
        assert kwargs["negative"] is True
        return _auth_status(kwargs["token"]), {}

    def run_repair(*_args):
        assert failure != "preflight", "an unauthenticated fixture cannot enter the probe"
        assert _auth_status(seen["token"]) == 200
        if failure == "probe":
            raise RuntimeError("repair_pending_slot_failed")
        return {"result": "PASS", "live_calls": 0,
                "fixture_executions": 2, "fixture_confirmations": 2}

    monkeypatch.setattr(module, "request_json", request_json)
    monkeypatch.setattr(module, "existing_run_audit_get", negative_get)
    monkeypatch.setattr(probe, "run", run_repair)
    module.main()
    report = json.loads(report_path.read_text())
    assert store["inserts"] == 1
    assert auth_utils.decode_token(seen["token"])["sid"] == store["sid"]
    assert (store["expires_at"] - datetime.now(timezone.utc).replace(tzinfo=None)
            >= timedelta(seconds=probe.JOURNEY_TIMEOUT_SECONDS + 550))
    assert report["qa_owner_preflight"]["auth_sessions_created"] == 1
    if failure == "cleanup":
        assert store["revoked"] is False
        assert report["error_category"] == "qa_read_auth_cleanup_failed"
        assert report["outcome"] == "failed" and report["qa_status"] == "INCOMPLETE"
    else:
        assert store["revoked"] is True
        assert _auth_status(seen["token"]) == 401
        assert report["qa_owner_preflight"]["auth_session_revoked"] is True
        assert report["qa_owner_preflight"]["revoked_session_http_status"] == 401
        if failure == "preflight":
            assert report["auth_preflight"]["fixture_authenticated"] is False
            assert report["outcome"] == "failed"
        else:
            assert report["outcome"] == ("incomplete" if failure == "probe" else "passed")


@pytest.mark.parametrize("deadline", [math.nan, math.inf, -1.0, 0.0, 4800.1])
def test_read_profile_rejects_unbounded_deadline_before_auth(monkeypatch, deadline):
    module = _runner()
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", "0")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", "0")
    monkeypatch.setattr(module, "parse_args", lambda: SimpleNamespace(
        profile="read_coach_canary", base_url="https://fomoofficer.com", resume=False,
        matrix_deadline_seconds=deadline,
    ))
    monkeypatch.setattr(module, "_qa_read_auth_session", lambda **_kwargs: pytest.fail(
        "no authentication session may be created for an unbounded deadline"))
    with pytest.raises(SystemExit, match="qa_read_canary_deadline_invalid"):
        module.main()
