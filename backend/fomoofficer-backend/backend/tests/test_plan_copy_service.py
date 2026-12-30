"""One source selection, two channels, no bot, no executable proposal."""
import asyncio
from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from backend.domain.finn_v2_operation_registry import FinnV2OperationRegistry
from backend.schemas.finn_v2_proposal_review import requested_state_for_review
from backend.services.finn_v2_action_adapter_registry import FinnV2ActionAdapterRegistry
from backend.services.finn_v2_operation_classification_service import FinnV2OperationClassificationService
from backend.services.finn_v2_operation_state_service import FinnV2OperationStateService
from backend.services.finn_v2_proposal_service import FinnV2ProposalService
from backend.services.finn_v2_reasoning_fallback_service import FinnV2ReasoningFallbackService
from backend.services.finn_v2_response_verifier_service import FinnV2ResponseVerifierService
from backend.services.plan_copy_service import (
    CopyApproval, CopyConfirmation, CopyIntent, PlanCopyService, independent_curve, project,
)


def source():
    return {
        "plan_id": 42, "strategy_id": 51, "revision": "41.42", "state": "paired",
        "setup": {
            "id": 42, "name": "Weekend", "setup_type": "dca", "timeframe": "4H",
            "symbol": "BTC", "trading_pair": "BTC/EUR", "market_id": 881,
            "dca_trigger_mode": "calendar", "dca_frequency": "weekly", "dca_day": "monday",
            "min_market_score": 0, "max_market_score": 44,
            "explanation": "legacy", "review": {"broker_id": 9}, "is_live": True,
        },
        "strategy": {
            "name": "Other", "id": 51, "setup_id": 42, "base_amount": 40,
            "execution_mode": "fixed", "decision_curve_id": 83, "bot_id": 9,
            "entry": 104, "stop_loss": 84, "targets": [121], "entry_signal": {"source_id": 1},
        },
    }


def test_projection_is_a_new_calendar_plan_without_funding_automation_or_shared_ids():
    original = source()
    doc = project(original, "ETH", "EUR", "ETH basis", None)
    setup, strategy = doc["setup"], doc["strategy"]
    assert setup["min_market_score"] == 0 and setup["max_market_score"] == 44
    assert setup["symbol"] == "ETH" and setup["quote_currency"] == "EUR"
    assert setup["dca_frequency"] == "weekly" and int(setup["dca_day"]) == 1
    assert strategy == {"name": "ETH basis", "execution_mode": "fixed", "base_amount": None}
    assert "Bedrag in EUR" in doc["missing"]
    assert not ({"id", "market_id", "explanation", "is_live", "review"} & set(setup))
    assert original == source()


def test_no_source_prices_or_signal_in_trade_and_missing_day_is_not_invented():
    original = source()
    original["setup"]["dca_day"] = None
    dca = project(original, "MSFT", "", "Maand", 37)
    assert "Koopdag" in dca["missing"] and "dca_day" not in dca["setup"]
    original["setup"]["setup_type"] = "trade"
    draft = project(original, "MSFT", "", "Nieuwe markt", 37)
    assert len(draft["missing"]) == 4
    assert not ({"entry", "stop_loss", "targets", "entry_signal", "price_currency"} & set(draft["strategy"]))
    assert all(not k.startswith("dca_") for k in draft["setup"])


def test_curve_is_private_and_math_only():
    curve = {"input": "market_score", "interpolation": "linear", "min_multiplier": 0.1,
             "max_multiplier": 2, "points": [{"x": 1, "y": 2}, {"x": 95, "y": 0.75}]}
    clone = independent_curve(curve)
    clone["points"][0]["y"] = 1.25
    assert curve["points"][0]["y"] == 2
    for changes in ({"ref": 43}, {"max_multiplier": 4}, {"min_multiplier": -1},
                    {"weights_policy": "other_asset"}, {"interpolation": "unordered"},
                    {"points": list(reversed(curve["points"]))}, {"points": [{"x": 1, "y": 0}]}):
        with pytest.raises(HTTPException):
            independent_curve({**curve, **changes})


