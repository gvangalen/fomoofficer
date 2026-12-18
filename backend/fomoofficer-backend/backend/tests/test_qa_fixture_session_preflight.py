"""Synthetic, in-process guards for the protected QA read session."""

import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import jwt
import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/run_finn_production_qa.py"


def runner():
    spec = importlib.util.spec_from_file_location("qa_session_runner_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


class SyntheticDb:
    def __init__(self):
        self.owner = dict(role="user", is_active=True,
                          email_verified_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
                          ai_preferences={"qa_fixture": "finn_production_qa_v1"},
                          has_keys=False, has_live_bots=False)
        self.events = []
        self.own_run = "finn-v2-run-own"
        self.other_run_exists = True
        self.revoke_rows = 1

    def __call__(self):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def execute(self, statement, params):
        sql = str(statement)
        if "FROM users WHERE id=:owner FOR UPDATE" in sql:
            self.events.append("owner_guard")
            return SimpleNamespace(mappings=lambda: SimpleNamespace(
                one_or_none=lambda: self.owner))
        if "SELECT r.id FROM finn_v2_runs" in sql:
            self.events.append("own_read_run")
            return SimpleNamespace(scalar_one_or_none=lambda: self.own_run)
        if "SELECT EXISTS(SELECT 1 FROM finn_v2_runs" in sql:
            self.events.append("foreign_run")
            return SimpleNamespace(scalar_one=lambda: self.other_run_exists)
        if "INSERT INTO auth_refresh_sessions" in sql:
            self.events.append("session_insert")
            return SimpleNamespace(rowcount=1)
        if "UPDATE auth_refresh_sessions SET revoked_at" in sql:
            self.events.append("session_revoke")
            return SimpleNamespace(rowcount=self.revoke_rows)
        raise AssertionError("Unexpected database query")

    def commit(self):
        self.events.append("commit")


@pytest.fixture
def synthetic_session(monkeypatch):
    from backend.infrastructure import database
    from backend.utils import auth_utils

    db = SyntheticDb()
    monkeypatch.setattr(database, "SessionLocal", db)
    monkeypatch.setattr(auth_utils, "SECRET_KEY", "qa-test-secret-with-at-least-thirty-two-characters")
    monkeypatch.setenv("FINN_QA_USER_ID", "42")
    return db


def test_auth_only_creates_real_five_minute_sid_access_jwt_without_existing_runs(synthetic_session):
    module = runner()
    with module._qa_read_auth_session() as (token, own_run):
        claims = jwt.decode(token, "qa-test-secret-with-at-least-thirty-two-characters",
                            algorithms=["HS256"])
        assert own_run is None
        assert claims["sub"] == "42" and claims["role"] == "user"
        assert claims["type"] == "access"
        assert claims["sid"].startswith("qa-read-audit-")
        assert 299 <= claims["exp"] - claims["iat"] <= 301
        assert synthetic_session.events == ["owner_guard", "session_insert", "commit"]
    assert synthetic_session.events[-2:] == ["session_revoke", "commit"]
    assert "own_read_run" not in synthetic_session.events
    assert "foreign_run" not in synthetic_session.events


@pytest.mark.parametrize("change", [
    {"role": "admin"}, {"is_active": False}, {"email_verified_at": None},
    {"ai_preferences": {}}, {"ai_preferences": {"qa_fixture": "other"}},
    {"has_keys": True}, {"has_live_bots": True},
])
def test_owner_guard_rejects_non_fixture_before_session_insert(synthetic_session, change):
    synthetic_session.owner = {**synthetic_session.owner, **change}
    with pytest.raises(RuntimeError, match="existing_run_audit_fixture_unsafe"):
        with runner()._qa_read_auth_session():
            pytest.fail("Unsafe owner was admitted")
    assert synthetic_session.events == ["owner_guard"]


@pytest.mark.parametrize("binding", [None, "", "0", "-1", "user42"])
def test_missing_or_invalid_binding_never_reads_owner_or_mints_session(
    synthetic_session, monkeypatch, binding,
):
    if binding is None:
        monkeypatch.delenv("FINN_QA_USER_ID")
    else:
        monkeypatch.setenv("FINN_QA_USER_ID", binding)
    with pytest.raises(RuntimeError, match="existing_run_audit_fixture_unsafe"):
        with runner()._qa_read_auth_session():
            pytest.fail("Invalid binding was admitted")
    assert synthetic_session.events == []


@pytest.mark.parametrize("own,foreign,expected", [
    (None, True, "existing_run_audit_read_run_missing"),
    ("finn-v2-run-own", False, "existing_run_audit_other_run_missing"),
])
def test_existing_run_wrapper_retains_read_and_foreign_run_prerequisites(
    synthetic_session, own, foreign, expected,
):
    synthetic_session.own_run = own
    synthetic_session.other_run_exists = foreign
    with pytest.raises(RuntimeError, match=expected):
        with runner().existing_run_audit_session("finn-v2-run-other"):
            pytest.fail("Invalid audit prerequisite was admitted")
    assert "session_insert" not in synthetic_session.events


def test_existing_run_wrapper_returns_only_owner_read_id_and_revokes(synthetic_session):
    with runner().existing_run_audit_session("finn-v2-run-other") as (token, own):
        assert own == "finn-v2-run-own" and token
    assert synthetic_session.events.index("own_read_run") < synthetic_session.events.index("foreign_run")
    assert synthetic_session.events.index("foreign_run") < synthetic_session.events.index("session_insert")
    assert synthetic_session.events[-2:] == ["session_revoke", "commit"]


def test_exception_inside_session_revokes_and_failed_revoke_is_fail_closed(synthetic_session):
    with pytest.raises(ValueError, match="probe failed"):
        with runner()._qa_read_auth_session():
            raise ValueError("probe failed")
    assert synthetic_session.events[-2:] == ["session_revoke", "commit"]

    synthetic_session.events.clear()
    synthetic_session.revoke_rows = 0
    with pytest.raises(RuntimeError, match="existing_run_audit_cleanup_failed"):
        with runner()._qa_read_auth_session():
            pass
    assert synthetic_session.events[-1] == "session_revoke"


@pytest.mark.parametrize("revoked_status", [200, 599])
def test_post_revocation_non_401_fails_without_exposing_token_or_owner_payload(
    synthetic_session, monkeypatch, revoked_status,
):
    module = runner()
    seen = []
    monkeypatch.setattr(module, "request_json", lambda **kw: (
        seen.append((kw["url"], kw["token"])) or
        (200, {"email": "fixture-private@example.test", "id": 42}, 4.0, None)))
    monkeypatch.setattr(module, "existing_run_audit_get", lambda **kw: (
        seen.append((kw["url"], kw["token"])) or (revoked_status, {})))
    result = module.fixture_session_auth_preflight(base_url="https://fomoofficer.com")
    assert result["passed"] is False
    assert result["revoked_session_http_status"] == revoked_status
    assert result["error_category"] == "auth_session_revocation_not_observed"
    assert result["business_fixture_writes"] == 0
    assert seen[0][1] == seen[1][1]
    assert synthetic_session.events[-2:] == ["session_revoke", "commit"]
    serialized = json.dumps(result)
    assert seen[0][1] not in serialized
    assert "fixture-private@example.test" not in serialized
    assert '"id": 42' not in serialized


def test_successful_revocation_requires_401_and_preflight_error_still_revokes(
    synthetic_session, monkeypatch,
):
    module = runner()
    monkeypatch.setattr(module, "request_json", lambda **_kw: (200, {"id": 42}, 3.0, None))
    monkeypatch.setattr(module, "existing_run_audit_get", lambda **_kw: (401, {}))
    assert module.fixture_session_auth_preflight(base_url="https://fomoofficer.com")["passed"]
    assert synthetic_session.events[-2:] == ["session_revoke", "commit"]

    synthetic_session.events.clear()
    monkeypatch.setattr(module, "authenticated_preflight", lambda **_kw: (_ for _ in ()).throw(
        RuntimeError("network probe failed")))
    with pytest.raises(RuntimeError, match="network probe failed"):
        module.fixture_session_auth_preflight(base_url="https://fomoofficer.com")
    assert synthetic_session.events[-2:] == ["session_revoke", "commit"]


def test_main_auth_profile_uses_session_preflight_and_never_legacy_issuer(
    monkeypatch, tmp_path,
):
    module = runner()
    args = SimpleNamespace(base_url="https://fomoofficer.com", profile="auth_preflight",
        release_sha="a" * 40, run_label="auth-session-test", runner_revision=None,
        report_path=str(tmp_path / "report.json"), workflow_run_id="synthetic",
        manifest_id="none", manifest_bundle_path=None, fixture_namespace=None,
        checkout=str(tmp_path), release_marker=str(tmp_path / "marker"),
        dry_preflight=False)
    calls = []
    monkeypatch.setattr(module, "parse_args", lambda: args)
    monkeypatch.setattr(module, "release_identity", lambda **_kw: {"matches": True})
    monkeypatch.setattr(module, "fixture_session_auth_preflight", lambda **kw: (
        calls.append(("session", kw["base_url"])) or
        {"passed": True, "fixture_authenticated": True,
         "revoked_session_http_status": 401}))
    monkeypatch.setattr(module, "issue_fixture_token", lambda **_kw: pytest.fail(
        "Stateless fixture issuer called by auth-only profile"))
    monkeypatch.setattr(module, "write_report_atomic", lambda _path, report: (
        calls.append(("report", json.loads(json.dumps(report))))))
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", "0")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", "0")
    assert module.main() == 0
    assert calls[0] == ("session", "https://fomoofficer.com")
    report = calls[1][1]
    assert report["outcome"] == "passed" and report["qa_status"] == "COMPLETED"
    assert report["auth_preflight"]["revoked_session_http_status"] == 401
    assert "token" not in json.dumps(report).lower()


