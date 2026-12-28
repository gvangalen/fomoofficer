import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from backend.services.finn_v2_execution_service import FinnV2ExecutionService
from backend.services.finn_v2_run_service import _confirmed_action_next_step_context
from backend.services.setup_service import SetupService


class Rows:
    def __init__(self, row):
        self.row = row

    def mappings(self):
        return self

    def first(self):
        return self.row


def _preceding_action(*, operation="create_strategy", owner=7, status="succeeded"):
    now = datetime(2026, 12, 26, 12, tzinfo=timezone.utc)
    action = {
        "run_id": "previous", "owner_user_id": owner, "result_status": status,
        "operation_id": operation,
        "entity_type": "strategy" if operation == "create_strategy" else "setup",
        "entity_id": 91 if operation == "create_strategy" else 42,
        "parent_entity_id": 42 if operation == "create_strategy" else None,
        "proposal_id": "proposal", "execution_id": "execution",
        "created_at": (now - timedelta(minutes=1)).isoformat(),
    }
    return now, SimpleNamespace(run_id="previous", user_id=7,
                                conversation_id="conversation", state_json={"action_result": action})


def test_immediate_confirmed_action_projects_only_fresh_owner_next_step(monkeypatch):
    now, preceding = _preceding_action()
    seen = []

    async def fresh(self, owner, operation, result):
        seen.append((owner, operation, result))
        return {"step": "paper", "setup_id": 42, "strategy_id": 91,
                "pair": "BTC/USDT", "setup_name": "Private name", "budget": 400}

    monkeypatch.setattr(FinnV2ExecutionService, "_journey_next_step", fresh)
    facts = asyncio.run(_confirmed_action_next_step_context(
        object(), context={"strict_immediate_action_lineage": True,
                           "immediate_previous_action_result": preceding.state_json["action_result"]},
        preceding_contract=preceding, user_id=7, conversation_id="conversation",
        current_created_at=now,
    ))
    assert facts == {"succeeded_operation": "create_strategy",
                     "saved_subject_kind": "strategy", "available_next_step": "paper",
                     "saved_pair": "BTC/USDT"}
    assert seen == [(7, "create_strategy", {"setup_id": 42, "strategy_id": 91})]


def test_confirmed_setup_exposes_only_its_fresh_strategy_next_step(monkeypatch):
    now, preceding = _preceding_action(operation="create_setup")
    fresh = AsyncMock(return_value={"step": "strategy", "setup_id": 42,
                                  "pair": "BTC/USDT"})
    monkeypatch.setattr(FinnV2ExecutionService, "_journey_next_step", fresh)
    base = {"context": {"strict_immediate_action_lineage": True,
                        "immediate_previous_action_result": preceding.state_json["action_result"]},
            "preceding_contract": preceding, "user_id": 7,
            "conversation_id": "conversation", "current_created_at": now}
    assert asyncio.run(_confirmed_action_next_step_context(object(), **base)) == {
        "succeeded_operation": "create_setup", "saved_subject_kind": "setup",
        "available_next_step": "strategy", "saved_pair": "BTC/USDT",
    }
    fresh.return_value = {"step": "paper", "setup_id": 42,
                          "strategy_id": 91, "pair": "BTC/USDT"}
    # A setup with an already linked strategy can show a different review
    # preset; its Paper step cannot silently become a bot proposal reference.
    assert asyncio.run(_confirmed_action_next_step_context(object(), **base)) is None


def test_next_step_context_fails_closed_for_stale_foreign_failed_or_changed_graph(monkeypatch):
    now, preceding = _preceding_action()
    read = AsyncMock(return_value={"step": "paper", "setup_id": 42,
                                  "strategy_id": 91, "pair": "BTC/USDT"})
    monkeypatch.setattr(FinnV2ExecutionService, "_journey_next_step", read)
    base = {"context": {"strict_immediate_action_lineage": True,
                        "immediate_previous_action_result": preceding.state_json["action_result"]},
            "preceding_contract": preceding, "user_id": 7,
            "conversation_id": "conversation", "current_created_at": now}
    for changed in ({"user_id": 8}, {"conversation_id": "other"},
                    {"context": {}}, {"preceding_contract": None}):
        assert asyncio.run(_confirmed_action_next_step_context(
            object(), **(base | changed))) is None
    stale_navigation = {"strict_immediate_action_lineage": True,
                        "immediate_previous_action_result": {
                            **preceding.state_json["action_result"], "run_id": "older"}}
    assert asyncio.run(_confirmed_action_next_step_context(
        object(), **(base | {"context": stale_navigation}))) is None
    preceding.state_json["action_result"]["result_status"] = "failed"
    assert asyncio.run(_confirmed_action_next_step_context(object(), **base)) is None
    preceding.state_json["action_result"]["result_status"] = "succeeded"
    preceding.state_json["action_result"]["run_id"] = "older"
    assert asyncio.run(_confirmed_action_next_step_context(object(), **base)) is None
    preceding.state_json["action_result"]["run_id"] = "previous"
    preceding.state_json["action_result"]["entity_id"] = True
    assert asyncio.run(_confirmed_action_next_step_context(object(), **base)) is None
    preceding.state_json["action_result"]["entity_id"] = 91
    read.return_value = {"step": "paper", "setup_id": 42, "strategy_id": 92,
                         "pair": "BTC/USDT"}
    assert asyncio.run(_confirmed_action_next_step_context(object(), **base)) is None


