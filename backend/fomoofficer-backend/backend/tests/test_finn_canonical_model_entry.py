"""Ordinary coaching enters Main before language-derived legacy terminals."""

import asyncio
import json
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_run_service import requests_execution_capability_question
from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService
from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_responses_loop import FinnResponsesProposalHandoff, FinnResponsesError
from backend.domain.finn_dca_plan_contract import dca_automation_capabilities
from backend.domain.entry_signal import entry_signal_capabilities
from backend.services.finn_v2_canonical_entry_state import canonical_entry_state as real_canonical_entry_state


READ_ONLY_PLAN_QUESTION = (
    "Koop of wacht volgens mijn opgeslagen AAPL-plan en het laatste botbesluit? "
    "Geef geen order, lees alleen."
)
CAPABILITY_QUESTION = "Kan mijn opgeslagen AAPL-plan dit automatisch uitvoeren?"
OWNER_STATE = {"previous_contract": None, "open_proposals": []}


@pytest.fixture(autouse=True)
def _mock_owner_state_for_dispatch_units(monkeypatch):
    # These dispatch units use minimal session fakes; the SQL/PG fingerprint
    # has its own integration gate and must never be inferred from a fake.
    from backend.services import finn_v2_canonical_entry_state as state_module
    monkeypatch.setattr(state_module, "canonical_entry_state",
                        AsyncMock(return_value=OWNER_STATE))


@pytest.mark.parametrize("message", [READ_ONLY_PLAN_QUESTION, CAPABILITY_QUESTION])
def test_language_classifier_cannot_veto_ordinary_main(message):
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    if message == READ_ONLY_PLAN_QUESTION:
        assert facts.financial_execution_intent is True  # Baseline C3 classifier witness.
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={}, facts=facts, model_led_coach=True,
    )


def test_capability_question_is_still_an_ordinary_main_choice():
    assert requests_execution_capability_question(CAPABILITY_QUESTION, {})
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=CAPABILITY_QUESTION, context={}, facts=None, model_led_coach=True,
    )


@pytest.mark.parametrize("context", [
    {},
    {"open_proposal_id": "owner-card"},
    {"active_guided_operation": {"status": "collecting", "operation_id": "create_setup",
                                  "missing_required_inputs": ["name"]}},
])
def test_ordinary_question_reaches_native_main_with_draft_context(context):
    front = FinnResponsesFrontDoor.__new__(FinnResponsesFrontDoor)
    front.model_led_coach = True
    front.user_id = 7
    front._run_native_read = AsyncMock(return_value="original-main-result")
    front._run = AsyncMock(return_value="legacy-result")
    result = asyncio.run(front.run(message=READ_ONLY_PLAN_QUESTION,
                                   conversation_context=context))
    assert result == "original-main-result"
    front._run_native_read.assert_awaited_once()
    front._run.assert_not_awaited()


def test_shared_proposal_snapshot_is_rechecked_under_owner_lock(monkeypatch):
    expected = {"active_guided_operation": {
        "status": "collecting", "operation_id": "create_setup",
        "collected_inputs": {"name": "My setup"}, "missing_required_inputs": ["timeframe"],
    }}
    service = FinnV2OrchestratorService.__new__(FinnV2OrchestratorService)
    service.session = object()
    row = SimpleNamespace(last_run_id="current-run", context_json=expected.copy())
    service.conversations = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=row))
    service.runtime_contracts = SimpleNamespace(get_latest_for_conversation=AsyncMock(return_value=None))
    service._load_continuation_context = AsyncMock(return_value=expected.copy())
    snapshot = {"owner_user_id": 7, "conversation_id": "owner-conversation",
                "run_id": "current-run", "message": "My setup is Growth.",
                "context": expected.copy(), "navigation": expected.copy(),
                "owner_state": OWNER_STATE}
    asyncio.run(service._lock_responses_proposal_handoff(
        conversation_id="owner-conversation", user_id=7, run_id="current-run",
        native_entry_snapshot=snapshot, message="My setup is Growth.",
    ))
    assert service.conversations.get_by_id_for_user.await_args.kwargs == {
        "conversation_id": "owner-conversation", "user_id": 7,
        "for_update": True, "populate_existing": True,
    }
    from backend.services import finn_v2_canonical_entry_state as state_module
    changed_owner_state = {"previous_contract": None, "open_proposals": [{
        "id": "new-open-card", "status": "pending_confirmation",
    }]}
    monkeypatch.setattr(state_module, "canonical_entry_state",
                        AsyncMock(return_value=changed_owner_state))
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(service._lock_responses_proposal_handoff(
            conversation_id="owner-conversation", user_id=7, run_id="current-run",
            native_entry_snapshot=snapshot, message="My setup is Growth.",
        ))
    monkeypatch.setattr(state_module, "canonical_entry_state",
                        AsyncMock(return_value=OWNER_STATE))
    row.context_json = {"active_guided_operation": {
        **expected["active_guided_operation"], "collected_inputs": {"name": "Other setup"},
    }}
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(service._lock_responses_proposal_handoff(
            conversation_id="owner-conversation", user_id=7, run_id="current-run",
            native_entry_snapshot=snapshot, message="My setup is Growth.",
        ))
    row.last_run_id = "newer-run"
    row.context_json = expected
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(service._lock_responses_proposal_handoff(
            conversation_id="owner-conversation", user_id=7, run_id="current-run",
            native_entry_snapshot=snapshot, message="My setup is Growth.",
        ))
    row.last_run_id = "current-run"
    service._load_continuation_context = AsyncMock(return_value={
        "active_guided_operation": {
            **expected["active_guided_operation"], "collected_inputs": {"name": "Changed parent"},
        },
    })
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(service._lock_responses_proposal_handoff(
            conversation_id="owner-conversation", user_id=7, run_id="current-run",
            native_entry_snapshot=snapshot, message="My setup is Growth.",
        ))


