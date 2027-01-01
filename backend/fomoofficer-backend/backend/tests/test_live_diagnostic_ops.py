"""Synthetic Operations boundaries; no production identity, network or lease."""
import base64
from datetime import datetime, timezone
import importlib.util
import os
from pathlib import Path
import stat
import subprocess

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]


def module(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


config = module("diagnostic_config_test", "ops/deploy/live_diagnostic_config.py")
exporter = module("diagnostic_export_test", "ops/qa/export_live_diagnostic.py")
NOW = datetime(2026, 12, 24, 12, tzinfo=timezone.utc)
@pytest.fixture(autouse=True)
def synthetic_grant(monkeypatch):
    import hashlib
    monkeypatch.setattr(config, "RECIPIENT_SHA256", hashlib.sha256(bytes(range(32))).hexdigest())
    monkeypatch.setattr(config, "resolve_verified_target", lambda env: "789")


VALID = {"LIVE_DIAGNOSTIC_REQUEST": "1", "APP_ENV": "production",
         "READ_COACH_QA_CANARY_REQUEST": "0", "TRADAMIND_BUILD_COMMIT_SHA": "a" * 40,
         "LIVE_DIAGNOSTIC_QA_PUBLIC_KEY": base64.b64encode(bytes(range(32))).decode(),
         "FINN_QA_USER_ID": "123", "FINN_BUILD_SMOKE_USER_ID": "456"}


def test_default_off_needs_no_private_identity_and_clears_stale_grant():
    result = config.build_settings({"FINN_LIVE_DIAGNOSTIC_ENABLED": "1"}, NOW)
    assert result == dict(zip(config.KEYS, ("0", "", "", "", "3", "")))


def test_activation_has_fixed_one_hour_expiry_and_private_exclusions():
    result = config.build_settings(VALID, NOW)
    assert result[config.KEYS[0]] == "1"
    assert result[config.KEYS[2]] == "2026-12-24T13:00:00Z"
    assert result[config.KEYS[3]] == "123,456"


@pytest.mark.parametrize("changed", [
    {"LIVE_DIAGNOSTIC_REQUEST": "yes"}, {"APP_ENV": "staging"},
    {"READ_COACH_QA_CANARY_REQUEST": "1"}, {"TRADAMIND_BUILD_COMMIT_SHA": "bad"},
    {"LIVE_DIAGNOSTIC_QA_PUBLIC_KEY": "'$(id)"},
    {"LIVE_DIAGNOSTIC_QA_PUBLIC_KEY": base64.b64encode(bytes(32)).decode()},
    {"FINN_QA_USER_ID": ""}, {"FINN_QA_USER_ID": "0"},
    {"FINN_QA_USER_ID": "123,789"}, {"FINN_QA_USER_ID": "2147483648"},
    {"FINN_BUILD_SMOKE_USER_ID": "123"}, {"FINN_BUILD_SMOKE_USER_ID": ""},
])
def test_invalid_or_overlapping_activation_fails_closed(changed):
    with pytest.raises(ValueError):
        config.build_settings({**VALID, **changed}, NOW)


def test_private_metadata_roundtrip_mode_and_default_off_replacement(tmp_path):
    path = tmp_path / ".live_diagnostic_metadata.env"
    settings = config.build_settings(VALID, NOW)
    config.write_settings(path, settings)
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert exporter.load_metadata(path) == settings
    config.write_settings(path, config.build_settings({}, NOW))
    assert exporter.load_metadata(path)[config.KEYS[0]] == "0"
    assert not list(tmp_path.glob("*.tmp.*"))


def test_metadata_symlink_or_extra_shell_command_rejected(tmp_path):
    target = tmp_path / "target"
    target.write_text("untouched")
    path = tmp_path / ".live_diagnostic_metadata.env"
    path.symlink_to(target)
    with pytest.raises(ValueError):
        config.write_settings(path, config.build_settings({}, NOW))
    with pytest.raises(OSError):
        exporter.load_metadata(path)
    assert target.read_text() == "untouched"
    path.unlink()
    path.write_text("export SOMETHING='$(touch bad)'\n")
    path.chmod(0o600)
    with pytest.raises(ValueError):
        exporter.load_metadata(path)
    assert not (tmp_path / "bad").exists()


def test_metadata_wide_permissions_rejected(tmp_path):
    path = tmp_path / ".live_diagnostic_metadata.env"
    config.write_settings(path, config.build_settings({}, NOW))
    path.chmod(0o644)
    with pytest.raises(ValueError):
        exporter.load_metadata(path)


def test_binder_does_not_log_private_identifiers(tmp_path):
    (tmp_path / "ops/deploy").mkdir(parents=True)
    for name in ("live_diagnostic_config.py", "bind_live_diagnostic.sh"):
        (tmp_path / "ops/deploy" / name).write_bytes((ROOT / "ops/deploy" / name).read_bytes())
    run = subprocess.run(["bash", "-c", "source ops/deploy/bind_live_diagnostic.sh"],
                         cwd=tmp_path, env={"PATH": os.environ["PATH"], **VALID},
                         capture_output=True, text=True)
    assert run.returncode != 0
    assert "123" not in run.stdout + run.stderr
    assert "456" not in run.stdout + run.stderr
    assert VALID["LIVE_DIAGNOSTIC_QA_PUBLIC_KEY"] not in run.stdout + run.stderr


def test_export_workflow_has_no_login_or_model_action_and_exact_main_guard():
    raw = (ROOT / ".github/workflows/cfo-live-diagnostic-export.yml").read_text()
    workflow = yaml.load(raw, Loader=yaml.BaseLoader)
    assert set(workflow["on"]) == {"workflow_dispatch"}
    assert "github.actor == github.repository_owner" in raw
    assert "verify_manual_release.py" in raw
    assert "StrictHostKeyChecking=yes" in raw
    assert "LAST_GOOD_COMMIT" in raw
    assert "retention-days: 1" in raw
    assert "run_finn_production_qa" not in raw
    assert "git reset" not in raw and "git checkout" not in raw
    assert "--lease-ref" in raw and "--recipient-fingerprint" in raw


def test_deploy_orders_binding_before_private_owner_is_consumed_and_rollback_clears():
    deploy = (ROOT / "ops/deploy/deploy_env.sh").read_text()
    assert deploy.index("git reset --hard") < deploy.index("source ./ops/deploy/bind_live_diagnostic.sh")
    assert deploy.index("source ./ops/deploy/bind_live_diagnostic.sh") < deploy.index("source ./ops/deploy/bind_read_coach_qa_canary.sh")
    rollback = (ROOT / "ops/deploy/rollback_env.sh").read_text()
    assert "export FINN_LIVE_DIAGNOSTIC_ENABLED=0" in rollback
    assert 'export FINN_LIVE_DIAGNOSTIC_EXCLUDED_OWNER_IDS=""' in rollback
    assert ".live_diagnostic_metadata.env" in rollback


@pytest.mark.parametrize("bound", ["0", "123", "456", "-1", "3,4", "2147483648"])
def test_activation_refuses_missing_or_reserved_subject(monkeypatch, bound):
    monkeypatch.setattr(config, "resolve_verified_target", lambda env: bound)
    with pytest.raises(ValueError):
        config.build_settings(VALID, NOW)


def test_lookup_uses_read_only_exact_verified_subject(monkeypatch):
    import sys
    from unittest.mock import MagicMock
    pg = MagicMock()
    monkeypatch.setitem(sys.modules, "psycopg2", pg)
    cur = pg.connect.return_value.cursor.return_value.__enter__.return_value
    cur.fetchall.return_value = [(85,)]
    env = dict(DB_HOST="synthetic", DB_NAME="synthetic", DB_USER="local", DB_PASS="local")
    import importlib.util
    ops = module("diagnosis_test_lookup", "ops/deploy/live_diagnostic_config.py")
    assert ops.resolve_verified_target(env) == "85"
    sql, arguments = cur.execute.call_args.args
    assert arguments == (ops.TARGET_SHA256,)
    assert "default_transaction_read_only=on" in pg.connect.call_args.kwargs["options"]
    assert "role='user'" in sql and "email_verified_at IS NOT NULL" in sql
    assert "email_verification_blocked_at IS NULL" in sql and "deletion_requested_at IS NULL" in sql
    for rows in ([], [(1,), (2,)], [(None,)]):
        cur.fetchall.return_value = rows
        with pytest.raises(ValueError):
            ops.resolve_verified_target(env)


def test_private_turn_evidence_matches_exact_call_and_unmodified_unicode():
    qa = module("turn_evidence", "ops/qa/diagnostic_turn_evidence.py")
    answer = "é  \nA"
    events = [
        {"kind":"api_entry"},
        {"kind":"sdk_request","purpose":"coach_main","call_index":1,"request":{}},
        {"kind":"sdk_response","call_index":1,"response":{"response_id":"r1",
            "function_calls":[{"call_id":"c","name":"read"}]}},
        {"kind":"read_result","call_id":"c","tool":"read","result":{"status":"completed","a":1,"b":2}},
        {"kind":"sdk_request","purpose":"coach_main","call_index":2,
         "request":{"input":[{"type":"function_call_output","call_id":"c","output":"only A"}]}},
        {"kind":"sdk_response","call_index":2,"response":{"response_id":"r2",
            "status":"completed","output_text":answer}},
        {"kind":"sdk_request","purpose":"selector","call_index":3,"request":{}},
        {"kind":"sdk_response","call_index":3,"response":{"response_id":"r3",
            "status":"completed","output_text":"other"}},
        {"kind":"server_result","responses_exchange":{"response_id":"r2", "answer":answer},
         "terminal":{"response_json":{"content":answer},"projection":{"response":{"content":answer}}}},
        {"kind":"capture_summary","status":"complete","sdk_call_count":3,"server_result_status":"stored"},
        {"kind":"client_receipt","displayed_text":answer},
    ]
    grade = qa.turn_evidence
    exchange = events[8]["responses_exchange"]
    assert grade(events)["read_linkage"] == "unknown"
    trace = {"call_id":"c","name":"read","status":"completed",
             "result":{"b":2,"a":1,"status":"completed"}}
    for invalid in ([], [None], [trace, trace], [{"call_id":"c"}],
                    [{**trace,"name":"different"}], [{**trace,"call_id":"another"}],
                    [{**trace,"status":"error"}], [{**trace,"result":{**trace["result"],"a":True}}]):
        exchange["tool_trace"] = invalid
        assert grade(events)["read_linkage"] == "unknown"
    exchange["tool_trace"] = [trace]
    result = grade(events)
    assert result["literal"] == answer
    assert result["read_linkage"] == "linked"
    assert grade(events[:3]+events[4:])["read_linkage"] == "unknown"
    assert result["same_server_text"] and result["same_client_text"]
    for row, key in ((events[8]["responses_exchange"], "answer"),
                     (events[8]["terminal"]["projection"]["response"], "content")):
        row[key] = "changed and restored by another stage"
        assert grade(events)["same_server_text"] is False
        del row[key]
        assert grade(events)["same_server_text"] is None
        row[key] = answer
    assert result["reads"] == [{"tool":"read","result":{"status":"completed","a":1,"b":2},"deliveries":[(2,"only A")]}]
    assert grade(events[:-1])["same_client_text"] is None
    assert grade(events + [events[-1]])["same_client_text"] is None
    assert grade(events[:-2]) == {"evidence":"incomplete"}
    assert grade(events + [events[2]]) == {"evidence":"incomplete"}
    events[-1]["displayed_text"] = answer.rstrip()+"!"
    assert grade(events)["same_client_text"] is False
    events[8]["terminal"]["response_json"]["content"] = answer+" "
    assert grade(events)["same_server_text"] is False
    events[3]["call_id"] = "elsewhere"
    assert grade(events)["reads"][0]["deliveries"] is None
    events[8]["terminal"]["response_json"]["content"] = answer
    events[8]["responses_exchange"]["response_id"] = "r3"
    assert grade(events)["literal"] is None and grade(events)["same_server_text"] is None


def _arguments(monkeypatch, preflight="false"):
    import sys

    monkeypatch.setattr(sys, "argv", ["export", "--release-sha=" + "a"*40,
        "--lease-ref=" + "-" + "x"*31, "--recipient-fingerprint=" + "b"*64,
        "--preflight=" + preflight])


@pytest.mark.parametrize("stage", [
    "checkout", "tracked-tree", "interpreter", "public-api", "public-web", "metadata",
    "bootstrap", "deadline", "protected-read", "record-integrity", "serialization",
    "preflight", "grant", "internal",
])
def test_export_fails_closed_with_only_a_fixed_stage(monkeypatch, capsys, stage):
    async def broken(args):
        if stage == "internal":
            raise ValueError("private-path", args.lease_ref)
        raise exporter.ExportFailure(stage) from RuntimeError("private")

    _arguments(monkeypatch)
    monkeypatch.setattr(exporter, "snapshot", broken)
    assert exporter.main() == 1
    streams = capsys.readouterr()
    assert not streams.out
    assert streams.err == f"Diagnostic export unavailable [{stage}]; no evidence was exported.\n"
    assert exporter.failure_code(exporter.ExportFailure("private-path")) == "internal"


@pytest.mark.parametrize("changed", [
    {}, {"version": True}, {"event_count": False}, {"runs": {}}, {"run_count": 1}, {"event_count": 1}, {"capture_status": "complete"},
    {"lease_reference": "x"*32}, {"source_sha": "f"*40}, {"recipient_fingerprint": "c"*64},
    {"runs": [{"run_id": "unexpected"}]}, {"owner_id": 42},
])
def test_empty_probe_is_never_complete_or_an_unbound_payload(monkeypatch, capsys, changed):
    import json
    result = {"version": 1, "lease_reference": "-" + "x"*31, "source_sha": "a"*40,
              "recipient_fingerprint": "b"*64, "run_count": 0, "event_count": 0,
              "capture_status": "incomplete", "runs": [], **changed}

    async def read(args):
        return result

    _arguments(monkeypatch, "true")
    monkeypatch.setattr(exporter, "snapshot", read)
    assert exporter.main() == int(bool(changed))
    streams = capsys.readouterr()
    if changed:
        assert not streams.out and "[preflight]" in streams.err
    else:
        assert not streams.err and json.loads(streams.out) == result


@pytest.mark.parametrize("stage", ["public-api", "public-web"])
def test_stale_origin_denied_even_with_exact_local_runtime(monkeypatch, stage):
    from io import BytesIO

    class Response(BytesIO):
        status = 200

    def serve(request, timeout):
        api = request.full_url.endswith("/api/health?release=" + "a"*40)
        assert api or request.full_url.endswith("/build-info.json?release=" + "a"*40)
        correct = ("public-api" if api else "public-web") != stage
        commit = ("a" if correct else "b") * 40
        return Response(('{"status":"ok","build":{"commit_sha":"%s"},"commit_sha":"%s"}'
                         % (commit, commit)).encode())

    monkeypatch.setattr(exporter, "verify_local", lambda _: None)
    monkeypatch.setattr(exporter, "urlopen", serve)
    with pytest.raises(exporter.ExportFailure) as error:
        exporter.verify_checkout("a"*40)
    assert exporter.failure_code(error.value) == stage


@pytest.mark.parametrize("reason,stage", [
    ("diagnostic_export_inactive", "grant"), ("diagnostic_export_over_budget", "record-integrity"),
    ("diagnostic_export_binding_invalid", "protected-read"), ("diagnostic_export_expired", "protected-read"),
    ("diagnostic_export_owner_unavailable", "protected-read"), ("sensitive", "protected-read"),
])
def test_export_cli_with_real_metadata_denials(monkeypatch, tmp_path, capsys, reason, stage):
    import sys
    import logging
    from backend.services import finn_live_diagnostic_store as store

    async def denied(**kwargs):
        raise ValueError(reason)

    _arguments(monkeypatch)
    monkeypatch.setattr(exporter, "verify_checkout", lambda _: None)
    monkeypatch.setattr(exporter, "ROOT", tmp_path)
    monkeypatch.setattr(store, "export_snapshot", denied)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    monkeypatch.setattr(os, "environ", os.environ.copy())
    path = tmp_path / "ops/deploy/.live_diagnostic_metadata.env"
    path.parent.mkdir(parents=True)
    config.write_settings(path, config.build_settings({}, NOW))
    previous = logging.root.manager.disable
    try:
        assert exporter.main() == 1
    finally:
        logging.disable(previous)
    streams = capsys.readouterr()
    assert not streams.out and streams.err == (
        f"Diagnostic export unavailable [{stage}]; no evidence was exported.\n")