@pytest.mark.parametrize("extra", [
    {"market_id": 7}, {"user_id": 11}, {"strategy_id": 92}, {"bot_id": 8}, {"price_currency": "EUR"},
    {"amount_eur": 0}, {"amount_eur": "15"}, {"amount_eur": True}, {"amount_eur": float("inf")},
])
def test_intent_never_accepts_an_identity_or_default_amount(extra):
    with pytest.raises(ValidationError):
        CopyIntent(source_plan_id=42, destination="ETH/EUR", **extra)


def chat_candidate():
    m="Kopieer plan #42 naar AAPL."
    s=FinnV2OperationStateService()
    ct=FinnV2OperationRegistry().require_supported('copy_plan')
    state=s.resolve(contract=ct,message=m,explicit_asset=None,conversation_context={})
    ctx=SimpleNamespace(request_plan={"operation_id":"copy_plan","operation_state":state.model_dump()},policy=SimpleNamespace(operation_type="copy_plan"),user_message=m,locale="nl",evidence=[])
    result = FinnV2ReasoningFallbackService().grounded_proposal_draft(
        run_id="r", user_id=44, context=ctx, model="synthetic", error_codes=[])
    verifier = FinnV2ResponseVerifierService.__new__(FinnV2ResponseVerifierService)
    typed = verifier._proposal_input_from_candidate(run=SimpleNamespace(id="copy-run-1",user_id=44,message=m),draft=result,validation=SimpleNamespace(snapshot_id="ss",id="vv",evidence_set_hash="aa"*32))
    return typed


def test_cfo_requires_explicit_source_and_destination():
    classifier = FinnV2OperationClassificationService()
    assert classifier.classify(message="Kopieer plan #42 naar AAPL.").operation_id == "copy_plan"
    assert classifier.classify(message="Maak een DCA setup voor BTC.").operation_id != "copy_plan"
    contract = FinnV2OperationRegistry().require_supported("copy_plan")
    assert contract.confirmation_required
    state = FinnV2OperationStateService().resolve(
        contract=contract, message="Kopieer plan #42 naar AAPL.",
        explicit_asset="XRP", conversation_context={}, model_tool_inputs=True,
        supplied_inputs={"source_plan": "#51", "destination": "SOL/EUR"},
    )
    assert state.collected_inputs == {"source_plan": "#42", "destination": "AAPL"}
    assert chat_candidate().change.copy_inputs == state.collected_inputs
    assert not chat_candidate().change.copy_review


class Result:
    def __init__(self, rows=()):
        self.rows = list(rows)

    def mappings(self):
        return self

    def all(self):
        return self.rows


def fixture_service(monkeypatch):
    monkeypatch.setenv("APP_ENV", "test")
    from backend.utils import auth_utils
    monkeypatch.setattr(auth_utils, "SECRET_KEY", "synthetic-only" * 5)
    svc = PlanCopyService(SimpleNamespace(execute=AsyncMock(return_value=Result())))
    svc.plans.inventory = AsyncMock(return_value=[source()])
    svc.pending = AsyncMock(return_value=[])
    svc._draft = AsyncMock(return_value=None)
    svc._market = AsyncMock(return_value={"catalog_id": 22, "currency": "USD"})
    return svc


