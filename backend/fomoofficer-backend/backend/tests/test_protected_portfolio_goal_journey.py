"""Safety gates for the isolated portfolio-goal production QA profile."""

import pytest
from types import SimpleNamespace

from backend.scripts import probe_protected_portfolio_goal_journey as probe
from backend.schemas.finn_v2_proposal_schema import TraderProfileChange


SHA = "a" * 40
NAMESPACE = "qa-123456-1-aaaaaaaa-bbbbbbbb"


def test_real_profile_contract_serialization_is_accepted_only_for_exact_goal():
    change = TraderProfileChange(profile_fields={"portfolio_goal": probe.GOAL}).dict()
    assert change["context_update_mode"] == "replace"
    valid = SimpleNamespace(operation_type="save_trader_profile",
                            payload_json={"change": change})
    assert probe._safe_goal_proposal(valid)
    assert not probe._safe_goal_proposal(SimpleNamespace(
        operation_type="save_trader_profile", payload_json={"change": {
            **change, "profile_fields": {"trader_context": probe.GOAL},
        }}))
    assert not probe._safe_goal_proposal(SimpleNamespace(
        operation_type="save_trader_profile", payload_json={"change": {
            **change, "context_update_mode": "append",
        }}))


def test_intro_requires_a_terminal_clarification_without_proposal():
    turn = {"status": "clarification_required", "proposal_id": None,
            "content": "Hoe wil je jouw portefeuille opbouwen?"}
    assert probe._valid_intro(turn)
    assert not probe._valid_intro({**turn, "status": "completed"})
    assert not probe._valid_intro({**turn, "proposal_id": "unexpected"})
    assert not probe._valid_intro({**turn, "content": "Ik weet het niet."})


def test_exact_owner_and_nonfinancial_flags_required(monkeypatch):
    monkeypatch.setenv("FINN_QA_USER_ID", "42")
    monkeypatch.setenv("FINN_QA_ALLOW_PORTFOLIO_GOAL", "1")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", "1")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", "0")
    assert probe._bound(NAMESPACE, SHA) == 42
    for key, value in (
        ("FINN_QA_ALLOW_FIXTURE_EXECUTION", "1"),
        ("FINN_QA_ALLOW_FIXTURE_ACTIONS", "0"),
        ("FINN_QA_ALLOW_PORTFOLIO_GOAL", "0"),
        ("FINN_QA_USER_ID", ""),
    ):
        with monkeypatch.context() as context:
            context.setenv(key, value)
            with pytest.raises(RuntimeError, match="portfolio_goal_not_authorized"):
                probe._bound(NAMESPACE, SHA)
    with pytest.raises(RuntimeError, match="portfolio_goal_not_authorized"):
        probe._bound("qa-123456-1-cccccccc-bbbbbbbb", SHA)


@pytest.mark.parametrize("cleanup,actions", [(False, "0"), (True, "1")])
def test_recovery_requires_exact_namespace_and_flags(monkeypatch, cleanup, actions):
    monkeypatch.setenv("FINN_QA_USER_ID", "42")
    monkeypatch.setenv("FINN_QA_ALLOW_PORTFOLIO_GOAL_RECOVERY", "1")
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", actions)
    monkeypatch.setenv("FINN_QA_ALLOW_FIXTURE_EXECUTION", "0")
    assert probe._recovery_bound(NAMESPACE, "c" * 40, cleanup=cleanup) == 42
    with pytest.raises(RuntimeError, match="portfolio_goal_not_authorized"):
        probe._recovery_bound("not-a-namespace", SHA, cleanup=cleanup)
    with monkeypatch.context() as context:
        context.setenv("FINN_QA_ALLOW_FIXTURE_ACTIONS", "0" if cleanup else "1")
        with pytest.raises(RuntimeError, match="portfolio_goal_not_authorized"):
            probe._recovery_bound(NAMESPACE, SHA, cleanup=cleanup)


def test_unsafe_child_is_quarantined_without_deletion(monkeypatch):
    statements = []

    class Cursor:
        sql = ""

        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def execute(self, sql, params=()):
            self.sql = sql
            statements.append(sql)
            assert not sql.lstrip().startswith("DELETE")

        def fetchall(self):
            if "FROM users" in self.sql:
                return [(99, f"portfolio-goal-{NAMESPACE}@tradamind.example", "user", False, {
                    "qa_fixture": probe.MARKER, "qa_namespace": NAMESPACE,
                    "qa_bound_owner": 42, "qa_release_sha": SHA,
                    "trader_context": probe.OLD_CONTEXT, **probe.ALERTS,
                })]
            return []

        def fetchone(self):
            if "to_regclass" in self.sql:
                return ("public.bot_orders",)
            if "bot_orders" in self.sql:
                return (1,)
            return (0,)

    class Connection:
        def cursor(self):
            return Cursor()

        def rollback(self):
            pass

        def close(self):
            pass

    monkeypatch.setattr(probe.fixture, "_connection", Connection)
    with pytest.raises(RuntimeError, match="portfolio_goal_cleanup_failed"):
        probe._cleanup(NAMESPACE, SHA, 42)
    assert any("bot_orders" in statement for statement in statements)
    assert not any(statement.lstrip().startswith("DELETE") for statement in statements)