def test_verified_setup_followup_uses_owner_and_saved_links():
    row = {"id": 42, "name": "Mijn BTC", "symbol": "BTC", "quote_currency": "USDT",
           "setup_type": "swing", "dca_trigger_mode": None,
           "strategy_id": None, "has_bot": False}

    async def execute(sql, params):
        assert params == {"user_id": 7, "setup_id": 42,
                          "expected_strategy_id": expected[0]}
        assert "st.id=CAST(:expected_strategy_id AS INTEGER)" in str(sql)
        assert "b.strategy_id=CAST(:expected_strategy_id AS INTEGER)" in str(sql)
        return Rows(row)

    service = FinnV2ExecutionService.__new__(FinnV2ExecutionService)
    service.session = SimpleNamespace(execute=execute)
    expected = [None]
    result = {"setup_id": 42}
    assert asyncio.run(service._journey_next_step(7, "create_setup", result)) == {
        "step": "strategy", "setup_id": 42, "setup_name": "Mijn BTC", "pair": "BTC/USDT",
    }
    row["strategy_id"] = 91
    expected[0] = 91
    strategy_result = {"setup_id": 42, "strategy_id": 91}
    assert asyncio.run(service._journey_next_step(7, "create_strategy", strategy_result)) == {
        "step": "paper", "setup_id": 42, "strategy_id": 91,
        "setup_name": "Mijn BTC", "pair": "BTC/USDT",
        "setup_type": "swing", "dca_trigger_mode": None,
    }
    row.update(setup_type="dca", dca_trigger_mode="benchmark")
    expected[0] = 91
    assert asyncio.run(service._journey_next_step(7, "create_setup", strategy_result)) == {
        "step": "paper", "setup_id": 42, "strategy_id": 91,
        "setup_name": "Mijn BTC", "pair": "BTC/USDT",
        "setup_type": "dca", "dca_trigger_mode": "benchmark",
    }
    row["has_bot"] = True
    assert asyncio.run(service._journey_next_step(7, "create_strategy", strategy_result)) is None


def test_strategy_followup_never_uses_a_concurrent_different_strategy():
    async def execute(sql, params):
        assert params["expected_strategy_id"] == 91
        assert "st.id=CAST(:expected_strategy_id AS INTEGER)" in str(sql)
        return Rows({"id": 42, "name": "BTC", "symbol": "BTC",
                     "quote_currency": "USDT", "strategy_id": None,
                     "has_bot": False})

    service = FinnV2ExecutionService.__new__(FinnV2ExecutionService)
    service.session = SimpleNamespace(execute=execute)
    assert asyncio.run(service._journey_next_step(
        7, "create_strategy", {"setup_id": 42, "strategy_id": 91},
    )) is None


def test_journey_followup_never_uses_unverified_or_foreign_setup():
    service = FinnV2ExecutionService.__new__(FinnV2ExecutionService)
    service.session = SimpleNamespace(execute=AsyncMock(return_value=Rows(None)))
    assert asyncio.run(service._journey_next_step(7, "create_setup", {"setup_id": 42})) is None
    assert asyncio.run(service._journey_next_step(7, "create_setup", {"setup_id": "42"})) is None
    assert asyncio.run(service._journey_next_step(7, "update_setup", {"setup_id": 42})) is None


def test_setup_write_dispatches_journey_independently_of_score(monkeypatch):
    from backend.celery_task import store_daily_scores_task as module

    journey = Mock()
    score = SimpleNamespace(delay=Mock(side_effect=RuntimeError("score unavailable")))
    from backend.celery_task.celery_app import celery_app
    monkeypatch.setattr(celery_app, "send_task", journey)
    monkeypatch.setattr(module, "reconcile_coach_feed_score", score)
    SetupService._notify_coach_feed(7, "BTC", 34)
    journey.assert_called_once_with(
        "backend.celery_task.store_daily_scores_task.reconcile_coach_feed_journey",
        args=[7, "BTC", 34],
    )
