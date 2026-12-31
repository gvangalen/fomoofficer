"""Operation-only Main handoff has no target or action input authority."""

import asyncio
import json
from types import SimpleNamespace

import pytest
from unittest.mock import AsyncMock

from backend.services.finn_v2_responses_loop import (
    FinnResponsesError, FinnResponsesLoop, FinnResponsesProposalHandoff,
)
from backend.services.finn_v2_responses_tool_catalog import (
    FinnResponsesToolCatalog, FinnResponsesToolError,
)
from backend.services.finn_v2_responses_front_door import (
    FinnResponsesFrontDoor, FinnResponsesFrontDoorResult, _read_only_tool_mode,
)
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
from backend.domain.finn_v2_operation_registry import FinnV2OperationRegistry
from backend.services.finn_v2_operation_state_service import FinnV2OperationStateService


def _call(call_id, name, arguments):
    return SimpleNamespace(type="function_call", call_id=call_id, name=name,
                           arguments=json.dumps(arguments))


def _response(response_id, *calls):
    return SimpleNamespace(id=response_id, status="completed", output_text="",
                           output=list(calls))


class _Provider:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.responses.pop(0)


def test_pending_guided_slot_outweighs_inferred_read_only_tool_filter():
    # The owned action draft asks for profile_fields. Its declarative answer
    # can be classified as READ, but that cannot remove the only guided tool.
    assert _read_only_tool_mode(
        inferred_read_only=True, pending_operation="save_trader_profile",
        explicit_discussion_only=False, guided_draft_question=False,
        unsupported_pair=False, server_selected_operation=False,
    ) is False
    provider = _Provider(SimpleNamespace(
        id="answer-1", status="completed", output_text="Ik vraag om je profielkeuze.",
        output=[SimpleNamespace(type="message", content=[
            SimpleNamespace(type="output_text", text="Ik vraag om je profielkeuze."),
        ])],
    ))
    asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=provider),
        executor=AsyncMock(), catalog=FinnResponsesToolCatalog(),
    ).run(message="Ik ben beginner en wil vermogen opbouwen met periodieke inleg.",
          instructions="FINN", model_led_coach=True,
          guided_operation_id="save_trader_profile",
          read_only_turn=_read_only_tool_mode(
              inferred_read_only=True, pending_operation="save_trader_profile",
              explicit_discussion_only=False, guided_draft_question=False,
              unsupported_pair=False, server_selected_operation=False,
          )))
    assert [item["name"] for item in provider.requests[0]["tools"]] == [
        "save_trader_profile_proposal",
    ]
    assert provider.requests[0]["tool_choice"] == {
        "type": "function", "name": "save_trader_profile_proposal",
    }


@pytest.mark.parametrize("overrides", [
    {"pending_operation": None},
    {"explicit_discussion_only": True},
    {"guided_draft_question": True},
    {"unsupported_pair": True},
])
def test_guided_slot_does_not_override_an_explicit_read_boundary(overrides):
    arguments = dict(
        inferred_read_only=True, pending_operation="save_trader_profile",
        explicit_discussion_only=False, guided_draft_question=False,
        unsupported_pair=False, server_selected_operation=False,
    )
    arguments.update(overrides)
    assert _read_only_tool_mode(**arguments) is True