def test_owner_state_reads_proposal_and_parent_contract_fresh_nowait():
    from sqlalchemy.dialects import postgresql

    class Rows:
        def __init__(self, rows):
            self.rows = rows

        def scalars(self):
            return self

        def first(self):
            return self.rows[0] if self.rows else None

        def all(self):
            return self.rows

    class Session:
        def __init__(self):
            self.queries = []

        async def execute(self, query):
            self.queries.append(query)
            return Rows([])

    session = Session()
    assert asyncio.run(real_canonical_entry_state(
        session, user_id=7, conversation_id="owner-chat", run_id="current-run",
        lock=True,
    )) == OWNER_STATE
    assert len(session.queries) == 2
    for query in session.queries:
        compiled = str(query.compile(dialect=postgresql.dialect()))
        assert "FOR UPDATE" in compiled and "NOWAIT" in compiled
        assert query.get_execution_options()["populate_existing"] is True


@pytest.mark.parametrize("message", [READ_ONLY_PLAN_QUESTION, CAPABILITY_QUESTION])
def test_visible_worker_enters_main_before_legacy_semantic_terminals(monkeypatch, message):
    from backend.services import finn_v2_run_service as service_module
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository

    events = []
    run = SimpleNamespace(message=message, conversation_id="owner-chat", status="planned")

    @asynccontextmanager
    async def session_factory():
        class Session:
            async def commit(self):
                return None
        yield Session()

    async def get_run(self, *, run_id, user_id):
        return run

    async def transition(self, run_id, user_id, *, next_status, **kwargs):
        events.append(("transition", next_status))

    class Admission:
        def matches(self, **kwargs):
            return kwargs["response"].text == "Original Main answer."

    async def prepare(cls, *, run_id, user_id, selector_started, selection_ready):
        selector_started.set()
        selection_ready.set()
        events.append("main")
        return FinnResponsesFrontDoorResult(
            response=FinnResponsesResult("Original Main answer.", "main-response", (), "free_text"),
            proposal_analysis=None, locale="nl", model_owned_read_admission=Admission(),
        )

    async def publish(self, **kwargs):
        events.append(("publish", kwargs["answer"].text, kwargs["verifier_ran"]))

    async def forbidden(cls, **kwargs):
        pytest.fail("legacy semantic preparation ran before Main")

    monkeypatch.setattr(service_module, "async_session_factory", session_factory)
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", get_run)
    monkeypatch.setattr(service_module.FinnV2RunService, "_is_visible_run", staticmethod(lambda row: True))
    monkeypatch.setattr(service_module.FinnV2RunService, "persist_transition", transition)
    monkeypatch.setattr(service_module.FinnV2RunService, "prepare_canonical_model_turn", classmethod(prepare))
    monkeypatch.setattr(service_module.FinnV2RunService, "prepare_responses_turn", classmethod(forbidden))
    monkeypatch.setattr(service_module.FinnV2RunService, "complete_responses_read", publish)
    monkeypatch.setattr(service_module, "_explain_execution_capability", AsyncMock(
        side_effect=AssertionError("limited capability model ran")))
    asyncio.run(service_module.FinnV2RunService.run_foundation_lifecycle_owned(
        run_id="current-run", user_id=7,
    ))
    assert events == [("transition", "queued"), ("transition", "collecting"),
                      ("transition", "planned"), "main", ("publish", "Original Main answer.", False)]


