"""Main chooses a registry operation; the existing action round owns its draft.

These are transport and authority tests. A proposed field is a draft for the
owner to review, never a verified account fact or an executed change.
"""

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services import finn_v2_responses_front_door as front_module
from backend.services.finn_v2_entity_resolution_service import CanonicalEntityTarget
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_loop import FinnResponsesError


class _Session:
    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def commit(self):
        return None


class _ConversationRepo:
    last_run_id = "run-1"
    context = {}
    owner_visible = True

    def __init__(self, _session):
        pass

    async def get_by_id_for_user(self, *_args, **_kwargs):
        if not self.owner_visible:
            return None
        return SimpleNamespace(last_run_id=self.last_run_id,
                               context_json=self.context)


class _Progress:
    def __init__(self, _session):
        pass

    async def record_responses_progress(self, **_kwargs):
        return None


class _Resolver:
    owner_ids = []
    owner_override = None
    target_source = "explicit_name"
    selected_domain = "bot"

    def __init__(self, _session):
        pass

    async def resolve_canonical_target(self, *, user_id, entity_type, **_kwargs):
        self.owner_ids.append(user_id)
        if entity_type == self.selected_domain:
            return CanonicalEntityTarget(
                entity_type=entity_type, entity_id=17, display_name="Rust",
                owner_id=self.owner_override or user_id, source=self.target_source,
                resolution_status="resolved",
            )
        return CanonicalEntityTarget(entity_type=entity_type, owner_id=user_id,
                                     resolution_status="not_found")


class _Reads:
    session_factory = _Session

    def __init__(self):
        self.calls = []

    async def __call__(self, call):
        self.calls.append(call)
        return {"status": "completed", "results": []}


def _function(call_id, name, arguments):
    return SimpleNamespace(type="function_call", call_id=call_id, name=name,
                           arguments=json.dumps(arguments))


def _response(response_id, *, calls=(), text=""):
    return SimpleNamespace(id=response_id, status="completed", output_text=text,
                           output=list(calls))


class _Provider:
    def __init__(self, *items):
        self.items = list(items)
        self.requests = []

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.items.pop(0)


def _front(monkeypatch, provider):
    from backend.infrastructure.repositories import finn_v2_conversation_repository as repo_module

    _ConversationRepo.last_run_id = "run-1"
    _ConversationRepo.context = {}
    _ConversationRepo.owner_visible = True
    _Resolver.owner_ids = []
    _Resolver.owner_override = None
    _Resolver.target_source = "explicit_name"
    _Resolver.selected_domain = "bot"
    monkeypatch.setattr(repo_module, "FinnV2ConversationRepository", _ConversationRepo)
    monkeypatch.setattr(front_module, "FinnV2EntityResolutionService", _Resolver)
    monkeypatch.setattr(front_module, "FinnV2RuntimeContractRepository", _Progress)
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=provider), session=object(),
        user_id=7, run_id="run-1", conversation_id="conversation-1",
        model_led_coach=True,
    )
    front.reads = _Reads()
    # The existing relevance model is outside these transport tests. The
    # operation and target still pass the real legacy catalog and state path.
    front.relevance_guard = SimpleNamespace(
        is_relevant=AsyncMock(return_value=True),
        requested_mutation_domain=AsyncMock(return_value="bot"),
    )
    return front


def _choice(operation="update_bot", *, call_id="choose", extra=None):
    args = {"operation_id": operation}
    if extra:
        args.update(extra)
    return _function(call_id, "begin_existing_proposal", args)


def _legacy_update(changes=None, *, operation="update_bot", call_id="prepare"):
    return _function(call_id, "manage_paper_bot_proposal", {
        "operation_id": operation, "draft_intent": "new",
        "inputs": {"changed_fields": changes or {"budget_total_eur": 200}},
    })


def _update_rounds(*, choice=None, legacy=None, answer="Dit is een voorstel ter bevestiging."):
    return _Provider(
        _response("main-choice", calls=(choice or _choice(),)),
        _response("legacy-proposal", calls=(legacy or _legacy_update(),)),
        _response("legacy-answer", text=answer),
    )