def test_chat_owner_review_and_manual_preview_agree_and_neither_writes(monkeypatch):
    async def perform():
        svc = fixture_service(monkeypatch)
        typed = chat_candidate()
        review = await svc.from_chat(44, typed.change.copy_inputs, typed.source_run_id)
        manual = await svc.preview(44, CopyIntent(source_plan_id=42, destination="AAPL"))
        assert manual["document"] == review["document"]
        assert manual["document"]["executable"] is False
        assert manual["document"]["exact_amount_review"] is True
        assert all("SELECT" in str(call.args[0]) for call in svc.db.execute.await_args_list)
        monkeypatch.setattr(PlanCopyService, "from_chat", svc.from_chat)
        proposed = await FinnV2ProposalService(svc.db)._hydrate_domain_change(user_id=44, proposal_input=typed)
        approved = proposed.model_dump()
        assert requested_state_for_review(approved["change"]) == review["document"]
        registry = FinnV2ActionAdapterRegistry(svc.db, flag_service=SimpleNamespace(
            execute_setup_changes_enabled=lambda: True, execute_strategy_changes_enabled=lambda: True,
            is_action_kill_switch_enabled=lambda: True))
        with pytest.raises(ValueError):
            await registry.get("copy_plan")(44, approved)
        registry.flags.is_action_kill_switch_enabled = lambda: False
        monkeypatch.setattr(PlanCopyService, "store", svc.store)
        saved = await registry.get("copy_plan")(44, approved)
        assert saved["executable"] is False
        assert set(saved) == {"operation", "draft_ref", "executable", "document_hash"}
        calls = [str(c.args[0]) for c in svc.db.execute.await_args_list if "INSERT" in str(c.args[0])]
        assert len(calls) == 1 and "INSERT INTO plan_copy_drafts" in calls[0]
    asyncio.run(perform())


def test_failed_review_or_changed_owner_never_mutates(monkeypatch):
    async def perform():
        svc = fixture_service(monkeypatch)
        reviewed = await svc.preview(44, CopyIntent(source_plan_id=42, destination="AAPL"))
        approval = CopyApproval(**{k: v for k, v in reviewed.items() if k != "document"})
        edit = approval.intent.model_copy(update={"amount_eur": 5})
        with pytest.raises(HTTPException):
            await svc.store(44, approval.model_copy(update={"intent": edit}))
        with pytest.raises(HTTPException):
            await svc.store(45, approval)
        svc.plans.inventory.return_value[0]["revision"] = "1.401"
        with pytest.raises(HTTPException):
            await svc.store(44, approval)
        svc.plans.inventory.return_value = [source()]
        svc.pending.return_value = [{"draft_ref": "x", "document": reviewed["document"]}]
        with pytest.raises(HTTPException):
            await svc.store(44, approval)
        current = await svc.preview(44, approval.intent)
        with pytest.raises(HTTPException):
            await svc.store(44, CopyApproval(**{k: v for k, v in current.items() if k != "document"}))
        assert not any("INSERT" in str(c.args[0]) for c in svc.db.execute.await_args_list)
    asyncio.run(perform())


def test_calendar_amount_consent_is_bound_to_the_amount_and_reviewed_bands(monkeypatch):
    async def perform():
        svc = fixture_service(monkeypatch)
        view = await svc.preview(44, CopyIntent(source_plan_id=42, destination="AAPL"))
        doc = view["document"]
        ref = uuid4()
        svc._draft.return_value = {"document": doc, "confirmed_plan_id": None}
        svc.plans.create = AsyncMock()
        correct = {"rule_hash": doc["rule_hash"], "amount_eur": 30}
        for amount, reviewed, checked in (
            (500, correct, True), (30, correct, False), (30, None, True),
            (30, {**correct, "rule_hash": "0"*64}, True),
        ):
            with pytest.raises(HTTPException) as error:
                await svc.confirm(44, ref, CopyConfirmation(
                    amount_eur=amount, confirm_exact_amount=checked, reviewed_amount=reviewed))
            assert error.value.status_code == 422
        svc.plans.create.assert_not_awaited()
    asyncio.run(perform())


def test_retry_of_another_operation_cannot_claim_copy_success():
    from backend.services.finn_v2_execution_service import FinnV2ExecutionService

    service = FinnV2ExecutionService(SimpleNamespace())
    prior = SimpleNamespace(user_id=44, proposal_id="old", operation_type="update_setup")
    with pytest.raises(ValueError, match="proposal_payload_hash_mismatch"):
        asyncio.run(service._validate_replay(prior, "new", 44, "wrong"))