def test_profile_slot_followup_keeps_the_registered_guided_tool(monkeypatch):
    from backend.services import finn_v2_responses_front_door as front_module

    class _Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class _Progress:
        def __init__(self, _session):
            pass

        async def record_responses_progress(self, **_kwargs):
            return None

    message = "Ik ben beginner en wil vermogen opbouwen met periodieke inleg."
    provider = _Provider(
        _response("guided-1", _call("proposal", "save_trader_profile_proposal", {
            "operation_id": "save_trader_profile", "draft_intent": "new",
            "inputs": {"profile_fields": {"trader_context": message}},
        })),
        SimpleNamespace(id="guided-2", status="completed", output_text="Controleer dit voorstel.",
                        output=[SimpleNamespace(type="message", content=[
                            SimpleNamespace(type="output_text", text="Controleer dit voorstel."),
                        ])]),
    )
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=_Session,
        user_id=7, run_id="run-2", conversation_id="conversation-1",
        model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    guided = {
        "status": "collecting", "operation_id": "save_trader_profile",
        "contract_version": "2026-08-23.operation-contracts.v1",
        "collected_inputs": {}, "missing_required_inputs": ["profile_fields"],
        "next_missing_input": "profile_fields",
    }
    result = asyncio.run(front._run(
        message=message, instructions="FINN", verified_asset=None,
        conversation_context={"active_guided_operation": guided}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_id == "save_trader_profile"
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"]["profile_fields"] == {"trader_context": message}
    assert state["missing_required_inputs"] == []
    assert provider.requests[0]["tool_choice"] == {
        "type": "function", "name": "save_trader_profile_proposal",
    }
    assert [item["name"] for item in provider.requests[0]["tools"]] == [
        "save_trader_profile_proposal",
    ]


def test_ordinary_pending_profile_slot_keeps_enums_but_not_invented_free_text():
    contract = FinnV2OperationRegistry().require_supported("save_trader_profile")
    context = {"active_guided_operation": {
        "status": "collecting", "operation_id": "save_trader_profile",
        "contract_version": contract.version, "collected_inputs": {},
        "missing_required_inputs": ["profile_fields"],
        "next_missing_input": "profile_fields",
    }}
    service = FinnV2OperationStateService()
    state = service.resolve(
        contract=contract, message="Ik ben beginner.", explicit_asset=None,
        conversation_context=context,
        supplied_inputs={"profile_fields": {
            "experience_levels": ["beginner"],
            "trader_context": "Ik beleg al twintig jaar.",
            "portfolio_goal": "Een doel dat de gebruiker niet noemde.",
        }}, model_tool_inputs=True,
    )
    assert state.collected_inputs["profile_fields"] == {"experience_levels": ["beginner"]}
    free_text_only = service.resolve(
        contract=contract, message="Ik ben beginner.", explicit_asset=None,
        conversation_context=context,
        supplied_inputs={"profile_fields": {"trader_context": "Ik beleg al twintig jaar."}},
        model_tool_inputs=True,
    )
    assert "profile_fields" not in free_text_only.collected_inputs
    assert "profile_fields" in free_text_only.missing_required_inputs


def test_handoff_catalog_has_only_a_registered_operation():
    catalog = FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True)
    definition = next(item for item in catalog.definitions(include_handoff=True)
                      if item["name"] == "begin_existing_proposal")
    assert definition["parameters"]["required"] == ["operation_id", "reference_source"]
    assert set(definition["parameters"]["properties"]) == {
        "operation_id", "reference_source",
    }
    for operation in ("save_trader_profile", "select_asset", "watchlist_add",
                      "watchlist_remove", "create_indicator_configuration",
                      "create_setup", "create_strategy", "update_bot"):
        assert operation in catalog.handoff_operations()
        call = catalog.validate("begin_existing_proposal", {"operation_id": operation})
        assert call.operation_id == operation and call.inputs == {}
    for arguments in ({"operation_id": "confirm_proposal"},
                      {"operation_id": "select_asset", "asset": "AAPL"},
                      {"operation_id": "watchlist_add", "inputs": {"asset": "AAPL"}},
                      {"operation_id": "update_bot", "bot_id": 17}):
        with pytest.raises(FinnResponsesToolError):
            catalog.validate("begin_existing_proposal", arguments)
    with pytest.raises(FinnResponsesToolError):
        FinnResponsesToolCatalog(individual_proposals=True).validate(
            "begin_existing_proposal", {"operation_id": "select_asset"},
        )


def test_handoff_stops_outer_main_without_a_publishable_answer():
    provider = _Provider(_response("main-1", _call(
        "choose", "begin_existing_proposal", {"operation_id": "watchlist_add"},
    )))
    calls = []

    async def execute(call):
        calls.append(call)
        return {"status": "handoff", "operation_id": call.operation_id}

    result = asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=provider), executor=execute,
        catalog=FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True),
    ).run(message="Voeg AAPL toe aan mijn watchlist.", instructions="FINN",
          model_led_coach=True, read_only_turn=True, native_read_turn=True,
          native_proposal_choice=True))
    assert isinstance(result, FinnResponsesProposalHandoff)
    assert result.operation_id == "watchlist_add"
    assert result.response_id == "main-1"
    assert (result.remaining_tool_rounds, result.remaining_tool_calls) == (4, 9)
    assert len(provider.requests) == 1
    assert len(calls) == 1 and calls[0].inputs == {}


