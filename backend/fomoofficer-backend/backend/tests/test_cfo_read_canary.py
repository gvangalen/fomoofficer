"""Server-only QA canary admission and deploy environment boundaries."""

import json
import asyncio
import os
import subprocess
from pathlib import Path

import pytest

from backend.services.finn_v2_data_only_read import designated_owner, eligible


@pytest.mark.parametrize("owner_binding", [
    "", "0", "00", "01", "1,2", "1,1", " 1", "1 ", "+1", "-1",
    "1\n", "١", "2147483648", "99999999999",
])
def test_production_canary_rejects_noncanonical_or_multiple_owner_binding(monkeypatch, owner_binding):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_ENABLED", "1")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_OWNER_IDS", owner_binding)
    assert not designated_owner(1)


def test_production_canary_requires_exact_flag_environment_and_owner(monkeypatch):
    monkeypatch.setenv("FINN_READ_COACH_CANARY_OWNER_IDS", "7")
    for app_env, flag in (("production", "0"), ("staging", "1"),
                          ("local_finn", "1"), ("production", "true")):
        monkeypatch.setenv("APP_ENV", app_env)
        monkeypatch.setenv("FINN_READ_COACH_CANARY_ENABLED", flag)
        assert not designated_owner(7)
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_ENABLED", "1")
    assert designated_owner(7)
    assert not designated_owner(8)
    assert not designated_owner(True)
    assert eligible("Wat zijn mijn plannen?", {}, user_id=7)
    assert not eligible("Wat zijn mijn plannen?", {}, user_id=8)
    assert not eligible("ja", {"open_proposal_id": "proposal-1"}, user_id=7)
    assert not eligible("ja", {}, user_id=7,
                        prior_state={"guided_state": {"operation_id": "create_setup"}})
    assert not eligible("ja", {}, user_id=7, message_override="server rewrite")


def test_pm2_defaults_close_canary_and_forward_only_explicit_binding():
    root = Path(__file__).resolve().parents[4]
    ecosystem = root / "ops/deploy/ecosystem.shared.js"
    script = ("const c=require(process.argv[1]);"
              "console.log(JSON.stringify(c.createEcosystem('production').apps"
              ".filter(a=>['backend','celery-worker-finn-interactive'].includes(a.name))"
              ".map(a=>a.env))); ")
    base_env = dict(os.environ)
    for key in ("FINN_READ_COACH_CANARY_ENABLED", "FINN_READ_COACH_CANARY_OWNER_IDS"):
        base_env.pop(key, None)
    default = json.loads(subprocess.check_output(
        ["node", "-e", script, str(ecosystem)], env=base_env, text=True))
    assert len(default) == 2
    assert all(row["FINN_READ_COACH_CANARY_ENABLED"] == "0"
               and row["FINN_READ_COACH_CANARY_OWNER_IDS"] == "" for row in default)
    enabled_env = {**base_env, "FINN_READ_COACH_CANARY_ENABLED": "1",
                   "FINN_READ_COACH_CANARY_OWNER_IDS": "7"}
    configured = json.loads(subprocess.check_output(
        ["node", "-e", script, str(ecosystem)], env=enabled_env, text=True))
    assert all(row["FINN_READ_COACH_CANARY_ENABLED"] == "1"
               and row["FINN_READ_COACH_CANARY_OWNER_IDS"] == "7" for row in configured)
    frontend = json.loads(subprocess.check_output(
        ["node", "-e", "const c=require(process.argv[1]);"
         "console.log(JSON.stringify(c.createEcosystem('production').apps"
         ".find(a=>a.name==='frontend').env));", str(ecosystem)],
        env=enabled_env, text=True))
    assert frontend["FINN_READ_COACH_CANARY_ENABLED"] == "0"
    assert frontend["FINN_READ_COACH_CANARY_OWNER_IDS"] == ""
    rollback = (root / "ops/deploy/rollback_env.sh").read_text()
    assert 'export FINN_READ_COACH_CANARY_ENABLED=0' in rollback
    assert 'export FINN_READ_COACH_CANARY_OWNER_IDS=""' in rollback


def test_production_canary_does_not_install_private_answer_observer(monkeypatch):
    from types import SimpleNamespace
    from backend.services import finn_v2_responses_front_door as front_module
    from backend.services import finn_v2_private_observation as private_module

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_ENABLED", "1")
    monkeypatch.setenv("FINN_READ_COACH_CANARY_OWNER_IDS", "7")

    def forbidden_private_observer(*_args, **_kwargs):
        pytest.fail("production READ may not capture private full-answer audit")

    monkeypatch.setattr(private_module, "private_response_observer", forbidden_private_observer)
    captured = {}

    class FakeLoop:
        def __init__(self, **kwargs):
            captured.update(kwargs)

        async def run_data_only_read(self, **_kwargs):
            return SimpleNamespace(text="Owner read.", answer_kind="data_only_read")

    monkeypatch.setattr(front_module, "FinnResponsesLoop", FakeLoop)
    front = object.__new__(front_module.FinnResponsesFrontDoor)
    front.user_id = 7
    front.run_id = "run-7"
    front.reads = SimpleNamespace(session_factory=lambda: None)
    front.client = object()
    result = asyncio.run(front._run_data_only_read(message="Lees mijn plan.", locale="nl"))
    assert result.response.text == "Owner read."
    assert captured["on_private_observation"] is None
