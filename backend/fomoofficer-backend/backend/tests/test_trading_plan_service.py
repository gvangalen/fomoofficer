"""The plan boundary is shared by the API and the confirmed chat adapter."""
from contextlib import asynccontextmanager
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi import HTTPException
import pytest

from backend.services.trading_plan_service import TradingPlanService


@pytest.fixture(autouse=True)
def pilot_owner(monkeypatch):
    # The form/proposal parity tests exercise an enabled synthetic workspace.
    monkeypatch.setenv("APP_ENV", "test")
    for action in ("DRAFT", "EDIT", "COPY"):
        monkeypatch.delenv(f"PLAN_{action}_WRITERS", raising=False)

from backend.services.finn_v2_action_adapter_registry import FinnV2ActionAdapterRegistry
from backend.services.plan_guard import require_unused_plan
from backend.services.strategy_service import StrategyService
from backend.domain.finn_dca_plan_contract import split_confirmed_dca_plan


def fields():
    return dict(name="Test plan", symbol="MSFT", timeframe="1D", setup_type="dca",
                dca_frequency="weekly", dca_day="monday", dca_amount_mode="fixed",
                base_amount=25)


def boundary():
    @asynccontextmanager
    async def nested():
        yield

    row = SimpleNamespace(all=lambda: [(41, 71, "100", "100")])
    session = SimpleNamespace(begin_nested=nested, commit=AsyncMock(), execute=AsyncMock(return_value=row))
    adapter = FinnV2ActionAdapterRegistry(session)
    adapter.flags.execute_setup_changes_enabled = lambda: True
    adapter.setups.save_setup = AsyncMock(return_value={"setup_id": 41})
    adapter.setups._mark_setup_step_completed_best_effort = AsyncMock()
    adapter.strategies.save_strategy = AsyncMock(return_value={"strategy_id": 71})
    plans = TradingPlanService(session, setups=adapter.setups, strategies=adapter.strategies)
    return plans, adapter


def test_confirmed_chat_and_form_persist_the_same_plan(monkeypatch):
    monkeypatch.setattr("backend.infrastructure.repositories.onboarding_repository.OnboardingRepository.mark_step_completed", AsyncMock())
    form, _ = boundary()
    chat, adapter = boundary()
    manual = asyncio.run(form.create(8, *split_confirmed_dca_plan(fields())))
    confirmed = asyncio.run(adapter._create_setup(8, {"change": {"setup_fields": fields()}}))
    assert manual == confirmed
    assert manual["plan_id"] == 41 and manual["strategy_id"] == 71
    assert form.setups.save_setup.await_args == chat.setups.save_setup.await_args
    assert form.strategies.save_strategy.await_args == chat.strategies.save_strategy.await_args
    assert form.strategies.save_strategy.await_args.args[1]["setup_id"] == 41
    for service in (chat, form):
        assert service.setups.save_setup.await_args.kwargs == {"commit": False}
        assert service.strategies.save_strategy.await_args.kwargs == {"commit": False}
        service.session.commit.assert_awaited_once()


@pytest.mark.parametrize("injection", [
    {"setup_id": 77}, {"setupId": 81}, {"user_id": 9}, {"strategy_id": 71},
    {"decisionCurveId": 12}, {"bot_id": 7}, {"is_live": True},
    {"payload": {"setup_id": None}}, {"is_active": True}, {"account_id": 2},
])
def test_new_pair_cannot_borrow_a_link(injection):
    service, _ = boundary()
    setup, strategy = split_confirmed_dca_plan(fields())
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.create(8, setup, {**strategy, **injection}))
    assert exc.value.status_code == 422
    service.setups.save_setup.assert_not_awaited()
    service.session.commit.assert_not_awaited()


def test_stale_pair_is_rejected_before_both_writes():
    service, _ = boundary()
    service.session.execute = AsyncMock(side_effect=[
        SimpleNamespace(scalar_one_or_none=lambda: "6"),
        SimpleNamespace(all=lambda: [(71, "9")]),
    ])
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.change(8, 41, 71, {"name": "New"}, {}, revision="6.8"))
    assert exc.value.status_code == 409
    service.session.commit.assert_not_awaited()