@pytest.mark.parametrize("context", [
    {}, {"open_proposal_id": "owner-card"},
    {"active_guided_operation": {"status": "collecting", "operation_id": "create_setup",
                                  "missing_required_inputs": ["name"]}},
])
@pytest.mark.parametrize("feature_mode", ["visible", "visible_readonly"])
@pytest.mark.parametrize("preceding_run_id", [None, "run-B"])
def test_canonical_prepare_passes_original_question_and_preserves_draft(
    monkeypatch, context, feature_mode, preceding_run_id,
):
    from backend.services import finn_v2_run_service as service_module
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository

    run = SimpleNamespace(id="current-run", status="planned", conversation_id="owner-chat",
                          message=READ_ONLY_PLAN_QUESTION, created_at=datetime.now(timezone.utc),
                          client_context_json={}, workspace_hints_json={}, feature_mode=feature_mode)
    row = SimpleNamespace(last_run_id="current-run", context_json=context.copy())
    seen = []

    @asynccontextmanager
    async def session_factory():
        class Session:
            async def get(self, *_args):
                return SimpleNamespace(ai_preferences={})

            async def commit(self):
                return None
        yield Session()

    class Admission:
        def private_measurement(self):
            return {"source_count": 0}

    class Front:
        def __init__(self, **_kwargs):
            pass

        async def run(self, **kwargs):
            seen.append(kwargs)
            return FinnResponsesFrontDoorResult(
                response=FinnResponsesResult(
                    "Original Main answer.", "main-response", (), "free_text",
                    model_led_coach=True,
                ), proposal_analysis=None, locale="nl",
                model_owned_read_admission=Admission(),
                native_entry_snapshot=kwargs["native_entry_snapshot"],
            )

    monkeypatch.setattr(service_module, "async_session_factory", session_factory)
    monkeypatch.setattr(service_module.openai_client, "async_client", object())
    monkeypatch.setattr(service_module, "FinnResponsesFrontDoor", Front)
    monkeypatch.setattr(service_module, "_owner_visible_turns", AsyncMock(return_value=((), None)))
    monkeypatch.setattr(service_module, "_confirmed_strategy_read_reference", lambda **_kwargs: None)
    monkeypatch.setattr(service_module, "_capability_turn_locale", lambda *_args: "nl")
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", AsyncMock(return_value=run))
    monkeypatch.setattr(FinnV2ConversationRepository, "get_by_id_for_user", AsyncMock(return_value=row))
    monkeypatch.setattr(service_module.FinnV2RunService, "_is_visible_run", staticmethod(lambda _row: True))
    monkeypatch.setattr(FinnV2OrchestratorService, "_load_continuation_context",
                        AsyncMock(return_value=context.copy()))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation",
                        AsyncMock(return_value=None))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_preceding_read_turn",
                        AsyncMock(return_value=(
                            SimpleNamespace(run_id=preceding_run_id, user_id=7,
                                            conversation_id="owner-chat")
                            if preceding_run_id else None)))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_phase_timestamp", AsyncMock())
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_responses_exchange", AsyncMock())
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "carry_guided_draft_through_read", AsyncMock())
    asyncio.run(service_module.FinnV2RunService.prepare_canonical_model_turn(
        run_id="current-run", user_id=7,
        selector_started=asyncio.Event(), selection_ready=asyncio.Event(),
    ))
    assert len(seen) == 1
    assert seen[0]["message"] == READ_ONLY_PLAN_QUESTION
    assert seen[0]["conversation_context"] == context
    assert seen[0]["proposal_capability"] is (feature_mode == "visible")
    assert seen[0]["native_entry_snapshot"] == {
        "owner_user_id": 7, "conversation_id": "owner-chat", "run_id": "current-run",
        "message": READ_ONLY_PLAN_QUESTION,
        "context": context, "navigation": context, "owner_state": OWNER_STATE,
        "immediate_preceding_run_id": preceding_run_id,
    }
    assert row.context_json == context
    FinnV2RuntimeContractRepository.carry_guided_draft_through_read.assert_not_awaited()