def test_mixed_proposal_frame_rejected_before_any_executor_call():
    provider = _Provider(_response(
        "main-1",
        _call("choose", "begin_existing_proposal", {"operation_id": "watchlist_add"}),
        _call("read", "get_active_asset_context", {}),
    ))
    calls = []

    async def execute(call):
        calls.append(call)
        return {"status": "completed", "results": []}

    with pytest.raises(FinnResponsesError, match="responses_mixed_proposal_frame"):
        asyncio.run(FinnResponsesLoop(
            client=SimpleNamespace(responses=provider), executor=execute,
            catalog=FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True),
        ).run(message="Voeg AAPL toe aan mijn watchlist.", instructions="FINN",
              model_led_coach=True, read_only_turn=True, native_read_turn=True,
              native_proposal_choice=True))
    assert calls == []


def test_read_only_request_cannot_call_unoffered_handoff():
    provider = _Provider(_response("main-1", _call(
        "choose", "begin_existing_proposal", {"operation_id": "watchlist_add"},
    )))
    calls = []

    async def execute(call):
        calls.append(call)
        return {"status": "handoff"}

    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(FinnResponsesLoop(
            client=SimpleNamespace(responses=provider), executor=execute,
            catalog=FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True),
        ).run(message="Toon mijn watchlist. Lees alleen.", instructions="FINN",
              model_led_coach=True, read_only_turn=True, native_read_turn=True,
              native_proposal_choice=False))
    assert not calls
    assert "begin_existing_proposal" not in {
        item["name"] for item in provider.requests[0]["tools"]
    }


def test_completed_owner_read_can_precede_one_later_operation_choice():
    provider = _Provider(
        _response("main-1", _call("read", "get_active_asset_context", {})),
        _response("main-2", _call("choose", "begin_existing_proposal",
                                  {"operation_id": "watchlist_add"})),
    )
    seen = []

    async def execute(call):
        seen.append(call.name)
        return ({"status": "handoff", "operation_id": call.operation_id}
                if call.name == "begin_existing_proposal"
                else {"status": "completed", "results": []})

    result = asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=provider), executor=execute,
        catalog=FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True),
    ).run(message="Lees mijn watchlist en voeg AAPL toe.", instructions="FINN",
          model_led_coach=True, read_only_turn=True, native_read_turn=True,
          native_proposal_choice=True))
    assert isinstance(result, FinnResponsesProposalHandoff)
    assert seen == ["get_active_asset_context", "begin_existing_proposal"]
    assert len(result.tool_trace) == 2


@pytest.mark.parametrize("context", [
    {"open_proposal_id": "proposal-1"},
    {"active_guided_operation": {"operation_id": "create_setup"}},
    {"proposal_revision": {"operation_id": "update_bot"}},
])
def test_short_text_reply_does_not_confirm_or_bypass_main(context):
    message = "ja"
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context=context, facts=facts, model_led_coach=True,
    ) is True


def test_verified_immediate_action_parent_is_context_for_main_and_existing_collector():
    context = {
        "strict_immediate_action_lineage": True,
        "immediate_previous_action_result": {
            "owner_user_id": 7, "result_status": "succeeded",
            "operation_id": "create_setup", "entity_id": "17",
        },
        "verified_journey_affirmative": {
            "operation_id": "create_strategy", "setup_id": 17,
        },
    }
    facts = FinnV2RequestPreprocessorService().preprocess(message="ja")
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message="ja", context=context, facts=facts, model_led_coach=True, user_id=7,
    ) is True
    assert FinnResponsesFrontDoor._verified_journey_continuation(context, 7) == (
        "create_strategy", "setup_id", 17,
    )
    for changed in (
        {"strict_immediate_action_lineage": False},
        {"verified_journey_affirmative": {"operation_id": "create_strategy", "setup_id": 18}},
        {"immediate_previous_action_result": {
            **context["immediate_previous_action_result"], "owner_user_id": 8,
        }},
    ):
        assert FinnResponsesFrontDoor._verified_journey_continuation(
            {**context, **changed}, 7,
        ) is None


