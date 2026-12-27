"""Providerless boundary tests for the separate protected repair profile."""

import asyncio
from decimal import Decimal
from pathlib import Path

import pytest

from backend.scripts import probe_protected_profile_strategy_repair as probe


def test_exact_release_namespace_and_flags(monkeypatch):
    namespace = "qa-123456-1-" + "a" * 8 + "-" + "b" * 8
    sha = "a" * 40
    for key in ("FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR",
                "FINN_QA_ALLOW_FIXTURE_ACTIONS", "FINN_QA_ALLOW_FIXTURE_EXECUTION"):
        monkeypatch.setenv(key, "1")
    monkeypatch.setenv("FINN_QA_USER_ID", "17")
    assert probe._bound_owner(namespace, sha, "123456-1") == 17
    for bad in ("qa-123457-1-" + "a" * 8 + "-" + "b" * 8,
                "qa-123456-1-" + "c" * 8 + "-" + "b" * 8):
        with pytest.raises(RuntimeError, match="repair_not_authorized"):
            probe._bound_owner(bad, sha, "123456-1")
    monkeypatch.setenv("FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR", "0")
    with pytest.raises(RuntimeError, match="repair_not_authorized"):
        probe._bound_owner(namespace, sha, "123456-1")


def test_candidate_exactly_three_user_supported_typed_fields():
    fields = dict(probe.EXPECTED_PROFILE)
    assert probe._profile_candidate(fields, exact=True)
    assert not probe._profile_candidate({**fields, "trader_context": "extra"}, exact=True)
    assert not probe._profile_candidate({**fields, "risk_profiles": ["balanced"]}, exact=True)
    assert not probe._profile_candidate({"experience_levels": ["beginner"]}, exact=True)
    assert probe._profile_candidate({**fields, "qa_fixture": "marker"})


def test_workflow_and_shell_restrict_new_profile_to_explicit_origin_and_flags():
    root = Path(__file__).resolve().parents[4]
    workflow = (root / ".github/workflows/finn-production-qa.yml").read_text()
    shell = (root / "ops/qa/run_finn_production_qa.sh").read_text()
    runner = (root / "backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py").read_text()
    for value in (workflow, shell, runner):
        assert "profile_strategy_repair_journey" in value
        assert "https://fomoofficer.com" in value
    assert "FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR" in workflow
    assert "FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR" in runner
    assert "export FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR=0" in workflow
    assert "export FINN_QA_ALLOW_PROFILE_STRATEGY_REPAIR=1" in workflow
    assert '"$manifest_id" != "none"' in shell
    assert '"$QA_BASE_URL" != "https://fomoofficer.com"' in workflow


def test_single_dispatch_requires_one_worker_attempt():
    assert probe._single_dispatch({"dispatch_count": 1, "attempt_count": 1})
    assert not probe._single_dispatch({"dispatch_count": 2, "attempt_count": 1})
    assert not probe._single_dispatch({"dispatch_count": 1, "attempt_count": None})


def test_no_profile_write_before_valid_candidate(monkeypatch):
    initial = {
        "preferences": {"qa_fixture": "marker"}, "strategy_id": 9,
        "setup_id": 8, "base_amount": Decimal("10"),
        "counts": {key: 0 for key in ("setups", "strategies", "bot_configs",
                                       "bot_orders", "bot_executions", "exchange_keys",
                                       "active_or_live_bots", "executions", "proposals")},
    }
    initial["counts"].update(setups=1, strategies=1, bot_configs=1)
    calls = []
    monkeypatch.setattr(probe, "_runtime_preflight", lambda trace: None)
    monkeypatch.setattr(probe.fixture, "_seed", lambda *a, **k: (3, 4, "date"))
    monkeypatch.setattr(probe, "_snapshot", lambda *a: initial)
    monkeypatch.setattr(probe.fixture, "_quarantine", lambda *a: calls.append("quarantine"))
    monkeypatch.setattr(probe.fixture, "_cleanup", lambda *a, **k: calls.append("cleanup"))

    async def turn(_owner, _message, _trace, *, conversation_id=None):
        if conversation_id is None:
            assert _message == "Help me mijn traderprofiel te maken."
            return {"dispatch_count": 1, "attempt_count": 1, "proposal_id": None,
                    "status": "completed", "response_mode": "READ", "content": "Wat is uw doel?",
                    "conversation_id": "c"}
        assert _message == "Ik ben beginner en wil vermogen opbouwen met periodieke inleg."
        return {"dispatch_count": 1, "attempt_count": 1, "proposal_id": None,
                "operation_id": "save_trader_profile", "status": "clarification_required",
                "supplied_inputs": {"profile_fields": {}}, "conversation_id": "c"}

    monkeypatch.setattr(probe, "_turn", turn)
    with pytest.raises(RuntimeError, match="repair_candidate_failed"):
        asyncio.run(probe._case("qa-123456-1-aaaaaaaa-bbbbbbbb", 17,
                                {"stage": "seed", "turns": 0, "confirmations": 0,
                                 "executions": 0, "fixture_state": "not_created"}))
    assert calls == ["quarantine"]


def test_runtime_preflight_loads_only_declared_symbols_without_invoking_them(monkeypatch):
    from types import SimpleNamespace
    calls = []

    def forbidden():
        raise AssertionError('preflight must not construct or invoke runtime objects')

    def load(module):
        calls.append(module)
        symbol = next(symbol for _, name, symbol in probe.RUNTIME_IMPORTS if name == module)
        return SimpleNamespace(**{symbol: forbidden})

    monkeypatch.setattr(probe, 'import_module', load)
    trace = {}
    probe._runtime_preflight(trace)
    assert calls == [module for _, module, _ in probe.RUNTIME_IMPORTS]
    assert trace == {'runtime_import_preflight': {'passed': True}}


@pytest.mark.parametrize('error,expected', [(ImportError, 'ImportError'),
    (ModuleNotFoundError, 'ModuleNotFoundError'), (ValueError, 'ValueError'),
    (KeyError, 'OtherException'), (SystemExit, 'SystemExit')])
def test_runtime_preflight_never_exports_exception_text(monkeypatch, error, expected):
    secret = 'synthetic-value-must-not-be-exported'

    def fail(_module):
        raise error(secret)

    monkeypatch.setattr(probe, 'import_module', fail)
    trace = {}
    with pytest.raises(RuntimeError, match='^repair_runtime_import_failed$') as result:
        probe._runtime_preflight(trace)
    assert trace == {'runtime_import_preflight': {
        'passed': False, 'module': 'finn_task', 'exception_class': expected}}
    assert secret not in repr(trace) + str(result.value)


def test_runtime_import_failure_precedes_every_fixture_write(monkeypatch):
    def fail(_module):
        raise ImportError('synthetic private detail')

    def forbidden(*_args, **_kwargs):
        raise AssertionError('must not seed or clean any fixture before runtime import readiness')

    monkeypatch.setattr(probe, 'import_module', fail)
    monkeypatch.setattr(probe.fixture, '_seed', forbidden)
    monkeypatch.setattr(probe.fixture, '_quarantine', forbidden)
    monkeypatch.setattr(probe.fixture, '_cleanup', forbidden)
    trace = {'stage': 'seed', 'turns': 0, 'confirmations': 0,
             'executions': 0, 'fixture_state': 'not_created'}
    with pytest.raises(RuntimeError, match='^repair_runtime_import_failed$'):
        asyncio.run(probe._case('unused', 17, trace))
    assert trace['stage'] == 'runtime_preflight'
    assert trace['fixture_state'] == 'not_created'
    assert trace['turns'] == trace['confirmations'] == trace['executions'] == 0