def test_production_probe_only_reads_and_rechecks_after_locking():
    from pathlib import Path
    from runpy import run_path
    folder = Path(__file__).parents[1] / "scripts" / "migrations"
    candidate = next(folder.glob("*_single_strategy_plan.py"))
    sql = run_path(str(candidate))
    check = sql["CHECK_LINKS"]
    assert sql["SQL"].index("LOCK TABLE") < sql["SQL"].index(check)
    assert "COUNT(*) > 1" in check and "st.user_id IS NULL" in check
    assert "DELETE FROM" not in check and "UPDATE " not in check
    assert "DELETE FROM" not in sql["SQL"]
    root = Path(__file__).parents[4]
    deploy = (root / "ops/deploy/deploy_env.sh").read_text()
    assert deploy.index("plan_links_read_only_preflight") < deploy.index("broker_identity_writer_quiesce")


def test_copy_rollout_is_independent_and_owner_bound(monkeypatch):
    from backend.services.plan_guard import PlanWrite, require_plan_write

    monkeypatch.setenv("APP_ENV", "production")
    for route in PlanWrite:
        monkeypatch.delenv(f"PLAN_{route.value}_WRITERS", raising=False)
    with pytest.raises(HTTPException):
        require_plan_write(PlanWrite.COPY, 44)
    for denied in ("44, 49", "all", "qa_only"):
        monkeypatch.setenv("PLAN_COPY_WRITERS", denied)
        monkeypatch.delenv("PLAN_COPY_REVIEW_OWNER", raising=False)
        with pytest.raises(HTTPException):
            require_plan_write(PlanWrite.COPY, 44)
    monkeypatch.setenv("PLAN_COPY_WRITERS", "owners")
    for uid in (44, 45):
        require_plan_write(PlanWrite.COPY, uid)
    for op in (PlanWrite.DRAFT, PlanWrite.EDIT):
        require_plan_write(op, 44)
        monkeypatch.setenv(f"PLAN_{op.value}_WRITERS", "")
        with pytest.raises(HTTPException):
            require_plan_write(op, 44)
    monkeypatch.setenv("PLAN_COPY_WRITERS", "all")
    with pytest.raises(HTTPException):
        require_plan_write(PlanWrite.COPY, 44)
    service = PlanCopyService(AsyncMock())
    service.plans.inventory = AsyncMock()
    for attempt in (service.pending(44), service.preview(44, CopyIntent(source_plan_id=42, destination="ETH/EUR")),
                    service.from_chat(44, {"source_plan": "#42", "destination": "ETH/EUR"}, "run")):
        with pytest.raises(HTTPException) as exc:
            asyncio.run(attempt)
        assert exc.value.status_code == 403
    service.plans.inventory.assert_not_awaited()
    service.db.execute.assert_not_awaited()


def test_discard_is_owner_bound_and_does_not_remove_a_confirmed_plan(monkeypatch):
    from uuid import uuid4

    async def verify():
        svc = PlanCopyService(AsyncMock())
        ref = uuid4()
        svc._draft = AsyncMock(side_effect=[
            None, {"confirmed_plan_id": 98}, {"confirmed_plan_id": None, "discarded_at": None},
            {"confirmed_plan_id": None, "discarded_at": "yesterday"},
        ])
        for owner, code in ((71, 404), (44, 409)):
            with pytest.raises(HTTPException) as exc:
                await svc.discard(owner, ref)
            assert exc.value.status_code == code
        svc.db.commit.assert_not_awaited()
        for _ in range(2):
            assert await svc.discard(44, ref) == {"discarded": True}
        updates = [call for call in svc.db.execute.await_args_list if "UPDATE plan_copy_drafts" in str(call.args[0])]
        assert len(updates) == 1
        assert updates[0].args[1] == {"uid": 44, "ref": ref}
        assert "confirmed_plan_id IS NULL" in str(updates[0].args[0])
        assert all("DELETE FROM" not in str(call.args[0]) for call in svc.db.execute.await_args_list)

    monkeypatch.setenv("APP_ENV", "test")
    asyncio.run(verify())