def test_main_can_publish_original_read_without_handoff(monkeypatch):
    provider = _Provider(_response("main", text="Mijn oorspronkelijke READ-antwoord."))
    result = asyncio.run(_front(monkeypatch, provider).run(
        message="Wat staat er in mijn plan?", conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert result.response.text == "Mijn oorspronkelijke READ-antwoord."
    assert "begin_existing_proposal" in {item["name"] for item in provider.requests[0]["tools"]}


def test_read_only_request_removes_handoff_before_provider(monkeypatch):
    message = "Noem mijn Paper-kas en botbeslissing zonder iets te wijzigen."
    provider = _Provider(_response("main", text="Dit is mijn READ-antwoord."))
    result = asyncio.run(_front(monkeypatch, provider).run(
        message=message, conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is None
    assert "begin_existing_proposal" not in {
        item["name"] for item in provider.requests[0]["tools"]
    }


def test_unoffered_handoff_on_read_only_request_fails_before_executor(monkeypatch):
    provider = _Provider(_response("main", calls=(_choice(),)))
    front = _front(monkeypatch, provider)
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(
            message="Noem mijn botbeslissing zonder iets te wijzigen.",
            conversation_context={}, locale="nl",
        ))
    assert front.reads.calls == []


def test_main_operation_only_choice_enters_existing_proposal_round(monkeypatch):
    provider = _update_rounds()
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is None
    assert result.shared_main_proposal_handoff is True
    assert result.proposal_analysis.request_plan.operation_id == "update_bot"
    assert result.proposal_analysis.request_plan.selector_source == "responses_tool_call"
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"] == {"changed_fields": {"budget_total_eur": 200}}
    assert state["missing_required_inputs"] == ["bot_id"]
    assert provider.requests[1]["tool_choice"] == {
        "type": "function", "name": "manage_paper_bot_proposal",
    }
    assert len(provider.requests) == 3


def test_model_suggested_draft_is_not_a_verified_read_or_an_execution(monkeypatch):
    from backend.domain.finn_v2_operation_registry import FinnV2OperationRegistry

    provider = _update_rounds(legacy=_legacy_update({"cadence": "weekly"}))
    result = asyncio.run(_front(monkeypatch, provider).run(
        message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.model_owned_read_admission is None
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"] == {"changed_fields": {"cadence": "weekly"}}
    assert state["missing_required_inputs"] == ["bot_id"]
    assert FinnV2OperationRegistry().require_supported("update_bot").confirmation_required


@pytest.mark.parametrize("other", [
    _function("read", "get_saved_bots", {"environment": "paper"}),
    _choice("update_setup", call_id="second-choice"),
])
def test_mixed_handoff_frame_fails_before_any_read_or_action(monkeypatch, other):
    provider = _Provider(_response("mixed", calls=(_choice(), other)))
    front = _front(monkeypatch, provider)
    with pytest.raises(FinnResponsesError, match="responses_mixed_proposal_frame"):
        asyncio.run(front.run(
            message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl",
        ))
    assert front.reads.calls == []
    assert _Resolver.owner_ids == []


@pytest.mark.parametrize("bad", [
    {"operation_id": "confirm_proposal"},
    {"operation_id": "execute_proposal"},
    {"operation_id": "activate_bot"},
    {"operation_id": "update_bot", "bot_id": 17},
    {"operation_id": "update_bot", "changed_fields": {"name": "Kalm"}},
    {"operation_id": 17},
])
def test_handoff_cannot_carry_authority_or_unoffered_operation(monkeypatch, bad):
    provider = _Provider(_response("main", calls=(_function(
        "choice", "begin_existing_proposal", bad,
    ),)))
    front = _front(monkeypatch, provider)
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(
            message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl",
        ))
    assert front.reads.calls == []


def test_prior_completed_read_may_precede_later_sole_operation_choice(monkeypatch):
    provider = _Provider(
        _response("owner-read", calls=(_function("read", "get_saved_bots", {
            "environment": "paper", "selection_scope": "collection",
        }),)),
        _response("main-choice", calls=(_choice(),)),
        _response("legacy-proposal", calls=(_legacy_update(),)),
        _response("legacy-answer", text="Dit voorstel vraagt om bevestiging."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    ))
    assert front.reads.calls and front.reads.calls[0].name == "get_saved_bots"
    assert result.proposal_analysis.request_plan.operation_id == "update_bot"
    assert result.model_owned_read_admission is None


@pytest.mark.parametrize("context", [
    {"open_proposal_id": "proposal-1"},
    {"proposal_revision": {"proposal_id": "proposal-1"}},
    {"active_guided_operation": {"operation_id": "update_bot", "missing_required_inputs": ["name"]}},
])
def test_pending_or_guided_journey_does_not_offer_fresh_choice(context):
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService

    facts = FinnV2RequestPreprocessorService().preprocess(message="ja")
    assert not FinnResponsesFrontDoor.native_read_server_capability(
        message="ja", context=context, facts=facts, model_led_coach=True,
    )


@pytest.mark.parametrize("last_run,context", [
    ("newer-run", {}),
    ("run-1", {"open_proposal_id": "proposal-1"}),
    ("run-1", {"active_guided_operation": {"operation_id": "update_bot"}}),
])
def test_changed_owner_conversation_blocks_second_provider_round(
    monkeypatch, last_run, context,
):
    _ConversationRepo.last_run_id = last_run
    _ConversationRepo.context = context
    provider = _Provider(_response("main-choice", calls=(_choice(),)))
    front = _front(monkeypatch, provider)
    _ConversationRepo.last_run_id = last_run
    _ConversationRepo.context = context
    with pytest.raises(FinnResponsesError, match="proposal_handoff_state_changed"):
        asyncio.run(front.run(
            message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl",
        ))
    assert len(provider.requests) == 1
    assert _Resolver.owner_ids == []


def test_foreign_or_missing_owner_conversation_blocks_handoff(monkeypatch):
    provider = _Provider(_response("main-choice", calls=(_choice(),)))
    front = _front(monkeypatch, provider)
    _ConversationRepo.owner_visible = False
    with pytest.raises(FinnResponsesError, match="proposal_handoff_state_changed"):
        asyncio.run(front.run(
            message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl",
        ))
    assert len(provider.requests) == 1


def test_legacy_early_answer_cannot_complete_selected_action(monkeypatch):
    provider = _Provider(_response("main-choice", calls=(_choice(),)))
    front = _front(monkeypatch, provider)
    async def early_answer(**_kwargs):
        from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
        from backend.services.finn_v2_responses_loop import FinnResponsesResult
        return FinnResponsesFrontDoorResult(
            FinnResponsesResult("Een los antwoord.", "early", (), "free_text"),
            None, locale="nl",
        )
    monkeypatch.setattr(front, "_run", early_answer)
    with pytest.raises(FinnResponsesError, match="proposal_handoff_action_route_unverified"):
        asyncio.run(front.run(
            message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl",
        ))


@pytest.mark.parametrize("message", [
    "Verwijder mijn bot Rust.",
    "Deactiveer mijn bot Rust.",
    "Maak een nieuwe BTC-setup.",
])
def test_direct_actions_keep_existing_legacy_route(message):
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService

    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert not FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={}, facts=facts, model_led_coach=True,
    )