def test_verified_feed_parent_is_context_for_main_and_existing_collector():
    context = {
        "responses_cursor": {"run_id": "previous-run"},
        "feed_event": {"event_type": "strategy_next_step", "subject_type": "setup",
                       "subject_id": "11"},
        "verified_feed_strategy_affirmative": {
            "operation_id": "create_strategy", "setup_id": 11,
            "source_run_id": "previous-run",
        },
    }
    facts = FinnV2RequestPreprocessorService().preprocess(message="ja")
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message="ja", context=context, facts=facts, model_led_coach=True, user_id=7,
    ) is True
    assert FinnResponsesFrontDoor._verified_feed_continuation(context) == 11
    assert FinnResponsesFrontDoor._verified_feed_continuation({
        **context, "responses_cursor": {"run_id": "older-run"},
    }) is None


def test_unrelated_read_discards_old_journey_marker_and_keeps_native_choice():
    from backend.services.finn_v2_run_service import _verified_affirmative_continuation_message

    context = {
        "strict_immediate_action_lineage": True,
        "immediate_previous_action_result": {
            "owner_user_id": 7, "result_status": "succeeded",
            "operation_id": "create_setup", "entity_id": "17",
        },
        "verified_journey_affirmative": {
            "operation_id": "create_strategy", "setup_id": 17,
        },
        "verified_feed_strategy_affirmative": {
            "operation_id": "create_strategy", "setup_id": 11,
            "source_run_id": "old-run",
        },
    }
    message = "Wat is mijn Paper-saldo?"
    assert asyncio.run(_verified_affirmative_continuation_message(
        object(), context=context, message=message, user_id=7,
        conversation_id="conversation-1",
    )) is None
    assert "verified_journey_affirmative" not in context
    assert "verified_feed_strategy_affirmative" not in context
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context=context, facts=facts, model_led_coach=True, user_id=7,
    ) is True


def test_feed_continuation_clears_coexisting_old_action_marker(monkeypatch):
    from backend.services import finn_v2_run_service as run_service

    context = {
        "verified_journey_affirmative": {"operation_id": "create_bot", "strategy_id": 9},
        "verified_feed_strategy_affirmative": {"operation_id": "create_strategy", "setup_id": 11},
    }

    async def feed(_session, *, context, **_kwargs):
        context["verified_feed_strategy_affirmative"] = {
            "operation_id": "create_strategy", "setup_id": 11,
        }
        return "Prepare the owner-verified feed strategy."

    async def skipped_journey(*_args, **_kwargs):
        raise AssertionError("the feed continuation already selected this turn")

    monkeypatch.setattr(run_service, "_verified_feed_strategy_affirmative_message", feed)
    monkeypatch.setattr(run_service, "_verified_journey_affirmative_message", skipped_journey)
    result = asyncio.run(run_service._verified_affirmative_continuation_message(
        object(), context=context, message="ja", user_id=7,
        conversation_id="conversation-1",
    ))
    assert result == "Prepare the owner-verified feed strategy."
    assert "verified_journey_affirmative" not in context
    assert context["verified_feed_strategy_affirmative"]["setup_id"] == 11


