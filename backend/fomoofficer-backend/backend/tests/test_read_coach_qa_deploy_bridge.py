"""Synthetic deployment contract tests. No protected fixture or remote host is used."""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import subprocess

import pytest
import yaml


ROOT = Path(__file__).resolve().parents[4]
HELPER = ROOT / "ops/deploy/bind_read_coach_qa_canary.sh"
VERIFY = ROOT / "ops/deploy/verify_manual_release.py"


def _bound(request: str, *, owner: str = "123", smoke: str = "456", app_env: str = "production"):
    script = f'source "{HELPER}" "$1"; result=$?; printf "%s:%s:%s:%s" "$result" "${{FINN_READ_COACH_CANARY_ENABLED:-}}" "${{FINN_READ_COACH_CANARY_OWNER_IDS:-}}" "${{FINN_QA_USER_ID-unset}}"'
    return subprocess.run(
        ["bash", "-c", script, "--", request], text=True, capture_output=True,
        env={"PATH": os.environ["PATH"], "APP_ENV": app_env, "FINN_QA_USER_ID": owner,
             "FINN_BUILD_SMOKE_USER_ID": smoke,
             "FINN_READ_COACH_CANARY_ENABLED": "1",
             "FINN_READ_COACH_CANARY_OWNER_IDS": "999"},
        check=True,
    )


def test_remote_binding_is_default_off_and_clears_old_identity():
    result = _bound("0")
    assert result.stdout == "0:0::unset"
    assert "123" not in result.stderr


def test_manual_binding_uses_only_valid_protected_qa_identity():
    assert _bound("1").stdout == "0:1:123:unset"
    for owner, smoke, app_env in (
        ("", "456", "production"), ("0", "456", "production"),
        ("0123", "456", "production"), ("2147483648", "456", "production"),
        ("123,456", "456", "production"), ("123", "123", "production"),
        ("123", "0123", "production"), ("123", "456", "staging"),
    ):
        result = _bound("1", owner=owner, smoke=smoke, app_env=app_env)
        assert result.stdout.startswith("1:0::unset")
        assert owner not in result.stderr if owner else True
    assert _bound("true").stdout.startswith("1:0::unset")


def _verify_module():
    spec = importlib.util.spec_from_file_location("verify_manual_release", VERIFY)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_manual_release_requires_owner_main_sha_and_matching_successful_push_ci():
    module = _verify_module()
    sha = "a" * 40
    env = {"GITHUB_REPOSITORY": "owner/repo", "GITHUB_ACTOR": "owner",
           "GITHUB_REF": "refs/heads/main", "RELEASE_SHA": sha}
    assert module.valid_request_context(env)
    for changed in ({"GITHUB_ACTOR": "other"}, {"GITHUB_REF": "refs/heads/topic"},
                    {"RELEASE_SHA": "abc"}, {"RELEASE_SHA": "A" * 40}):
        assert not module.valid_request_context({**env, **changed})
    branch = {"object": {"sha": sha, "type": "commit"}}
    run = {"head_sha": sha, "head_branch": "main", "event": "push",
           "status": "completed", "conclusion": "success",
           "head_repository": {"full_name": "owner/repo"}}
    assert module.valid_release(sha, "owner/repo", branch, {"workflow_runs": [run]})
    assert not module.valid_release(sha, "owner/repo", {"object": {"sha": "b" * 40}}, {"workflow_runs": [run]})
    for changed in ({"conclusion": "failure"}, {"event": "workflow_dispatch"},
                    {"head_branch": "topic"}, {"head_sha": "b" * 40},
                    {"head_repository": {"full_name": "other/repo"}}):
        assert not module.valid_release(sha, "owner/repo", branch,
                                        {"workflow_runs": [{**run, **changed}]})


def test_workflow_and_runtime_bridge_keep_auto_deploy_off_and_remote_binding():
    workflow = yaml.load((ROOT / ".github/workflows/deploy.yml").read_text(), Loader=yaml.BaseLoader)
    raw = (ROOT / ".github/workflows/deploy.yml").read_text()
    deploy = (ROOT / "ops/deploy/deploy_env.sh").read_text()
    ecosystem = (ROOT / "ops/deploy/ecosystem.shared.js").read_text()
    rollback = (ROOT / "ops/deploy/rollback_env.sh").read_text()
    assert "workflow_run" in workflow["on"] and "workflow_dispatch" in workflow["on"]
    assert "github.actor == github.repository_owner" in raw
    assert "github.ref == 'refs/heads/main'" in raw
    assert "inputs.activate_read_coach_qa_canary && '1' || '0'" in raw
    assert "READ_COACH_QA_CANARY_REQUEST" in deploy
    assert deploy.index("git reset --hard") < deploy.index("source ./ops/deploy/bind_read_coach_qa_canary.sh")
    assert deploy.index("source ./ops/deploy/bind_read_coach_qa_canary.sh") < deploy.index("pm2_start_app()")
    assert 'FINN_READ_COACH_CANARY_ENABLED: "0"' in ecosystem
    assert 'FINN_QA_USER_ID: ""' in ecosystem
    assert 'export FINN_READ_COACH_CANARY_ENABLED=0' in rollback
    assert 'export FINN_QA_USER_ID=""' in rollback