def test_native_sdk_sees_original_question_draft_and_uniform_platform_facts():
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id="main-1", status="completed",
                                   output_text="Original Main answer.", output=[])

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=7, run_id="current-run", model_led_coach=True,
    )
    result = asyncio.run(front.run(
        message=CAPABILITY_QUESTION,
        conversation_context={"active_guided_operation": {
            "status": "collecting", "operation_id": "create_setup",
            "missing_required_inputs": ["name"],
        }}, locale="nl",
    ))
    assert result.response.text == "Original Main answer."
    assert result.model_owned_read_admission is not None
    assert len(responses.requests) == 1
    request = responses.requests[0]
    assert any(item.get("role") == "user" and item.get("content") == CAPABILITY_QUESTION
               for item in request["input"])
    assert json.dumps(dca_automation_capabilities(), ensure_ascii=False) in request["instructions"]
    assert json.dumps(entry_signal_capabilities(), ensure_ascii=False) in request["instructions"]
    assert request["tool_choice"] == "auto"


def test_readonly_feature_mode_never_offers_or_executes_legal_proposal_frame():
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id="wrong-proposal", status="completed", output_text="",
                                   output=[SimpleNamespace(
                                       type="function_call", call_id="wrong-call",
                                       name="begin_existing_proposal",
                                       arguments=json.dumps({"operation_id": "create_setup"}),
                                   )])

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=7, run_id="readonly-run", model_led_coach=True,
    )
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(
            message="Maak een setup voor BTC.", conversation_context={},
            proposal_capability=False,
        ))
    assert "begin_existing_proposal" not in {
        tool["name"] for tool in responses.requests[0]["tools"]
    }


def test_main_update_strategy_choice_carries_only_registry_operation():
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id="main-update", status="completed", output_text="",
                                   output=[SimpleNamespace(
                                       type="function_call", call_id="update-choice",
                                       name="begin_existing_proposal",
                                       arguments=json.dumps({"operation_id": "update_strategy"}),
                                   )])

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=21, run_id="owner-update", model_led_coach=True,
    )
    selected = object()
    front._run_existing_proposal_handoff = AsyncMock(return_value=selected)
    result = asyncio.run(front.run(
        message="Update that strategy and set the base amount to 120 euro.",
        conversation_context={"previous_action_result": {
            "owner_user_id": 21, "result_status": "succeeded",
            "operation_id": "create_strategy", "entity_type": "strategy",
            "entity_id": "52", "parent_entity_type": "setup", "parent_entity_id": "42",
        }},
    ))
    assert result is selected
    handoff = front._run_existing_proposal_handoff.await_args.kwargs["handoff"]
    assert handoff.operation_id == "update_strategy"
    assert responses.requests[0]["tool_choice"] == "auto"
    schema = next(tool for tool in responses.requests[0]["tools"]
                  if tool["name"] == "begin_existing_proposal")["parameters"]
    assert set(schema["properties"]) == {"operation_id", "reference_source"}
    assert schema["properties"]["reference_source"]["enum"] == [
        "user_request", "available_followup",
    ]
    assert "strategy_id" not in schema["properties"]
    assert "base_amount" not in schema["properties"]