def test_front_door_handoff_uses_fresh_owner_state_and_existing_action_route(monkeypatch):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module
    from backend.services import finn_v2_responses_front_door as front_module

    class _Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class _Progress:
        def __init__(self, _session):
            pass

        async def record_responses_progress(self, **_kwargs):
            return None

    class _Repo:
        def __init__(self, _session):
            pass

        async def get_by_id_for_user(self, conversation_id, user_id, **_kwargs):
            assert (conversation_id, user_id) == ("conversation-1", 7)
            return SimpleNamespace(last_run_id="run-1", context_json={})

    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", _Repo)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    provider = _Provider(_response("main-1", _call(
        "choose", "begin_existing_proposal", {"operation_id": "watchlist_add"},
    )))
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=_Session,
        user_id=7, run_id="run-1", conversation_id="conversation-1",
        model_led_coach=True,
    )
    selected = SimpleNamespace(
        request_plan=SimpleNamespace(
            operation_id="watchlist_add", selector_source="responses_tool_call",
            operation_contract_version=front.proposals.registry.require_supported("watchlist_add").version,
        ),
    )
    observed = {}

    async def existing_route(**kwargs):
        observed.update(kwargs)
        return FinnResponsesFrontDoorResult(
            FinnResponsesResult("Existing proposal workflow", "action-1", ()),
            selected,
        )

    front._run = existing_route
    result = asyncio.run(front.run(
        message="Voeg AAPL toe aan mijn watchlist.", conversation_context={}, locale="nl",
        preceding_observation={"opaque_read_only": True},
    ))
    assert result.shared_main_proposal_handoff is True
    assert result.proposal_analysis is selected
    assert "preceding_observation" not in observed
    assert observed["server_selected_operation_id"] == "watchlist_add"
    assert observed["server_selected_remaining_tool_rounds"] == 4
    assert observed["server_selected_remaining_tool_calls"] == 9
    assert observed["message"] == "Voeg AAPL toe aan mijn watchlist."


def test_profile_discovery_handoff_keeps_first_main_choice_through_action_contract(monkeypatch):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module
    from backend.services import finn_v2_responses_front_door as front_module

    class _Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class _Repo:
        def __init__(self, _session):
            pass

        async def get_by_id_for_user(self, conversation_id, user_id, **_kwargs):
            assert (conversation_id, user_id) == ("conversation-1", 7)
            return SimpleNamespace(last_run_id="run-1", context_json={})

    class _Progress:
        def __init__(self, _session):
            pass

        async def record_responses_progress(self, **_kwargs):
            pass

    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", _Repo)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    fields = {"experience_levels": ["beginner"],
              "investment_goals_list": ["wealth_building"],
              "trader_types": ["dca_investor"]}
    provider = _Provider(
        _response("main-choice", _call("choose", "begin_existing_proposal",
                                       {"operation_id": "save_trader_profile"})),
        _response("guided-profile", _call("proposal", "save_trader_profile_proposal", {
            "payload": {"operation_id": "save_trader_profile", "draft_intent": "new",
                        "inputs": {"profile_fields": fields}},
        })),
        SimpleNamespace(id="guided-answer", status="completed",
                        output_text="Controleer het profielconcept.",
                        output=[SimpleNamespace(type="message", content=[
                            SimpleNamespace(type="output_text", text="Controleer het profielconcept."),
                        ])]),
    )
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=_Session,
        user_id=7, run_id="run-1", conversation_id="conversation-1", model_led_coach=True,
    )
    alignment = AsyncMock(return_value=False)
    front.relevance_guard = SimpleNamespace(is_relevant=alignment)
    result = asyncio.run(front.run(
        message="Ik ben beginner en wil vermogen opbouwen met periodieke inleg.",
        conversation_context={}, locale="nl",
    ))
    assert result.shared_main_proposal_handoff is True
    assert result.proposal_analysis.request_plan.operation_id == "save_trader_profile"
    assert result.proposal_analysis.request_plan.selector_source == "responses_tool_call"
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"]["profile_fields"] == fields
    assert provider.requests[1]["tool_choice"] == {
        "type": "function", "name": "save_trader_profile_proposal",
    }
    assert len(provider.requests) == 3
    alignment.assert_not_awaited()


def test_legacy_early_read_cannot_complete_a_selected_action(monkeypatch):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module
    from backend.services import finn_v2_responses_front_door as front_module

    class _Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class _Repo:
        def __init__(self, _session):
            pass

        async def get_by_id_for_user(self, *_args, **_kwargs):
            return SimpleNamespace(last_run_id="run-1", context_json={})

    class _Progress:
        def __init__(self, _session):
            pass

        async def record_responses_progress(self, **_kwargs):
            return None

    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", _Repo)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    provider = _Provider(_response("main-1", _call(
        "choose", "begin_existing_proposal", {"operation_id": "select_asset"},
    )))
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=_Session,
        user_id=7, run_id="run-1", conversation_id="conversation-1",
        model_led_coach=True,
    )

    async def early_read(**_kwargs):
        return FinnResponsesFrontDoorResult(
            FinnResponsesResult("Old canned read", "read-1", ()), None,
        )

    front._run = early_read
    with pytest.raises(FinnResponsesError, match="proposal_handoff_action_route_unverified"):
        asyncio.run(front.run(
            message="Selecteer AAPL.", conversation_context={}, locale="nl",
        ))