@pytest.mark.parametrize("env", ["", "production", "staging"])
def test_only_the_production_owner_policy_opens_copying(monkeypatch, env):
    from backend.services.plan_guard import may_copy_plan

    monkeypatch.setenv("APP_ENV", env)
    monkeypatch.setenv("PLAN_COPY_REVIEW_OWNER", "44")
    for selection in ("qa_only", "owners", "all", "44", ""):
        monkeypatch.setenv("PLAN_COPY_WRITERS", selection)
        assert not may_copy_plan(44)
    monkeypatch.delenv("PLAN_COPY_REVIEW_OWNER")
    monkeypatch.setenv("PLAN_COPY_WRITERS", "owners")
    for uid in (44, 45):
        assert may_copy_plan(uid) is (env == "production")
    assert not any(may_copy_plan(other) for other in (0, -1, 44.0, False, True, "44", None))


@pytest.mark.parametrize("live", [False, True], ids=["paper", "live"])
def test_production_preview_uses_only_own_plan_and_leaves_bot_behind(monkeypatch, live):
    async def verify():
        svc = fixture_service(monkeypatch)
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("PLAN_COPY_WRITERS", "owners")
        monkeypatch.delenv("PLAN_COPY_REVIEW_OWNER", raising=False)
        own = source()
        own["setup"]["is_live"] = live
        svc.plans.inventory.side_effect = lambda uid: [own] if uid == 44 else []
        intent = CopyIntent(source_plan_id=42, destination="ETH/EUR")
        with pytest.raises(HTTPException) as exc:
            await svc.preview(45, intent)
        assert exc.value.status_code == 409
        svc.plans.inventory.assert_awaited_once_with(45)
        review = await svc.preview(44, intent)
        doc = review["document"]
        assert doc["executable"] is False
        for part in (doc["setup"], doc["strategy"]):
            assert not {"is_live", "is_active", "bot_id", "broker_id", "user_id", "setup_id"} & part.keys()
        assert own["setup"]["is_live"] is live and own["strategy"]["bot_id"] == 9
        assert all("SELECT" in str(call.args[0]) for call in svc.db.execute.await_args_list)

    asyncio.run(verify())


def test_production_copy_still_requires_draft_permission_to_confirm(monkeypatch):
    async def verify():
        svc = fixture_service(monkeypatch)
        monkeypatch.setenv("APP_ENV", "production")
        monkeypatch.setenv("PLAN_COPY_WRITERS", "owners")
        monkeypatch.delenv("PLAN_COPY_REVIEW_OWNER", raising=False)
        monkeypatch.setenv("PLAN_DRAFT_WRITERS", "88")
        ref = uuid4()
        svc._draft.return_value = {"confirmed_plan_id": None, "discarded_at": None}
        with pytest.raises(HTTPException) as exc:
            await svc.confirm(44, ref, CopyConfirmation(amount_eur=40.0))
        assert exc.value.status_code == 403
        svc._draft.assert_awaited_once_with(44, ref, lock=True)
        assert not any("INSERT" in str(call.args[0]) for call in svc.db.execute.await_args_list)
    asyncio.run(verify())


def test_copy_access_checks_only_the_authenticated_session_and_never_grants_access(monkeypatch):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from backend.api import setups_api
    from backend.services.plan_guard import PlanWrite, require_plan_write

    app = FastAPI()
    app.include_router(setups_api.router, prefix="/api")
    path = "/api/plans/copies/access"
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("PLAN_COPY_WRITERS", "owners")
    monkeypatch.delenv("PLAN_COPY_REVIEW_OWNER", raising=False)
    with TestClient(app) as client:
        assert client.get(path).status_code == 401
        for uid in (44, 45):
            app.dependency_overrides[setups_api.get_current_user] = lambda: {"id": uid}
            result = client.get(path, params={"user_id": 88, "owner": 88})
            assert result.status_code == 200
            assert result.json() == {"copy_plans": True}
            assert result.headers["cache-control"] == "private, no-store"
            require_plan_write(PlanWrite.COPY, uid)

        monkeypatch.setenv("PLAN_COPY_WRITERS", "")
        assert client.get(path, params={"copy_plans": True}).json() == {"copy_plans": False}
        with pytest.raises(HTTPException) as denied:
            require_plan_write(PlanWrite.COPY, 45)
        assert denied.value.status_code == 403