@pytest.mark.parametrize("strategy_id", [None, 42])
def test_even_setup_history_without_an_attached_bot_blocks_writes(strategy_id):
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one=lambda: True)))
    with pytest.raises(HTTPException) as exc:
        asyncio.run(require_unused_plan(session, 18, strategy_id))
    assert exc.value.status_code == 409
    sql, args = session.execute.await_args.args
    assert args == {"setup": 18, "strategy": strategy_id}
    assert all(t in str(sql) for t in ("bot_configs", "bot_decisions", "active_strategy_snapshot"))


def test_cannot_attach_someone_elses_curve_by_id():
    service = StrategyService(None)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.update_strategy(5, {"decision_curve_id": 33}, 8))
    assert exc.value.status_code == 400


@pytest.mark.parametrize("operation", ["update_setup", "update_strategy"])
@pytest.mark.parametrize("revision", [None, "96.100", "100.97"])
def test_cfo_requires_both_reviewed_halves_before_execution(operation, revision):
    plans, _ = boundary()
    parent = SimpleNamespace(scalar_one_or_none=lambda: "100")
    children = SimpleNamespace(all=lambda: [(71, "100")])
    snapshot = SimpleNamespace(all=lambda: [(41, 71, "100", "100")])
    plans.session.execute.side_effect = [snapshot, parent, children]
    with pytest.raises(ValueError, match="proposal_target_changed"):
        asyncio.run(plans.check_review(8, operation, {
            "setup_id": 41, "strategy_id": 71, "plan_revision": revision,
        }))
    plans.session.commit.assert_not_awaited()


def test_single_editor_cannot_skip_revision_of_the_other_half():
    service, _ = boundary()
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.edit_part(8, strategy_id=71, fields={"base_amount": 12}, revision=None))
    assert exc.value.status_code == 409
    service.session.commit.assert_not_awaited()


def test_invalid_strategy_never_commits_parent():
    plans, _ = boundary()
    setup, strategy = split_confirmed_dca_plan(fields())
    plans.strategies.save_strategy.side_effect = HTTPException(422, "invalid_levels")
    with pytest.raises(HTTPException):
        asyncio.run(plans.create(8, setup, strategy))
    plans.setups.save_setup.assert_awaited_once()
    plans.session.commit.assert_not_awaited()
    plans.setups._mark_setup_step_completed_best_effort.assert_not_awaited()


def test_setup_only_is_a_concept_in_both_channels():
    form, _ = boundary()
    chat, adapter = boundary()
    partial = {k: v for k, v in fields().items() if k not in ("base_amount", "dca_amount_mode")}
    manual = asyncio.run(form.draft(8, partial))
    via_chat = asyncio.run(adapter._create_setup(8, {"change": {
        "setup_fields": {**partial, "plan_scope": "setup_only"},
    }}))
    assert manual == via_chat
    assert manual["state"] == "draft" and manual["strategy_id"] is None
    chat.strategies.save_strategy.assert_not_awaited()
    form.strategies.save_strategy.assert_not_awaited()


def test_short_answer_requires_a_question_binding_to_offer_a_new_action():
    from backend.services.finn_v2_run_service import _unbound_action_reply

    context = {"strict_immediate_action_lineage": True,
               "immediate_previous_action_result": {"result_status": "succeeded", "operation_id": "create_setup"}}
    for answer in ("ja", " YES ", "Ok", "ja graag"):
        assert _unbound_action_reply(context, answer, None)
        assert not _unbound_action_reply(context, answer, {"available_next_step": "strategy"})
        assert not _unbound_action_reply({**context, "active_guided_operation": {"status": "collecting"}}, answer, None)
    assert not _unbound_action_reply(context, "Ja, maak voor Mijn Plan een nieuwe strategie", None)
    assert not _unbound_action_reply({}, "ja", None)


def test_refuse_component_deletion_before_confirmation_and_never_promote_to_plan():
    from backend.tests.test_finn_v2_policy_engine import _evaluate
    from backend.services.finn_v2_reasoning_fallback_service import FinnV2ReasoningFallbackService

    policy = asyncio.run(_evaluate("Verwijder mijn strategie.", "CREATE_PROPOSAL", "delete_strategy"))
    assert not policy.allowed and not policy.proposal_allowed and not policy.confirmation_required
    assert "plan_component_delete_forbidden" in policy.blocking_codes
    reply = FinnV2ReasoningFallbackService().blocked_action_draft(
        run_id="turn", user_id=7, context=SimpleNamespace(policy=policy),
        model="fixture", error_codes=policy.blocking_codes,
    )
    assert reply.mode == "UNAVAILABLE" and reply.proposal_candidate is None
    assert "Mijn Plan" in reply.main_observation