@pytest.mark.parametrize("last_run,context", [
    ("newer-run", {}),
    ("run-1", {"open_proposal_id": "proposal-2"}),
    ("run-1", {"active_guided_operation": {"operation_id": "create_setup"}}),
])
def test_stale_or_open_action_state_blocks_handoff_before_legacy_provider(
    monkeypatch, last_run, context,
):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module
    from backend.services import finn_v2_responses_front_door as front_module

    class _Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class _Repo:
        def __init__(self, _session):
            pass

        async def get_by_id_for_user(self, *_args, **_kwargs):
            return SimpleNamespace(last_run_id=last_run, context_json=context)

    class _Progress:
        def __init__(self, _session):
            pass

        async def record_responses_progress(self, **_kwargs):
            return None

    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", _Repo)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    provider = _Provider(_response("main-1", _call(
        "choose", "begin_existing_proposal", {"operation_id": "watchlist_add"},
    )))
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=_Session,
        user_id=7, run_id="run-1", conversation_id="conversation-1",
        model_led_coach=True,
    )
    called = []

    async def existing_route(**_kwargs):
        called.append(True)
        raise AssertionError("legacy action provider must not run")

    front._run = existing_route
    with pytest.raises(FinnResponsesError, match="proposal_handoff_state_changed"):
        asyncio.run(front.run(
            message="Voeg AAPL toe aan mijn watchlist.", conversation_context={}, locale="nl",
        ))
    assert not called and len(provider.requests) == 1