@pytest.mark.parametrize("state_change,denied", [
    ("none", False), ("open_card", True), ("other_operation", True),
    ("newer_run", True),
])
def test_main_cancel_choice_reenters_actual_unsaved_collector_only_for_fresh_draft(
        monkeypatch, state_change, denied):
    from backend.services import finn_v2_responses_front_door as front_module
    from backend.services import finn_v2_canonical_entry_state as state_module
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    from backend.services.finn_v2_responses_proposal_selection import FinnResponsesProposalSelection

    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return SimpleNamespace(id="main-cancel", status="completed", output_text="",
                                   output=[SimpleNamespace(
                                       type="function_call", call_id="cancel-choice",
                                       name="begin_existing_proposal",
                                       arguments=json.dumps({"operation_id": "create_manual_trade_plan"}),
                                   )])

    @asynccontextmanager
    async def session_factory():
        yield SimpleNamespace(commit=AsyncMock())

    proposals = FinnResponsesProposalSelection()
    contract = proposals.registry.require_supported("create_manual_trade_plan")
    guided = proposals.states.resolve(
        contract=contract, message="Zet een tradeplan voor BTC klaar",
        explicit_asset="BTC", conversation_context={},
    ).dict()
    guided.update({"status": "collecting", "missing_required_inputs": ["setup_id"],
                   "next_missing_input": "setup_id", "open_proposal_id": None})
    context = {"active_guided_operation": guided}
    current_context = ({"active_guided_operation": {**guided, "operation_id": "update_bot"}}
                       if state_change == "other_operation" else context)
    open_state = ({"previous_contract": None, "open_proposals": [{"id": "owner-card"}]}
                  if state_change == "open_card" else OWNER_STATE)
    monkeypatch.setattr(state_module, "canonical_entry_state", AsyncMock(return_value=open_state))
    monkeypatch.setattr(FinnV2ConversationRepository, "get_by_id_for_user", AsyncMock(
        return_value=SimpleNamespace(
            last_run_id="newer-run" if state_change == "newer_run" else "current-run",
            context_json=context,
        )))
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", AsyncMock(
        return_value=SimpleNamespace(feature_mode="visible")))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation",
                        AsyncMock(return_value=None))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_responses_progress", AsyncMock())
    monkeypatch.setattr(FinnV2OrchestratorService, "_load_continuation_context",
                        AsyncMock(return_value=current_context))
    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session_factory=session_factory,
        user_id=7, run_id="current-run", conversation_id="owner-chat",
        model_led_coach=True,
    )
    snapshot = {"owner_user_id": 7, "conversation_id": "owner-chat",
                "run_id": "current-run", "message": "annuleer",
                "context": context, "navigation": context,
                "owner_state": open_state}
    if denied:
        with pytest.raises(FinnResponsesError, match=(
                "guided_draft_cancel_unavailable" if state_change == "open_card"
                else "proposal_handoff_state_changed")):
            asyncio.run(front.run(
                message="annuleer", conversation_context=context,
                native_entry_snapshot=snapshot,
            ))
    else:
        result = asyncio.run(front.run(
            message="annuleer", conversation_context=context,
            native_entry_snapshot=snapshot,
        ))
        assert result.shared_main_proposal_handoff is True
        assert result.proposal_analysis.request_plan.operation_state["status"] == "cancelled"
        assert result.proposal_analysis.request_plan.operation_state["open_proposal_id"] is None
        assert result.response.text == "Het open concept is geannuleerd. Er is niets opgeslagen."
    assert len(responses.requests) == 1


def test_main_update_strategy_handoff_reaches_actual_owner_bound_collector(monkeypatch):
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog

    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            index = len(self.requests)
            if index == 1:
                output = [SimpleNamespace(
                    type="function_call", call_id="main-choice",
                    name="begin_existing_proposal",
                    arguments=json.dumps({"operation_id": "update_strategy"}),
                )]
            else:
                output = [SimpleNamespace(type="message", content=[
                    SimpleNamespace(type="output_text", text="Review the €120 change before saving."),
                ])]
            return SimpleNamespace(
                id=f"round-{index}", status="completed", output=output,
                output_text="Review the €120 change before saving." if index > 1 else "",
            )

    @asynccontextmanager
    async def session_factory():
        yield SimpleNamespace(commit=AsyncMock())

    action = {
        "owner_user_id": 21, "result_status": "succeeded",
        "operation_id": "create_strategy", "entity_type": "strategy",
        "entity_id": "52", "canonical_name": "ETH Strategy",
        "parent_entity_type": "setup", "parent_entity_id": "42",
    }
    context = {"previous_action_result": action}
    monkeypatch.setattr(FinnV2ConversationRepository, "get_by_id_for_user", AsyncMock(
        return_value=SimpleNamespace(last_run_id="owner-update", context_json=context)))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_responses_progress", AsyncMock())
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation",
                        AsyncMock(return_value=None))
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user",
                        AsyncMock(return_value=SimpleNamespace(feature_mode="visible")))
    monkeypatch.setattr(FinnV2OrchestratorService, "_load_continuation_context",
                        AsyncMock(return_value=context.copy()))
    provider = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=session_factory,
        user_id=21, run_id="owner-update", conversation_id="owner-chat",
        model_led_coach=True,
    )
    actual_collector = front.proposals.from_call
    collector_calls = []

    def collect_with_actual_contract(**kwargs):
        collector_calls.append(kwargs)
        return actual_collector(**kwargs)

    monkeypatch.setattr(front.proposals, "from_call", collect_with_actual_contract)
    question = "Update that strategy and set the base amount to 120 euro."
    snapshot = {"owner_user_id": 21, "conversation_id": "owner-chat",
                "run_id": "owner-update", "message": question,
                "context": context.copy(), "navigation": context.copy(),
                "owner_state": OWNER_STATE}
    result = asyncio.run(front.run(
        message=question, conversation_context=context, native_entry_snapshot=snapshot,
        previous_response=None, prior_visible_turns=(), workspace_hints={},
        workspace_context={}, confirmed_strategy_reference=None,
        proposal_capability=True, verified_asset="ETH", locale="en",
    ))
    assert result.shared_main_proposal_handoff is True
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"]["strategy_id"] == 52
    assert state["collected_inputs"]["changed_fields"]["base_amount"] == 120
    assert result.proposal_analysis.request_plan.selector_source == "responses_tool_call"
    assert result.native_entry_snapshot == snapshot
    assert len(provider.requests) == 1
    assert len(collector_calls) == 1
    assert collector_calls[0]["call"].operation_id == "update_strategy"
    assert collector_calls[0]["message"] == question
    assert provider.requests[0]["input"][-1]["content"] == question