@pytest.mark.parametrize("manifest,actions,execution", [
    ("private-manifest", "0", "0"), ("none", "1", "0"),
    ("none", "0", "1"),
])
def test_main_auth_profile_rejects_manifest_or_action_permissions_before_session(
    monkeypatch, tmp_path, manifest, actions, execution,
):
    module = runner()
    args = SimpleNamespace(base_url="https://fomoofficer.com", profile="auth_preflight",
        release_sha="b" * 40, run_label="auth-scope-test", runner_revision=None,
        report_path=str(tmp_path / "report.json"), workflow_run_id="synthetic",
        manifest_id=manifest, manifest_bundle_path=None, fixture_namespace=None,
        checkout=str(tmp_path), release_marker=str(tmp_path / "marker"),
        dry_preflight=False)
    monkeypatch.setattr(module, "parse_args", lambda: args)
    monkeypatch.setattr(module, "release_identity", lambda **_kw: {"matches": True})
    monkeypatch.setattr(module, "fixture_session_auth_preflight", lambda **_kw: pytest.fail(
        "Scope-invalid auth profile created a session"))
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", actions)
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", execution)
    saved = []
    monkeypatch.setattr(module, "write_report_atomic", lambda _path, report: saved.append(report))
    assert module.main() == 1
    assert saved and saved[-1]["outcome"] != "passed"


def test_auth_preflight_error_category_never_repeats_private_exception_text():
    module = runner()
    private = "private user42 token-do-not-report"
    assert module.profile_error_category("auth_preflight", ValueError(private)) == (
        "auth_preflight_unavailable")
    for safe in ("auth_preflight_scope_invalid", "existing_run_audit_fixture_unsafe",
                 "existing_run_audit_cleanup_failed"):
        assert module.profile_error_category("auth_preflight", ValueError(safe)) == safe
    assert private not in module.profile_error_category("auth_preflight", ValueError(private))