def test_watchlist_handoff_reaches_existing_proposal_tool_executor(monkeypatch):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module
    from backend.services import finn_v2_responses_front_door as front_module

    class _Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class _Repo:
        def __init__(self, _session):
            pass

        async def get_by_id_for_user(self, *_args, **_kwargs):
            return SimpleNamespace(last_run_id="run-1", context_json={})

    class _Progress:
        def __init__(self, _session):
            pass

        async def record_responses_progress(self, **_kwargs):
            return None

    class _Reads:
        session_factory = _Session

        async def __call__(self, _call):
            return {"status": "completed", "results": []}

    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", _Repo)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    provider = _Provider(
        _response("main-1", _call("choose", "begin_existing_proposal",
                                   {"operation_id": "watchlist_add"})),
        _response("action-1", _call("prepare", "manage_asset_watchlist_proposal", {
            "operation_id": "watchlist_add", "draft_intent": "new",
            "inputs": {"asset": "AAPL"},
        })),
        SimpleNamespace(id="action-2", status="completed", output_text="Ik bereid dit voor.",
                        output=[SimpleNamespace(type="message", content=[
                            SimpleNamespace(type="output_text", text="Ik bereid dit voor."),
                        ])]),
    )
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=_Session,
        user_id=7, run_id="run-1", conversation_id="conversation-1",
        model_led_coach=True,
    )
    front.reads = _Reads()
    front.relevance_guard = SimpleNamespace(
        is_relevant=AsyncMock(return_value=True),
        requested_mutation_domain=AsyncMock(return_value="watchlist"),
    )
    result = asyncio.run(front.run(
        message="Voeg AAPL toe aan mijn watchlist.", instructions="FINN",
        verified_asset=None, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_id == "watchlist_add"
    assert result.shared_main_proposal_handoff is True
    assert len(provider.requests) == 3
    assert provider.requests[1]["tool_choice"] == {
        "type": "function", "name": "manage_asset_watchlist_proposal",
    }


@pytest.mark.parametrize("message,operation,tool,inputs", [
    ("Selecteer AAPL als mijn actieve asset.", "select_asset",
     "manage_asset_watchlist_proposal", {"asset": "AAPL"}),
    ("Leg in mijn profiel vast dat ik voorzichtig wil handelen.", "save_trader_profile",
     "save_trader_profile_proposal", {"profile_fields": {"trader_context": "ik wil voorzichtig handelen"}}),
    ("Maak een RSI-indicator voor AAPL.", "create_indicator_configuration",
     "create_indicator_proposal", {"asset": "AAPL", "category": "technical", "indicator": "RSI"}),
])
def test_existing_action_families_handoff_without_main_inputs(
    monkeypatch, message, operation, tool, inputs,
):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module
    from backend.services import finn_v2_responses_front_door as front_module

    class _Session:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *_args):
            return None

        async def commit(self):
            return None

    class _Repo:
        def __init__(self, _session):
            pass

        async def get_by_id_for_user(self, *_args, **_kwargs):
            return SimpleNamespace(last_run_id="run-1", context_json={})

    class _Progress:
        def __init__(self, _session):
            pass

        async def record_responses_progress(self, **_kwargs):
            return None

    class _Reads:
        session_factory = _Session

        async def __call__(self, _call):
            return {"status": "completed", "results": []}

    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", _Repo)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    provider = _Provider(
        _response("main-1", _call("choose", "begin_existing_proposal",
                                   {"operation_id": operation})),
        _response("action-1", _call("prepare", tool, {
            "operation_id": operation, "draft_intent": "new", "inputs": inputs,
        })),
        SimpleNamespace(id="action-2", status="completed", output_text="Ik bereid dit voor.",
                        output=[SimpleNamespace(type="message", content=[
                            SimpleNamespace(type="output_text", text="Ik bereid dit voor."),
                        ])]),
    )
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session_factory=_Session,
        user_id=7, run_id="run-1", conversation_id="conversation-1",
        model_led_coach=True,
    )
    front.reads = _Reads()
    front.relevance_guard = SimpleNamespace(
        is_relevant=AsyncMock(return_value=True),
        requested_mutation_domain=AsyncMock(return_value="watchlist"),
    )
    result = asyncio.run(front.run(
        message=message, instructions="FINN", verified_asset=None,
        conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_id == operation
    assert result.shared_main_proposal_handoff is True


def test_instrument_lookup_delivers_distinct_owner_evidence_before_a_proposal_choice():
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor

    provider = _Provider(
        _response("r1", _call("market", "get_active_asset_context", {"asset": "MSFT"})),
        _response("r2", _call("choose", "begin_existing_proposal", {"operation_id": "select_asset"})),
    )
    reader = FinnResponsesReadExecutor(session=object(), user_id=84, run_id="asset-read")

    async def read(**kwargs):
        assert kwargs["user_id"] == 84 and kwargs["run_id"] == "asset-read"
        name = kwargs["tool_name"]
        if name == "read_active_asset":
            kwargs["shared_state"].update(asset="MSFT", resolution_source="explicit_selector")
        if name == "read_user_preferences":
            assert not kwargs["selector"]
        data = {
            "read_active_asset": {"symbol": "MSFT"},
            "read_watchlist": {"symbols": []},
            "read_user_preferences": {"selected_asset": "BTC", "notes": "private-field"},
        }[name]
        return SimpleNamespace(status="completed", success=True, result=data, availability="available",
                               freshness_status="unknown", source="owner", asset=None, error_codes=[])

    reader.reads = SimpleNamespace(execute_tool=AsyncMock(side_effect=read))

    async def execute(call):
        if call.name == "begin_existing_proposal":
            assert call.inputs == {}
            return {"status": "handoff", "operation_id": call.operation_id}
        return await reader(call)

    result = asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=provider), executor=execute,
        catalog=FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True),
    ).run(message="Bekijk MSFT en maak daarvan mijn nieuwe selectie.", instructions="FINN",
          model_led_coach=True, read_only_turn=True, native_read_turn=True,
          native_proposal_choice=True))
    assert isinstance(result, FinnResponsesProposalHandoff)
    assert result.operation_id == "select_asset"
    assert reader.reads.execute_tool.await_count == 3
    frame, = [item for item in provider.requests[1]["input"] if item.get("type") == "function_call_output"]
    assert "private-field" not in frame["output"]
    assert json.loads(frame["output"])["asset_context"] == {
        "lookup_subject": {"symbol": "MSFT", "source": "explicit_selector"},
        "saved_selection": {"status": "saved", "symbol": "BTC"},
        "state_change": "none",
    }