@pytest.mark.parametrize("capability,feature_mode", [
    (False, "visible"), (True, "visible_readonly"),
])
def test_native_handoff_cannot_bypass_server_proposal_capability(
        monkeypatch, capability, feature_mode):
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository

    @asynccontextmanager
    async def session_factory():
        yield object()

    question = "Maak een setup voor BTC/USDT."
    snapshot = {"owner_user_id": 7, "conversation_id": "owner-chat",
                "run_id": "owner-run", "message": question,
                "context": {}, "navigation": {}, "owner_state": OWNER_STATE}
    front = FinnResponsesFrontDoor.__new__(FinnResponsesFrontDoor)
    front.user_id = 7
    front.run_id = "owner-run"
    front.conversation_id = "owner-chat"
    front.reads = SimpleNamespace(session_factory=session_factory)
    front._run = AsyncMock()
    owner_read = AsyncMock(return_value=SimpleNamespace(feature_mode=feature_mode))
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", owner_read)
    conversation_read = AsyncMock()
    monkeypatch.setattr(FinnV2ConversationRepository, "get_by_id_for_user", conversation_read)
    with pytest.raises(FinnResponsesError, match="proposal_handoff_capability_denied"):
        asyncio.run(front._run_existing_proposal_handoff(
            handoff=FinnResponsesProposalHandoff("create_setup", "main-choice", (), 2, 2),
            original_kwargs={"message": question, "conversation_context": {},
                "native_entry_snapshot": snapshot, "proposal_capability": capability},
        ))
    front._run.assert_not_awaited()
    conversation_read.assert_not_awaited()
    if capability:
        owner_read.assert_awaited_once()
    else:
        owner_read.assert_not_awaited()


@pytest.mark.parametrize("active_operation,accepted", [
    ("create_setup", True), ("update_bot", False),
])
def test_existing_collector_handoff_requires_same_fresh_pending_operation(
        monkeypatch, active_operation, accepted):
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository

    @asynccontextmanager
    async def session_factory():
        yield object()

    context = {"active_guided_operation": {
        "status": "collecting", "operation_id": active_operation,
        "contract_version": "v1", "collected_inputs": {"symbol": "BTC"},
        "missing_required_inputs": ["name"], "next_missing_input": "name",
    }}
    row = SimpleNamespace(last_run_id="current-run", context_json=context)
    front = FinnResponsesFrontDoor.__new__(FinnResponsesFrontDoor)
    front.user_id = 7
    front.run_id = "current-run"
    front.conversation_id = "owner-chat"
    front.reads = SimpleNamespace(session_factory=session_factory)
    front.proposals = SimpleNamespace(registry=SimpleNamespace(
        require_supported=lambda _operation: SimpleNamespace(version="v1")))
    front._run = AsyncMock(return_value=FinnResponsesFrontDoorResult(
        response=FinnResponsesResult("Review the draft.", "action-result", (), "free_text"),
        proposal_analysis=SimpleNamespace(request_plan=SimpleNamespace(
            operation_id="create_setup", selector_source="responses_tool_call",
            operation_contract_version="v1")),
    ))
    monkeypatch.setattr(FinnV2ConversationRepository, "get_by_id_for_user",
                        AsyncMock(return_value=row))
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user",
                        AsyncMock(return_value=SimpleNamespace(feature_mode="visible")))
    monkeypatch.setattr(FinnV2OrchestratorService, "_load_continuation_context",
                        AsyncMock(return_value=context.copy()))
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation",
                        AsyncMock(return_value=None))
    snapshot = {"owner_user_id": 7, "conversation_id": "owner-chat",
                "run_id": "current-run", "message": "Mijn setup heet Groei.",
                "context": context.copy(),
                "navigation": context.copy(), "owner_state": OWNER_STATE}
    handoff = FinnResponsesProposalHandoff("create_setup", "main-choice", (), 2, 2)
    args = {"message": "Mijn setup heet Groei.", "conversation_context": context,
            "native_entry_snapshot": snapshot}
    if accepted:
        result = asyncio.run(front._run_existing_proposal_handoff(
            handoff=handoff, original_kwargs=args,
        ))
        assert result.shared_main_proposal_handoff is True
        assert result.native_entry_snapshot == snapshot
        assert front._run.await_args.kwargs["server_selected_operation_id"] == "create_setup"
        assert front._run.await_args.kwargs["server_verified_unsaved_guided_operation_id"] == "create_setup"
    else:
        with pytest.raises(FinnResponsesError, match="proposal_handoff_state_changed"):
            asyncio.run(front._run_existing_proposal_handoff(
                handoff=handoff, original_kwargs=args,
            ))
        front._run.assert_not_awaited()


@pytest.mark.parametrize("current_operation,accepted", [
    ("create_setup", True), ("update_bot", False),
])
def test_prior_contract_guided_state_is_revalidated_after_main(
        monkeypatch, current_operation, accepted):
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository

    @asynccontextmanager
    async def session_factory():
        yield object()

    guided = {"status": "collecting", "operation_id": "create_setup",
              "missing_required_inputs": ["name"], "collected_inputs": {"asset": "AAPL"}}
    front = FinnResponsesFrontDoor.__new__(FinnResponsesFrontDoor)
    front.user_id, front.run_id, front.conversation_id = 7, "current-run", "owner-chat"
    front.reads = SimpleNamespace(session_factory=session_factory)
    front.proposals = SimpleNamespace(registry=SimpleNamespace(
        require_supported=lambda _operation: SimpleNamespace(version="v1")))
    front._run = AsyncMock(return_value=FinnResponsesFrontDoorResult(
        response=FinnResponsesResult("Review the draft.", "action-result", (), "free_text"),
        proposal_analysis=SimpleNamespace(request_plan=SimpleNamespace(
            operation_id="create_setup", selector_source="responses_tool_call",
            operation_contract_version="v1")),
    ))
    monkeypatch.setattr(FinnV2ConversationRepository, "get_by_id_for_user",
                        AsyncMock(return_value=SimpleNamespace(last_run_id="current-run", context_json={})))
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user",
                        AsyncMock(return_value=SimpleNamespace(feature_mode="visible")))
    monkeypatch.setattr(FinnV2OrchestratorService, "_load_continuation_context",
                        AsyncMock(return_value={}))
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "get_latest_for_conversation",
                        AsyncMock(return_value=SimpleNamespace(state_json={"guided_state": {
                            **guided, "operation_id": current_operation,
                        }})))
    snapshot = {"owner_user_id": 7, "conversation_id": "owner-chat", "run_id": "current-run",
                "message": "Mijn setup heet Groei.", "context": {},
                "navigation": {"active_guided_operation": guided},
                "owner_state": OWNER_STATE}
    call = front._run_existing_proposal_handoff(
        handoff=FinnResponsesProposalHandoff("create_setup", "main-choice", (), 2, 2),
        original_kwargs={"message": "Mijn setup heet Groei.",
                         "native_entry_snapshot": snapshot, "conversation_context": snapshot["navigation"]},
    )
    if accepted:
        result = asyncio.run(call)
        assert result.shared_main_proposal_handoff is True
        assert front._run.await_args.kwargs["conversation_context"]["active_guided_operation"] == guided
    else:
        with pytest.raises(FinnResponsesError, match="proposal_handoff_state_changed"):
            asyncio.run(call)
        front._run.assert_not_awaited()
