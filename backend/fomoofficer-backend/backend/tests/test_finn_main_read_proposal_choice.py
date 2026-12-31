"""Main chooses a registry operation; the existing action round owns its draft.

These are transport and authority tests. A proposed field is a draft for the
owner to review, never a verified account fact or an executed change.

Coverage migration from the old per-field first-Main proposal protocol:

* Old READ choice, false update polarity, mixed frame and prior READ cases map
  to the READ, unoffered handoff, mixed-frame and prior-read tests below.
* All 32 old invalid quote, currency, number, Unicode sign and overlap
  parameter cases map to the operation-only first-call denial below. Model
  values and field evidence cannot enter that first call. The old literal
  validation belonged to an undeployed prototype: this mapping does not
  assert equivalent validation in the later legacy draft round.
* Old name, timeframe, cadence and budget positive cases map to the actual
  second legacy action round below. They remain unverified drafts needing
  owner review and confirmation, not evidence that the user supplied every
  model-suggested field.
* Old foreign/ambiguous target cases map to the fresh owner conversation and
  server-resolved model-ID tests here plus the unchanged owner-resolution
  negatives in test_finn_v2_entity_resolution.py and
  test_finn_v2_responses_tool_runtime.py. A model ID cannot choose a target.
* Old direct-action, pending, stale-race, report-date, historical portfolio,
  Paper/Live and cached-identity tests remain in this file. Confirmation and
  replay are covered by the unchanged action-contract and orchestrator tests.
"""

import asyncio
from copy import deepcopy
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from backend.services import finn_v2_responses_front_door as front_module
from backend.services.finn_v2_entity_resolution_service import CanonicalEntityTarget
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoorResult
from backend.services.finn_v2_responses_loop import FinnResponsesError, FinnResponsesResult, FinnResponsesProposalHandoff
from backend.services.finn_v2_active_workflow_context import active_workflow_context
from backend.domain.finn_v2_operation_registry import FinnV2OperationRegistry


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
    args = {"operation_id": operation, "reference_source": "user_request"}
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
    assert "begin_available_proposal" not in {item["name"] for item in provider.requests[0]["tools"]}


def test_original_short_reply_and_bounded_next_step_reach_main_sdk(monkeypatch):
    provider = _Provider(_response("main", text="Ik kan de volgende stap toelichten."))
    front = _front(monkeypatch, provider)
    facts = {"succeeded_operation": "create_strategy", "saved_subject_kind": "strategy",
             "available_next_step": "paper", "saved_pair": "BTC/USDT"}
    result = asyncio.run(front._run_native_read(
        message="ja", conversation_context={}, locale="nl",
        confirmed_action_next_step=facts,
    ))
    assert result.response.text == "Ik kan de volgende stap toelichten."
    request = provider.requests[0]
    assert request["input"][-1] == {"role": "user", "content": "ja"}
    supplied = [item["content"] for item in request["input"]
                if '"confirmed_action_next_step"' in item.get("content", "")]
    assert len(supplied) == 1
    assert json.loads(supplied[0].split(": ", 1)[1]) == {"confirmed_action_next_step": facts}
    assert "strategy_id" not in supplied[0] and "setup_id" not in supplied[0]
    assert "UI question was displayed" in supplied[0]
    assert "optional post-save UI" not in supplied[0]
    assert "separate confirmation" in supplied[0]
    next_tool = next(tool for tool in request["tools"] if tool["name"] == "begin_available_proposal")
    assert "Paper bot for the just-saved strategy" in next_tool["description"]
    assert "Eligibility alone is not consent" in next_tool["description"]
    assert next_tool["parameters"]["properties"] == {}


def test_handoff_reference_sources_are_disjoint_catalog_capabilities():
    from backend.services.finn_v2_responses_tool_catalog import (
        FinnResponsesToolCatalog, FinnResponsesToolError,
    )
    catalog = FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True)
    assert catalog.validate("begin_existing_proposal", {
        "operation_id": "create_bot",
    }).reference_source == "user_request"
    for bad in (None, "older_action", "available_followup", 7):
        with pytest.raises(FinnResponsesToolError, match="proposal_handoff_reference_invalid"):
            catalog.validate("begin_existing_proposal", {
                "operation_id": "create_bot", "reference_source": bad,
            })
    with pytest.raises(FinnResponsesToolError, match="proposal_handoff_operation_invalid"):
        catalog.validate("begin_existing_proposal", {
            "operation_id": "create_bot", "reference_source": "available_followup",
            "strategy_id": 91,
        })
    with pytest.raises(FinnResponsesToolError, match="proposal_handoff_reference_invalid"):
        catalog.validate("begin_available_proposal", {})
    available = FinnResponsesToolCatalog(
        individual_proposals=True, allow_handoff=True,
        available_followup_operation_id="create_bot",
    )
    selected = available.validate("begin_available_proposal", {})
    assert selected.operation_id == "create_bot"
    assert selected.reference_source == "available_followup"
    for bad in ({"operation_id": "activate_paper_bot"}, {"strategy_id": 91},
                {"reference_source": "user_request"}):
        with pytest.raises(FinnResponsesToolError, match="proposal_handoff_reference_invalid"):
            available.validate("begin_available_proposal", bad)
    assert available.validate("begin_existing_proposal", {
        "operation_id": "create_setup", "reference_source": "user_request",
    }).operation_id == "create_setup"


def test_main_can_choose_available_followup_without_sending_a_parent_id(monkeypatch):
    provider = _Provider(_response("main", calls=(
        _function("choose", "begin_available_proposal", {}),
    )))
    front = _front(monkeypatch, provider)
    front._run_existing_proposal_handoff = AsyncMock(return_value="selected")
    facts = {"succeeded_operation": "create_strategy", "saved_subject_kind": "strategy",
             "available_next_step": "paper", "saved_pair": "BTC/USDT"}
    assert asyncio.run(front.run(
        message="ja", conversation_context={}, locale="nl",
        confirmed_action_next_step=facts,
    )) == "selected"
    handoff = front._run_existing_proposal_handoff.await_args.kwargs["handoff"]
    assert handoff.operation_id == "create_bot"
    assert handoff.reference_source == "available_followup"
    assert handoff.tool_trace[0]["name"] == "begin_available_proposal"
    assert provider.requests[0]["input"][-1] == {"role": "user", "content": "ja"}
    assert "strategy_id" not in provider.requests[0]["input"][-2]["content"]
    schema = next(tool for tool in provider.requests[0]["tools"]
                  if tool["name"] == "begin_available_proposal")["parameters"]
    assert schema == {"type": "object", "properties": {},
                      "required": [], "additionalProperties": False}


@pytest.mark.parametrize("choice", [
    _function("choose", "begin_available_proposal", {}),
    _choice("create_setup", extra={"reference_source": "available_followup"}),
])
def test_unoffered_or_mixed_followup_frame_fails_before_handoff(monkeypatch, choice):
    provider = _Provider(_response("main", calls=(choice,)))
    front = _front(monkeypatch, provider)
    front._run_existing_proposal_handoff = AsyncMock()
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(message="Limietinstap.", conversation_context={}, locale="nl"))
    front._run_existing_proposal_handoff.assert_not_called()
    assert "begin_available_proposal" not in {
        tool["name"] for tool in provider.requests[0]["tools"]
    }


def test_saved_setup_next_step_binds_create_strategy_without_model_operation(monkeypatch):
    provider = _Provider(_response("main", calls=(
        _function("choose", "begin_available_proposal", {}),
    )))
    front = _front(monkeypatch, provider)
    front._run_existing_proposal_handoff = AsyncMock(return_value="selected")
    facts = {"succeeded_operation": "create_setup", "saved_subject_kind": "setup",
             "available_next_step": "strategy", "saved_pair": "BTC/USDT"}
    assert asyncio.run(front.run(
        message="ja", conversation_context={}, locale="nl",
        confirmed_action_next_step=facts,
    )) == "selected"
    handoff = front._run_existing_proposal_handoff.await_args.kwargs["handoff"]
    assert handoff.operation_id == "create_strategy"
    assert handoff.reference_source == "available_followup"


@pytest.mark.parametrize("facts", [
    {"succeeded_operation": "create_strategy", "saved_subject_kind": "strategy",
     "available_next_step": "strategy", "saved_pair": "BTC/USDT"},
    {"succeeded_operation": "failed", "saved_subject_kind": "strategy",
     "available_next_step": "paper", "saved_pair": "BTC/USDT"},
    {"succeeded_operation": "create_setup", "saved_subject_kind": "bot",
     "available_next_step": "strategy", "saved_pair": "BTC/USDT"},
])
def test_inconsistent_next_step_facts_do_not_offer_available_tool(monkeypatch, facts):
    provider = _Provider(_response("main", text="Mijn READ-antwoord."))
    front = _front(monkeypatch, provider)
    result = asyncio.run(front._run_native_read(
        message="Wat is de volgende stap?", conversation_context={}, locale="nl",
        confirmed_action_next_step=facts,
    ))
    assert result.response.text == "Mijn READ-antwoord."
    assert "begin_available_proposal" not in {
        tool["name"] for tool in provider.requests[0]["tools"]
    }


def test_disabled_proposal_capability_never_offers_available_tool(monkeypatch):
    provider = _Provider(_response("main", text="Mijn READ-antwoord."))
    front = _front(monkeypatch, provider)
    facts = {"succeeded_operation": "create_strategy", "saved_subject_kind": "strategy",
             "available_next_step": "paper", "saved_pair": "BTC/USDT"}
    result = asyncio.run(front._run_native_read(
        message="Wat is de volgende stap?", conversation_context={}, locale="nl",
        confirmed_action_next_step=facts, proposal_capability=False,
    ))
    assert result.response.text == "Mijn READ-antwoord."
    assert "begin_available_proposal" not in {
        tool["name"] for tool in provider.requests[0]["tools"]
    }


def test_available_followup_rebinds_only_fresh_confirmed_owner_parent(monkeypatch):
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository
    from backend.infrastructure.repositories.finn_v2_conversation_repository import FinnV2ConversationRepository
    from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService
    from backend.services.finn_v2_execution_service import FinnV2ExecutionService
    from backend.services.finn_v2_entity_resolution_service import FinnV2EntityResolutionService
    from backend.services import finn_v2_canonical_entry_state as state_module

    now = datetime.now(timezone.utc)
    action = {"run_id": "previous", "owner_user_id": 7, "result_status": "succeeded",
              "operation_id": "create_strategy", "entity_type": "strategy",
              "entity_id": 91, "parent_entity_id": 42,
              "proposal_id": "proposal", "execution_id": "execution",
              "created_at": (now - timedelta(minutes=1)).isoformat()}
    preceding = SimpleNamespace(run_id="previous", user_id=7,
                                conversation_id="conversation-1", state_json={"action_result": action})
    navigation = {"strict_immediate_action_lineage": True,
                  "immediate_previous_action_result": action}
    snapshot = {"owner_user_id": 7, "conversation_id": "conversation-1",
                "run_id": "run-1", "message": "ja", "context": {},
                "navigation": navigation, "owner_state": {"previous_contract": None,
                                                     "open_proposals": []},
                "immediate_preceding_run_id": "previous"}
    facts = {"succeeded_operation": "create_strategy", "saved_subject_kind": "strategy",
             "available_next_step": "paper", "saved_pair": "BTC/USDT"}
    front = _front(monkeypatch, _Provider())
    from backend.services.finn_v2_journey_reply import issue_reply
    monkeypatch.setenv("FINN_V2_CONFIRMATION_SECRET", "test-only-confirmation")
    reply = issue_reply(user_id=7, conversation_id="conversation-1", execution_id="execution",
                        completed_at=datetime.fromisoformat(action["created_at"]),
                        operation="create_strategy", step={"step": "paper", "setup_id": 42,
                                                          "strategy_id": 91, "pair": "BTC/USDT"})
    owner = SimpleNamespace(feature_mode="visible", created_at=now, user_id=7,
                            conversation_id="conversation-1", message="ja",
                            client_context_json={"journey_reply": reply})
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", AsyncMock(return_value=owner))
    monkeypatch.setattr(FinnV2ConversationRepository, "get_by_id_for_user", AsyncMock(
        return_value=SimpleNamespace(last_run_id="run-1", context_json={})))
    monkeypatch.setattr(_Progress, "get_latest_for_conversation",
                        AsyncMock(return_value=None), raising=False)
    monkeypatch.setattr(_Progress, "get_preceding_read_turn",
                        AsyncMock(return_value=preceding), raising=False)
    monkeypatch.setattr(FinnV2OrchestratorService, "_load_continuation_context",
                        AsyncMock(return_value=navigation.copy()))
    monkeypatch.setattr(state_module, "canonical_entry_state",
                        AsyncMock(return_value=snapshot["owner_state"]))
    fresh = AsyncMock(return_value={"step": "paper", "setup_id": 42,
                                  "strategy_id": 91, "pair": "BTC/USDT"})
    monkeypatch.setattr(FinnV2ExecutionService, "_journey_next_step", fresh)
    _Resolver.selected_domain = "none"
    contract = front.proposals.registry.require_supported("create_bot")
    selected = FinnResponsesFrontDoorResult(
        FinnResponsesResult(text="review", response_id="legacy", tool_trace=()),
        SimpleNamespace(request_plan=SimpleNamespace(
            operation_id="create_bot", selector_source="responses_tool_call",
            operation_contract_version=contract.version)),
    )
    front._run = AsyncMock(return_value=selected)

    def choose(reference_source="available_followup", message="ja"):
        return front._run_existing_proposal_handoff(
            handoff=FinnResponsesProposalHandoff("create_bot", "main", (), 2, 2,
                                                 reference_source),
            original_kwargs={"message": message, "conversation_context": navigation,
                             "native_entry_snapshot": {**snapshot, "message": message},
                             "confirmed_action_next_step": facts,
                             "proposal_capability": True},
        )

    from backend.services.finn_v2_journey_reply import verified_reply
    reference = {"facts": facts, "setup_id": 42, "strategy_id": 91}
    def valid(**updates):
        return verified_reply(run=SimpleNamespace(**{**vars(owner), **updates}),
                              preceding=preceding, reference=reference)

    assert valid()
    assert not valid(user_id=8)
    assert not valid(conversation_id="other")
    assert not valid(message="nee")
    for change in ({"step": "strategy"}, {"key": "0"*64}, {"setup_id": 42}, {"answer": "nee"}):
        assert not valid(client_context_json={"journey_reply": {**reply, **change}})
    stamp = action["created_at"]
    action["created_at"] = (now - timedelta(hours=1)).isoformat()
    assert not valid()
    action["created_at"] = stamp
    owner.client_context_json = {}
    with pytest.raises(FinnResponsesError, match="proposal_handoff_followup_unavailable"):
        asyncio.run(choose())
    front._run.assert_not_awaited()
    owner.client_context_json = {"journey_reply": reply}
    result = asyncio.run(choose())
    assert result.shared_main_proposal_handoff is True
    passed = front._run.await_args.kwargs
    assert passed["message"] == "ja"
    assert passed["server_verified_target_inputs"] == {"strategy_id": 91}
    assert "confirmed_action_next_step" not in passed
    assert fresh.await_args.args[1:] == ("create_strategy", {"setup_id": 42,
                                                             "strategy_id": 91})

    for current in ("ja, voor strategie met ID 91", "strategie ID 91 op setup ID 42",
                    "strategy_id=91 setup_id:42"):
        front._run.reset_mock()
        asyncio.run(choose(message=current))
        assert front._run.await_args.kwargs["server_verified_target_inputs"] == {"strategy_id": 91}
    for current in ("ja, voor strategie met ID 999", "strategie ID 92",
                    "strategie ID 91 en strategie ID 92", "strategie ID onbekend",
                    "strategie ID 091", "setup ID 43", "bot ID 8",
                    "strategy_id=999", "setup_id:43", "strategie ID 91 999",
                    "strategie ID 91, en ID 999"):
        front._run.reset_mock()
        with pytest.raises(FinnResponsesError, match="proposal_handoff_followup_target_conflict"):
            asyncio.run(choose(message=current))
        front._run.assert_not_awaited()

    front._run.reset_mock()
    asyncio.run(choose("user_request", "Controleer mijn Andere Strategie"))
    assert front._run.await_args.kwargs["server_verified_target_inputs"] == {}
    front._run.reset_mock()
    _Resolver.selected_domain = "strategy"
    with pytest.raises(FinnResponsesError, match="proposal_handoff_followup_target_conflict"):
        asyncio.run(choose(message="Bereid een bot voor Andere Strategie"))
    front._run.assert_not_awaited()
    _Resolver.selected_domain = "none"
    with pytest.raises(FinnResponsesError, match="proposal_handoff_followup_target_conflict"):
        asyncio.run(choose(message="Bereid een bot voor ETH/USDT"))
    front._run.assert_not_awaited()
    action["result_status"] = "failed"
    with pytest.raises(FinnResponsesError, match="proposal_handoff_followup_unavailable"):
        asyncio.run(choose())
    front._run.assert_not_awaited()


def _collecting_snapshot(*, operation_id="create_setup", status="collecting", version=None,
                         collected=None, missing=None, requested="setup_type", revision=None):
    contract = FinnV2OperationRegistry().require_supported("create_setup")
    guided = {
        "operation_id": operation_id, "contract_version": version or contract.version,
        "status": status, "collected_inputs": collected or {
            "symbol": "BTC", "quote_currency": "USDT", "setup_id": 72,
            "budget_total_eur": 200,
        },
        "missing_required_inputs": missing or ["setup_type", "timeframe", "name"],
        "next_missing_input": requested,
    }
    return {
        "owner_user_id": 7, "conversation_id": "conversation-1", "run_id": "run-1",
        "message": "Op 4 uur, met de naam Main Continuity Setup.",
        "immediate_preceding_run_id": "previous-run",
        "navigation": {"active_guided_operation": guided,
                       **({"proposal_revision": revision} if revision else {})},
        "owner_state": {"previous_contract": {"run_id": "previous-run", "state": {
            "guided_state": guided,
        }}, "open_proposals": []},
    }


def test_collecting_workflow_facts_reach_main_sdk_before_tool_choice(monkeypatch):
    message = "Op 4 uur, met de naam Main Continuity Setup."
    snapshot = _collecting_snapshot()
    provider = _Provider(_response("main", text="Ik lees het concept."))
    front = _front(monkeypatch, provider)
    result = asyncio.run(front._run_native_read(
        message=message, conversation_context=snapshot["navigation"],
        native_entry_snapshot=snapshot, locale="nl",
    ))
    assert result.response.text == "Ik lees het concept."
    request = provider.requests[0]
    handoff = next(t for t in request["tools"] if t["name"] == "begin_existing_proposal")
    assert "server collector" in handoff["description"]
    assert request["tool_choice"] == "auto"
    active = [item for item in request["input"] if "\"active_workflow\"" in item.get("content", "")]
    assert len(active) == 1
    facts = json.loads(active[0]["content"].split(": ", 1)[1])["active_workflow"]
    assert facts == {
        "operation_id": "create_setup", "contract_version": FinnV2OperationRegistry.VERSION,
        "status": "collecting", "saved": False, "confirmed": False,
        "collected_values": {"symbol": "BTC", "quote_currency": "USDT"},
        "missing_fields": ["setup_type", "timeframe", "name"],
        "requested_field": "setup_type",
    }
    assert request["input"][-1] == {"role": "user", "content": message}
    assert "setup_id" not in active[0]["content"]
    assert "budget_total_eur" not in active[0]["content"]


@pytest.mark.parametrize("change", [
    {"status": "cancelled"}, {"operation_id": "unknown_operation"},
    {"version": "stale-version"}, {"requested": "other_slot"},
    {"revision": {"proposal_id": 7}},
])
def test_active_workflow_envelope_omits_incoherent_or_noncollecting_state(change):
    snapshot = _collecting_snapshot(**change)
    assert active_workflow_context(
        snapshot, owner_user_id=7, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    ) is None


def test_active_workflow_facts_do_not_claim_handoff_capability():
    snapshot = _collecting_snapshot()
    facts = active_workflow_context(
        snapshot, owner_user_id=7, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    )
    assert "existing_workflow_handoff_available" not in facts
    assert facts["collected_values"] == {"symbol": "BTC", "quote_currency": "USDT"}


@pytest.mark.parametrize("owner_change", [
    {"open_proposals": [{"id": 9}]},
    {"previous_contract": {"state": {"guided_state": {"status": "cancelled"}}}},
    {"previous_contract": None},
])
def test_active_workflow_requires_immediate_owner_contract(owner_change):
    snapshot = _collecting_snapshot()
    snapshot["owner_state"].update(owner_change)
    assert active_workflow_context(
        snapshot, owner_user_id=7, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    ) is None


def test_late_update_to_older_collecting_run_cannot_be_projected_as_previous():
    # A collected first, B followed it, then A was updated after B. The
    # updated_at latest navigation/fingerprint can both point to A, but B is
    # still the direct predecessor by owner-run creation order.
    snapshot = _collecting_snapshot()
    snapshot["immediate_preceding_run_id"] = "run-B"
    assert snapshot["owner_state"]["previous_contract"]["run_id"] == "previous-run"
    assert active_workflow_context(
        snapshot, owner_user_id=7, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    ) is None
    snapshot["immediate_preceding_run_id"] = None
    assert active_workflow_context(
        snapshot, owner_user_id=7, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    ) is None


def test_current_direct_predecessor_collecting_state_is_projected():
    snapshot = _collecting_snapshot()
    snapshot["immediate_preceding_run_id"] = "previous-run"
    assert active_workflow_context(
        snapshot, owner_user_id=7, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    )["operation_id"] == "create_setup"


def test_active_workflow_rejects_noncanonical_values_and_wrong_owner():
    snapshot = _collecting_snapshot(collected={
        "symbol": "synthetic-secret-sentinel", "quote_currency": "USDT",
        "name": "Private plan", "budget_total_eur": 200,
    })
    assert active_workflow_context(
        snapshot, owner_user_id=8, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    ) is None
    facts = active_workflow_context(
        snapshot, owner_user_id=7, conversation_id="conversation-1", run_id="run-1",
        message=snapshot["message"], offered_operations=("create_setup",),
    )
    assert facts["collected_values"] == {"quote_currency": "USDT"}


@pytest.mark.parametrize("binding", [
    {"owner_user_id": None}, {"owner_user_id": 0},
    {"conversation_id": None}, {"conversation_id": ""},
    {"run_id": None}, {"run_id": ""},
])
def test_active_workflow_never_projects_without_real_owner_run_binding(binding):
    snapshot = _collecting_snapshot()
    snapshot.update(binding)
    assert active_workflow_context(
        snapshot, owner_user_id=binding.get("owner_user_id", 7),
        conversation_id=binding.get("conversation_id", "conversation-1"),
        run_id=binding.get("run_id", "run-1"), message=snapshot["message"],
        offered_operations=("create_setup",),
    ) is None


def test_existing_collector_accepts_partial_fields_beside_still_missing_slot():
    contract = FinnV2OperationRegistry().require_supported("create_setup")
    snapshot = _collecting_snapshot()
    from backend.services.finn_v2_operation_state_service import FinnV2OperationStateService
    state = FinnV2OperationStateService().resolve(
        contract=contract, message=snapshot["message"], explicit_asset=None,
        conversation_context=snapshot["navigation"], supplied_inputs={}, model_tool_inputs=True,
    )
    assert state.collected_inputs["symbol"] == "BTC"
    assert state.collected_inputs["quote_currency"] == "USDT"
    assert state.collected_inputs["name"] == "Main Continuity Setup"
    assert state.collected_inputs["timeframe"] == "4H"
    assert state.missing_required_inputs == ["setup_type"]


def test_existing_legacy_collector_keeps_partial_name_and_timeframe(monkeypatch):
    snapshot = _collecting_snapshot()
    provider = _Provider(
        _response("legacy-proposal", calls=(_function(
            "prepare", "create_or_update_trade_plan_proposal", {
                "operation_id": "create_setup", "draft_intent": "new", "inputs": {},
            },
        ),)),
        _response("legacy-final", text="Ik heb de extra gegevens voor het concept genoteerd."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front._run(
        message=snapshot["message"], instructions="FINN", verified_asset=None,
        conversation_context=snapshot["navigation"],
        server_selected_operation_id="create_setup", locale="nl",
    ))
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"]["name"] == "Main Continuity Setup"
    assert state["collected_inputs"]["timeframe"] == "4H"
    assert state["missing_required_inputs"] == ["setup_type"]
    assert provider.requests[0]["tool_choice"] == {
        "type": "function", "name": "create_or_update_trade_plan_proposal",
    }


def test_server_verified_unsaved_guided_revision_keeps_prior_pair_and_new_slots(monkeypatch):
    snapshot = _collecting_snapshot(collected={"symbol": "BTC", "quote_currency": "USDT"})
    message = ("Werk het concept nu bij naar het tijdframe 4 uur en geef het de naam "
               "Main Continuity Setup. Bewaar dit alleen als concept; bevestig of voer niets uit.")
    provider = _Provider(
        _response("legacy-proposal", calls=(_function(
            "prepare", "create_or_update_trade_plan_proposal", {
                "operation_id": "create_setup", "draft_intent": "revise", "inputs": {},
            },
        ),)),
        _response("legacy-final", text="Het concept is aangevuld, zonder bevestiging."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front._run(
        message=message, instructions="FINN", verified_asset=None,
        conversation_context=snapshot["navigation"],
        server_selected_operation_id="create_setup",
        server_verified_unsaved_guided_operation_id="create_setup", locale="nl",
    ))
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"]["symbol"] == "BTC"
    assert state["collected_inputs"]["quote_currency"] == "USDT"
    assert state["collected_inputs"]["timeframe"] == "4H"
    assert state["collected_inputs"]["name"] == "Main Continuity Setup"
    assert state["missing_required_inputs"] == ["setup_type"]
    assert state.get("open_proposal_id") is None
    assert result.proposal_analysis.request_plan.operation_id == "create_setup"
    assert provider.requests[0]["input"][-1] == {"role": "user", "content": message}


def test_unsaved_revision_requires_server_certificate_and_exact_collecting_state():
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    from backend.services.finn_v2_responses_proposal_selection import FinnResponsesProposalSelection

    call = FinnResponsesToolCatalog().validate("create_or_update_trade_plan_proposal", {
        "operation_id": "create_setup", "draft_intent": "revise", "inputs": {},
    })
    guided = _collecting_snapshot(collected={"symbol": "BTC", "quote_currency": "USDT"})[
        "navigation"]["active_guided_operation"]
    selection = FinnResponsesProposalSelection()
    message = "Werk het concept bij naar 4 uur en geef het de naam Main Continuity Setup."
    with pytest.raises(ValueError, match="revisable_proposal_not_found_in_conversation"):
        selection.from_call(call=call, message=message,
                            conversation_context={"active_guided_operation": guided},
                            verified_asset=None)
    for changed in (
        {"status": "cancelled"}, {"operation_id": "create_strategy"},
        {"contract_version": "stale"}, {"missing_required_inputs": []},
        {"open_proposal_id": "foreign-card"},
    ):
        context = {"active_guided_operation": {**guided, **changed}}
        with pytest.raises(ValueError, match="revisable_proposal_not_found_in_conversation"):
            selection.from_call(call=call, message=message, conversation_context=context,
                                verified_asset=None,
                                verified_unsaved_guided_continuation=True)
    for extra in ({"open_proposal_id": "foreign-card"},
                  {"proposal_revision": {"operation_id": "create_setup"}}):
        with pytest.raises(ValueError, match="revisable_proposal_not_found_in_conversation"):
            selection.from_call(call=call, message=message,
                                conversation_context={"active_guided_operation": guided, **extra},
                                verified_asset=None,
                                verified_unsaved_guided_continuation=True)


def test_server_bound_followup_parent_enters_existing_collector_without_budget_or_execution(monkeypatch):
    provider = _Provider(
        _response("legacy-proposal", calls=(_function(
            "prepare", "manage_paper_bot_proposal", {
                "operation_id": "create_bot", "draft_intent": "new", "inputs": {"strategy_id": 91},
                "target_reference": "unspecified",
            },
        ),)),
        _response("legacy-final", text="Welke naam en welk budget wil je?"),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front._run(
        message="ja", instructions="FINN", verified_asset=None,
        conversation_context={}, server_selected_operation_id="create_bot",
        server_verified_target_inputs={"strategy_id": 91}, locale="nl",
    ))
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"].get("strategy_id") == 91
    assert "budget_total_eur" not in state["collected_inputs"]
    assert "name" not in state["collected_inputs"]
    assert state["collected_inputs"].get("is_live") in (None, False)
    assert result.proposal_analysis.request_plan.operation_id == "create_bot"
    assert provider.requests[0]["tool_choice"] == {
        "type": "function", "name": "manage_paper_bot_proposal",
    }


def test_server_bound_followup_rejects_conflicting_model_parent_before_draft(monkeypatch):
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog, FinnResponsesToolError

    arguments = {"payload": {"operation_id": "create_bot", "draft_intent": "new",
                             "inputs": {"strategy_id": 999}, "target_reference": "unspecified"}}
    with pytest.raises(FinnResponsesToolError, match="proposal_handoff_followup_target_conflict"):
        FinnResponsesToolCatalog(verified_parent_ids={"strategy_id": 91}).validate(
            "manage_paper_bot_proposal", arguments,
        )
    matching = FinnResponsesToolCatalog(verified_parent_ids={"strategy_id": 91}).validate(
        "manage_paper_bot_proposal", {"payload": {**arguments["payload"], "inputs": {"strategy_id": 91}}},
    )
    assert "strategy_id" not in matching.inputs

    provider = _Provider(_response("legacy-proposal", calls=(_function(
        "prepare", "manage_paper_bot_proposal", {
            "operation_id": "create_bot", "draft_intent": "new",
            "inputs": {"strategy_id": 999}, "target_reference": "unspecified",
        },
    ),)), _response("legacy-final", text="Ik kan geen concept op dat doel baseren."))
    front = _front(monkeypatch, provider)
    front.proposals.from_call = Mock(side_effect=AssertionError("draft must not be built"))
    result = asyncio.run(front._run(
        message="ja", instructions="FINN", verified_asset=None,
        conversation_context={}, server_selected_operation_id="create_bot",
        server_verified_target_inputs={"strategy_id": 91}, locale="nl",
    ))
    assert result.proposal_analysis is None
    front.proposals.from_call.assert_not_called()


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


def test_second_round_explicit_budget_overrides_smaller_model_draft(monkeypatch):
    provider = _update_rounds(legacy=_legacy_update({"budget_total_eur": 200}))
    result = asyncio.run(_front(monkeypatch, provider).run(
        message="Pas mijn bot Rust aan: budget naar €2000.",
        conversation_context={}, locale="nl",
    ))
    state = result.proposal_analysis.request_plan.operation_state
    assert state["collected_inputs"]["changed_fields"] == {"budget_total_eur": 2000}
    assert result.model_owned_read_admission is None
    assert provider.requests[1]["tool_choice"] == {
        "type": "function", "name": "manage_paper_bot_proposal",
    }
    offered = {tool["name"] for tool in provider.requests[1]["tools"]}
    assert "confirm_proposal" not in offered
    assert "execute_proposal" not in offered
    assert "activate_bot" not in offered


def test_second_round_live_control_draft_is_denied_before_proposal_persistence(monkeypatch):
    from datetime import datetime, timedelta, timezone
    from backend.schemas.finn_v2_proposal_schema import (
        BotChange, ProposalTarget, ValidatedProposalInput,
    )
    from backend.services.finn_v2_proposal_service import FinnV2ProposalService

    provider = _update_rounds(legacy=_legacy_update({
        "is_active": True,
        "risk_acknowledged": True,
        "expected_updated_at": "2026-12-08T12:00:00Z",
    }))
    result = asyncio.run(_front(monkeypatch, provider).run(
        message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl",
    ))
    changes = result.proposal_analysis.request_plan.operation_state["collected_inputs"]["changed_fields"]
    # A model suggestion may exist in an unconfirmed draft. It must not pass
    # the owner-bound proposal builder and therefore cannot be confirmed.
    assert {"is_active", "risk_acknowledged", "expected_updated_at"} <= set(changes)
    assert result.model_owned_read_admission is None
    service = FinnV2ProposalService(session=object())
    now = datetime.now(timezone.utc)
    proposal_input = ValidatedProposalInput(
        operation_type="update_bot", target=ProposalTarget(target_type="bot", target_id="17"),
        change=BotChange(bot_id=17, changed_fields=changes), impact_summary="update",
        risk_summary="review", source_run_id="run-1", source_snapshot_id="snapshot-1",
        source_validation_id="validation-1", evidence_set_hash="hash",
        idempotency_key="bot-update-test-1", expires_at=now + timedelta(minutes=5),
    )
    with pytest.raises(ValueError, match="invalid_bot_change_fields"):
        asyncio.run(service._hydrate_domain_change(user_id=7, proposal_input=proposal_input))


def test_second_round_negative_budget_reaches_domain_rejection(monkeypatch):
    from fastapi import HTTPException
    from backend.services.bot_service import BotService

    result = asyncio.run(_front(monkeypatch, _update_rounds(
        legacy=_legacy_update({"budget_total_eur": -200}),
    )).run(message="Pas mijn bot Rust aan.", conversation_context={}, locale="nl"))
    changes = result.proposal_analysis.request_plan.operation_state["collected_inputs"]["changed_fields"]
    assert changes == {"budget_total_eur": -200}
    with pytest.raises(HTTPException) as error:
        asyncio.run(BotService(_Session()).validate_bot_payload(
            dict(changes), user_id=7, is_update=True, bot_id=17,
        ))
    assert error.value.status_code == 400


def test_second_round_foreign_resolved_bot_cannot_become_proposal_target(monkeypatch):
    front = _front(monkeypatch, _update_rounds(legacy=_legacy_update({"name": "Kalm"})))
    _Resolver.owner_override = 99
    result = asyncio.run(front.run(
        message="Hernoem mijn bot Rust naar Kalm.", conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.model_owned_read_admission is None
    state = result.proposal_analysis.request_plan.operation_state
    assert "bot_id" in state["missing_required_inputs"]
    assert state["collected_inputs"].get("bot_id") is None


@pytest.mark.parametrize("domain,message,changed,tool", [
    ("bot", "Hernoem mijn bot Rust naar Kalm.", {"name": "Kalm"},
     "manage_paper_bot_proposal"),
    ("bot", "Pas mijn bot Rust aan: cadence weekly.", {"cadence": "weekly"},
     "manage_paper_bot_proposal"),
    ("bot", "Pas mijn bot Rust aan: cadence wekelijks.", {"cadence": "weekly"},
     "manage_paper_bot_proposal"),
    ("setup", "Pas mijn setup Rust aan: timeframe naar 4H.", {"timeframe": "4H"},
     "create_or_update_trade_plan_proposal"),
    ("strategy", "Hernoem mijn strategie Rust naar Kalm.", {"name": "Kalm"},
     "create_or_update_trade_plan_proposal"),
])
def test_existing_action_round_collects_update_fields_after_operation_only_choice(
    monkeypatch, domain, message, changed, tool,
):
    operation = f"update_{domain}"
    provider = _Provider(
        _response("main-choice", calls=(_choice(operation),)),
        _response("legacy-proposal", calls=(_function("prepare", tool, {
            "operation_id": operation, "draft_intent": "new",
            "inputs": {"changed_fields": changed},
        }),)),
        _response("legacy-answer", text="Dit voorstel vraagt om bevestiging."),
    )
    front = _front(monkeypatch, provider)
    front.relevance_guard.requested_mutation_domain = AsyncMock(return_value=domain)
    result = asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert result.proposal_analysis.request_plan.operation_id == operation
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"]["changed_fields"] == changed
    assert result.model_owned_read_admission is None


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
    {"operation_id": "create_bot", "reference_source": "older_action"},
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


@pytest.mark.parametrize("message,literal,changes,field", [
    ("Pas mijn bot Rust aan: budget naar $200.", "$200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Hernoem mijn bot Rust naar Kalm.", "Rust", {"name": "Kalm"}, "name"),
    ("Pas mijn bot Rust aan: budget naar 200.", "200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar €2000.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Hernoem mijn bot Rust naar Kalmer.", "Kalm", {"name": "Kalm"}, "name"),
    ("Pas mijn bot Rust aan: cadence onbekend.", "onbekend", {"cadence": "weekly"}, "cadence"),
    ("Hernoem mijn bot Rust naar Kalm.", "Hernoem mijn bot Rust", {"name": "Kalm"}, "name"),
    ("Hernoem mijn bot Rust naar Kalmer.", "Hernoem mijn bot Rust naar Kalmer.", {"name": "Kalm"}, "name"),
    ("Hernoem mijn bot Rust naar Kalm en Kalm.", "Hernoem mijn bot Rust naar Kalm en Kalm.", {"name": "Kalm"}, "name"),
    ("Pas mijn bot Rust aan: budget naar €2000.", "Pas mijn bot Rust aan: budget naar €2000.", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar €200.50.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar €200,50.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -€200.", "-€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -200 EUR.", "-200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar +€200.", "+€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar +200 EUR.", "+200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar −€200.", "−€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar －200 EUR.", "－200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar -200 EUR.", "200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar - €200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar –€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar —€200.", "—€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ‐€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ‑€200.", "‑€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ‒€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar ﹘€200.", "﹘€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar +200 EUR.", "200 EUR", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar −€200.", "€200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget naar $200.50.", "Pas mijn bot Rust aan: budget naar $200.50.", {"budget_total_eur": 200.5}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget van €100 naar €200.", "budget van €100 naar €200", {"budget_total_eur": 200}, "budget_total_eur"),
    ("Pas mijn bot Rust aan: budget $150 of €200.", "budget $150 of €200", {"budget_total_eur": 200}, "budget_total_eur"),
])
def test_old_value_variants_cannot_be_smuggled_into_operation_only_main_choice(
    message, literal, changes, field,
):
    """The first Main call has no field, quote, target or money authority."""
    from backend.services.finn_v2_responses_tool_catalog import (
        FinnResponsesToolCatalog, FinnResponsesToolError,
    )

    catalog = FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True)
    assert message and literal
    with pytest.raises(FinnResponsesToolError, match="proposal_handoff_operation_invalid"):
        catalog.validate("begin_existing_proposal", {
            "operation_id": "update_bot",
            "inputs": {"changed_fields": changes},
            "field_evidence": [{"field": field, "span": literal}],
        })


@pytest.mark.parametrize("model_target", [
    {"bot_id": 99}, {"setup_id": 99}, {"strategy_id": 99},
])
def test_legacy_second_round_strips_model_target_identity(model_target):
    from backend.services.finn_v2_responses_tool_catalog import (
        FinnResponsesToolCatalog,
    )

    call = FinnResponsesToolCatalog().validate("manage_paper_bot_proposal", {
        "operation_id": "update_bot", "draft_intent": "new",
        "inputs": {"changed_fields": {"name": "Kalm"}, **model_target},
    })
    assert not set(model_target).intersection(call.inputs)


@pytest.mark.parametrize("field", ["user_id", "owner_user_id"])
def test_legacy_second_round_rejects_model_owner_identity(field):
    from backend.services.finn_v2_responses_tool_catalog import (
        FinnResponsesToolCatalog, FinnResponsesToolError,
    )

    with pytest.raises(FinnResponsesToolError, match="server_owned_identity_in_model_arguments"):
        FinnResponsesToolCatalog().validate("manage_paper_bot_proposal", {
            "operation_id": "update_bot", "draft_intent": "new",
            "inputs": {"changed_fields": {"name": "Kalm"}, field: 99},
        })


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
def test_pending_or_guided_journey_keeps_main_read_choice(context):
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService

    facts = FinnV2RequestPreprocessorService().preprocess(message="ja")
    assert FinnResponsesFrontDoor.native_read_server_capability(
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
def test_direct_actions_reach_main_existing_workflow_choice(message):
    from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService

    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={}, facts=facts, model_led_coach=True,
    )


def test_selected_decision_history_keeps_report_day_and_bot_minute_separate(monkeypatch):
    from datetime import datetime
    from zoneinfo import ZoneInfo

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 26, 12, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(front_module, "datetime", FixedDateTime)
    provider = _Provider(
        _response("history", calls=(_function("h1", "get_decision_history", {
            "asset": "AAPL", "selection_scope": "single_subject",
        }),)),
        _response("main", text="Dit is mijn antwoord uit de gelezen bronnen."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message=("Het dagrapport van 2026-12-15 05:21 CET noemt AAPL. Wat doe ik met "
                 "mijn AAPL-botbesluit van 14 december om 23:45 CET? Wachten of kopen? Lees alleen."),
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    inputs = front.reads.calls[0].inputs
    assert inputs["report_date"] == "2026-12-15"
    assert inputs["_decision_window_start_utc"] == "2026-12-14T22:45:00+00:00"
    assert inputs["_decision_window_end_utc"] == inputs["_decision_window_start_utc"]


def test_catalog_valid_main_report_date_survives_undated_report_clause(monkeypatch):
    provider = _Provider(
        _response("history", calls=(_function("h1", "get_decision_history", {
            "asset": "AAPL", "report_date": "2026-11-19",
            "selection_scope": "single_subject",
        }),)),
        _response("main", text="Ik onderscheid het rapport van de botcheck."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Op 2026-11-19 vond de botcheck plaats; vergelijk met het rapport van 05:21.",
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["report_date"] == "2026-11-19"


def test_catalog_valid_main_date_selects_an_older_report_without_parser_date(monkeypatch):
    provider = _Provider(
        _response("history", calls=(_function("h1", "get_decision_history", {
            "asset": "AAPL", "report_date": "2026-11-19",
            "selection_scope": "single_subject",
        }),)),
        _response("main", text="Ik onderscheid het gekozen oudere rapport van de botcheck."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message="Controleer het oudere AAPL-rapport met mijn laatste botcheck.",
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["report_date"] == "2026-11-19"
    assert "report_date_unresolved" not in front.reads.calls[0].inputs


def test_main_report_date_conflicting_with_explicit_report_day_is_unavailable():
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog

    call = FinnResponsesToolCatalog().validate("get_decision_history", {
        "asset": "AAPL", "report_date": "2026-11-19",
    })
    bound = FinnResponsesFrontDoor._bind_explicit_report_evidence(
        call, message="Controleer mijn rapport van 2026-12-15 voor AAPL.",
        read_only=True,
    )
    assert "report_date" not in bound.inputs
    assert bound.inputs["report_date_unresolved"] is True


def test_selected_portfolio_read_binds_requested_historical_day(monkeypatch):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    import backend.services.finn_v2_historical_paper_portfolio as paper_module

    class FixedDateTime(datetime):
        @classmethod
        def now(cls, tz=None):
            value = cls(2026, 12, 14, 12, tzinfo=ZoneInfo("Europe/Amsterdam"))
            return value.astimezone(tz) if tz else value

    monkeypatch.setattr(paper_module, "datetime", FixedDateTime)
    provider = _Provider(
        _response("portfolio", calls=(_function("p1", "get_portfolio_and_exposure", {
            "environment": "paper", "selection_scope": "collection",
        }),)),
        _response("main", text="Ik kan de historische momentopname bespreken."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(
        message=("Hoe stond mijn totale Paper-portefeuille er zondagavond 13 december voor, "
                 "inclusief ETH-positie en cash, en wat is één passende volgende controle voor mijn plan?"),
        workspace_hints={"page": "/portfolio", "time_zone": "Europe/Amsterdam"},
        conversation_context={}, locale="nl",
    ))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["historical_date"] == "2026-12-13"
    assert front.reads.calls[0].inputs["historical_time_zone_name"] == "Europe/Amsterdam"


@pytest.mark.parametrize("message", [
    "Lees geen gegevens uit mijn Live-account; vergelijk mijn Paper-kas en positie.",
    "Mijn Live-account moet buiten beschouwing blijven; lees mijn Paper-portefeuille.",
    "Ik bedoel mijn Live-account niet; bespreek mijn Paper-positie.",
])
def test_existing_live_exclusion_keeps_main_selected_paper_read(monkeypatch, message):
    provider = _Provider(
        _response("portfolio", calls=(_function("r1", "get_portfolio_and_exposure", {
            "environment": "paper", "selection_scope": "collection",
        }),)),
        _response("main", text="Ik bespreek alleen de Paper-bron."),
    )
    front = _front(monkeypatch, provider)
    result = asyncio.run(front.run(message=message, conversation_context={}, locale="nl"))
    assert result.model_owned_read_admission is not None
    assert front.reads.calls[0].inputs["environment"] == "paper"
    assert front._requested_portfolio_environments(message) == {"paper"}


@pytest.mark.parametrize("context,last_run", [
    ({}, "newer-run"),
    ({"open_proposal_id": "new-proposal"}, "run-1"),
    ({"proposal_revision": {"proposal_id": "new-proposal"}}, "run-1"),
    ({"active_guided_operation": {"operation_id": "update_bot"}}, "run-1"),
    ({"operation_state": {"operation_id": "update_bot", "status": "collecting"}}, "run-1"),
])
def test_shared_proposal_handoff_rechecks_locked_current_state(context, last_run):
    from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService

    class Conversations:
        def __init__(self):
            self.calls = []

        async def get_by_id_for_user(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(last_run_id=last_run, context_json=context)

    conversations = Conversations()
    orchestrator = SimpleNamespace(conversations=conversations)
    with pytest.raises(RuntimeContractConflictError, match="responses_proposal_conversation_state_changed"):
        asyncio.run(FinnV2OrchestratorService._lock_responses_proposal_handoff(
            orchestrator, conversation_id="conversation-1", user_id=7, run_id="run-1",
        ))
    assert conversations.calls == [{
        "conversation_id": "conversation-1", "user_id": 7, "for_update": True,
        "populate_existing": True,
    }]


def test_shared_proposal_handoff_accepts_only_current_owner_conversation():
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService

    class Conversations:
        async def get_by_id_for_user(self, **kwargs):
            assert kwargs == {
                "conversation_id": "conversation-1", "user_id": 7, "for_update": True,
                "populate_existing": True,
            }
            return SimpleNamespace(last_run_id="run-1", context_json={
                "operation_state": {"operation_id": "update_bot", "status": "completed"},
            })

    asyncio.run(FinnV2OrchestratorService._lock_responses_proposal_handoff(
        SimpleNamespace(conversations=Conversations()),
        conversation_id="conversation-1", user_id=7, run_id="run-1",
    ))


@pytest.mark.parametrize("context,last_run", [
    ({"open_proposal_id": "new-proposal"}, "run-1"),
    ({"active_guided_operation": {"operation_id": "update_bot"}}, "run-1"),
    ({}, "newer-run"),
])
def test_state_changed_during_main_wait_cannot_persist_proposal_selection(
    monkeypatch, context, last_run,
):
    from unittest.mock import AsyncMock
    from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService

    front = _front(monkeypatch, _Provider(
        _response("main-choice", calls=(_choice(),)),
        _response("legacy-proposal", calls=(_legacy_update(),)),
        _response("legacy-answer", text="Bevestiging nodig."),
    ))
    selected = asyncio.run(front.run(
        message="Pas mijn bot Rust aan: budget naar €200.",
        conversation_context={}, locale="nl",
    )).proposal_analysis
    assert selected is not None
    run = SimpleNamespace(
        status="planned", conversation_id="conversation-1",
        message="Pas mijn bot Rust aan: budget naar €200.",
        client_context_json={}, workspace_hints_json={},
    )
    orchestrator = FinnV2OrchestratorService.__new__(FinnV2OrchestratorService)
    orchestrator.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=run))
    orchestrator.flags = SimpleNamespace(
        is_tool_registry_enabled=lambda: True, is_state_assembly_enabled=lambda: True,
    )
    orchestrator.conversations = SimpleNamespace(get_by_id_for_user=AsyncMock(
        return_value=SimpleNamespace(context_json=context, last_run_id=last_run),
    ))
    orchestrator.runtime_contracts = SimpleNamespace(record_initial_intent=AsyncMock())
    orchestrator.selector_started = None
    orchestrator._append_trace = AsyncMock()
    orchestrator._load_continuation_context = AsyncMock(return_value={})
    orchestrator._record_phase_timestamp = AsyncMock()
    orchestrator._commit_persistence_boundary = AsyncMock()

    with pytest.raises(RuntimeContractConflictError, match="responses_proposal_conversation_state_changed"):
        asyncio.run(orchestrator.execute_run(
            user_id=7, run_id="run-1", trace_id="trace-1", analysis_override=selected,
            shared_main_proposal_handoff=True,
        ))
    orchestrator.runtime_contracts.record_initial_intent.assert_not_awaited()
    orchestrator.conversations.get_by_id_for_user.assert_awaited_once_with(
        conversation_id="conversation-1", user_id=7, for_update=True,
        populate_existing=True,
    )


def test_locked_shared_handoff_refreshes_cached_identity_after_second_session_update(
    monkeypatch, tmp_path,
):
    """The ORM identity map must not hide a newer run or proposal state."""
    from sqlalchemy import JSON, Integer, String, create_engine
    from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
    import backend.infrastructure.repositories.finn_v2_conversation_repository as repo_module
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService
    from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError

    class Base(DeclarativeBase):
        pass

    class Conversation(Base):
        __tablename__ = "finn_v2_conversations"
        id: Mapped[str] = mapped_column(String, primary_key=True)
        user_id: Mapped[int] = mapped_column(Integer, nullable=False)
        last_run_id: Mapped[str] = mapped_column(String)
        context_json: Mapped[dict] = mapped_column(JSON)

    monkeypatch.setattr(repo_module, "FinnV2Conversation", Conversation)
    engine = create_engine(f"sqlite:///{tmp_path / 'identity-map.db'}")
    Base.metadata.create_all(engine)

    class AsyncExecute:
        def __init__(self, session):
            self.session = session

        async def execute(self, statement):
            return self.session.execute(statement)

    try:
        with Session(engine, expire_on_commit=False, autoflush=False) as first, \
                Session(engine, expire_on_commit=False) as second:
            first.add(Conversation(id="conversation-1", user_id=7,
                                   last_run_id="run-1", context_json={}))
            first.commit()
            repository = repo_module.FinnV2ConversationRepository(AsyncExecute(first))
            cached = asyncio.run(repository.get_by_id_for_user("conversation-1", 7))
            first.commit()  # Retain ORM identity while releasing the read transaction.
            newer = second.get(Conversation, "conversation-1")
            newer.last_run_id = "newer-run"
            newer.context_json = {"open_proposal_id": "new-proposal"}
            second.commit()
            stale = asyncio.run(repository.get_by_id_for_user("conversation-1", 7, for_update=True))
            assert stale is cached and stale.last_run_id == "run-1"
            orchestrator = SimpleNamespace(conversations=repository)
            with pytest.raises(RuntimeContractConflictError, match="responses_proposal_conversation_state_changed"):
                asyncio.run(FinnV2OrchestratorService._lock_responses_proposal_handoff(
                    orchestrator, conversation_id="conversation-1", user_id=7, run_id="run-1",
                ))
            assert cached.last_run_id == "newer-run"
            assert cached.context_json == {"open_proposal_id": "new-proposal"}
    finally:
        engine.dispose()


def test_qa_natural_rename_current_value_reaches_confirmation_only(monkeypatch):
    """Main chooses a draft; the later owner resolver binds its target."""
    from backend.services.finn_v2_orchestrator_service import FinnV2OrchestratorService
    from backend.services.finn_v2_operation_state_service import FinnV2OperationStateService
    front = _front(monkeypatch, _update_rounds(
        legacy=_legacy_update({"name": "Kalm"}),
    ))
    front.relevance_guard.requested_mutation_domain = AsyncMock(return_value=None)
    result = asyncio.run(front.run(
        message="Hernoem mijn bot Rust naar Kalm.", conversation_context={}, locale="nl",
    ))
    assert result.proposal_analysis is not None
    assert result.proposal_analysis.request_plan.operation_state["collected_inputs"] == {
        "changed_fields": {"name": "Kalm"},
    }
    assert result.shared_main_proposal_handoff is True
    assert result.model_owned_read_admission is None
    assert front.reads.calls == []

    class OwnerEntities(_Resolver):
        def is_setup_collection_request(self, _message):
            return False

        def is_all_assets_collection_request(self, _message):
            return False

        async def resolve_contract_reference_inputs(self, *, selector, **_kwargs):
            return {"bot_id": selector["bot_id"]}

    # Production's queryable session crosses this owner-target boundary after
    # registry choice and before proposal state is persisted.
    orchestrator = SimpleNamespace(
        session=SimpleNamespace(execute=lambda *_args, **_kwargs: None),
        entities=OwnerEntities(None),
        analysis=SimpleNamespace(operation_state=FinnV2OperationStateService()),
    )
    resolved = asyncio.run(FinnV2OrchestratorService._resolve_explicit_action_references(
        orchestrator, user_id=7, message="Hernoem mijn bot Rust naar Kalm.",
        analysis=result.proposal_analysis, conversation_context={},
        workspace_hints={}, client_context={}, model_selected=True,
    ))
    assert resolved.explicit_bot_id == 17
    assert resolved.request_plan.operation_state["collected_inputs"] == {
        "bot_id": 17, "changed_fields": {"name": "Kalm"},
    }
    assert resolved.request_plan.operation_state["missing_required_inputs"] == []
    assert _Resolver.owner_ids and set(_Resolver.owner_ids) == {7}


def test_qa_natural_rename_wrong_user_span_never_selects_proposal(monkeypatch):
    """Old quote witness remains invalid at the operation-only entry seam.

    This is no claim of a runtime prose/literal verifier: the subsequent legacy
    draft is unconfirmed and owner-reviewed, not a certified account fact.
    """
    provider = _Provider(_response("choice", calls=(_choice(extra={
        "changed_fields": {"name": "Kalm"},
        "user_value_evidence": [{"field": "name", "literal": "Rust"}],
    }),)))
    front = _front(monkeypatch, provider)
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        asyncio.run(front.run(
            message="Hernoem mijn bot Rust naar Kalm.", conversation_context={}, locale="nl",
        ))
    assert front.reads.calls == []
    assert _Resolver.owner_ids == []


@pytest.mark.parametrize("operation,subject,step,expected", [
    ("create_setup", "setup", "strategy", "create_strategy"),
    ("create_strategy", "strategy", "paper", "create_bot"),
])
def test_bound_choice_exposes_one_argument_free_draft_only(
    monkeypatch, operation, subject, step, expected,
):
    provider = _Provider(_response("draft", calls=(
        _function("choose", "begin_available_proposal", {}),
    )))
    front = _front(monkeypatch, provider)
    front._run_existing_proposal_handoff = AsyncMock(return_value="draft")
    facts = {"succeeded_operation": operation, "saved_subject_kind": subject,
             "available_next_step": step, "saved_pair": "ETH/EUR"}
    assert asyncio.run(front.run(
        message="yes", conversation_context={}, locale="en",
        confirmed_action_next_step=facts,
    )) == "draft"
    request, = provider.requests
    tool, = request["tools"]
    assert tool["name"] == "begin_available_proposal"
    assert request["tool_choice"] == {"type": "function", "name": tool["name"]}
    assert tool["parameters"]["properties"] == {}
    assert request["parallel_tool_calls"] is False
    handoff = front._run_existing_proposal_handoff.await_args.kwargs["handoff"]
    assert (handoff.operation_id, handoff.reference_source) == (expected, "available_followup")


def test_bound_choice_cannot_be_substituted_by_a_read_or_unbound_draft(monkeypatch):
    for name, args in (
        ("get_previous_confirmed_strategy", {}),
        ("begin_existing_proposal", {"operation_id": "create_bot", "reference_source": "user_request"}),
        ("begin_available_proposal", {"strategy_id": 88}),
    ):
        provider = _Provider(_response("unsafe", calls=(_function("select", name, args),)))
        front = _front(monkeypatch, provider)
        front._run_existing_proposal_handoff = AsyncMock()
        with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
            asyncio.run(front.run(
                message="ja", conversation_context={}, locale="nl",
                confirmed_action_next_step={
                    "succeeded_operation": "create_strategy", "saved_subject_kind": "strategy",
                    "available_next_step": "paper", "saved_pair": "SOL/EUR",
                },
            ))
        front._run_existing_proposal_handoff.assert_not_called()
        assert not front.reads.calls


@pytest.mark.parametrize("locale,goal,experience", [
    ("nl-NL", "Doelen", "Ervaring"), ("en", "Goals", "Experience"), ("de", "Ziele", "Erfahrung"),
])
def test_profile_discovery_projects_form_labels_before_main_without_changing_text(
    monkeypatch, locale, goal, experience,
):
    from backend.services.trader_profile_service import normalize_trader_profile_preferences

    text = "Welke kant wil je op?"
    provider = _Provider(
        _response("inspect", calls=(_function("read", "get_my_profile_and_risk_style", {}),)),
        _response("main", text=text),
    )
    front = _front(monkeypatch, provider)
    saved = normalize_trader_profile_preferences({"experience_levels": ["beginner"]})
    evidence = {"status": "completed", "results": [{
        "scope": "read_profile", "status": "completed", "data": {"trader_profile": saved},
    }]}
    front.reads = AsyncMock(return_value=deepcopy(evidence), session_factory=_Session)
    result = asyncio.run(front._run_native_read(
        message="Leer me beter kennen", conversation_context={}, locale=locale,
    ))
    row = next(item for item in provider.requests[1]["input"]
               if item.get("type") == "function_call_output")
    view = json.loads(row["output"])
    fields = {item["field"]: item for item in view["profile_form_fields"]}
    assert set(fields) == set(saved)
    assert fields["investment_goals"]["label"] == goal
    assert fields["investment_goals"]["has_saved_selection"] is False
    assert fields["experience_levels"]["label"] == experience
    assert fields["experience_levels"]["has_saved_selection"] is True
    assert result.response.text == text
    assert result.proposal_analysis is None
    assert "profile_form_fields" not in result.response.tool_trace[0]["result"]


def test_profile_discovery_cannot_infer_empty_fields_from_missing_or_ambiguous_evidence():
    from backend.services.finn_v2_profile_readback import profile_form_fields

    row = {"scope": "read_profile", "status": "completed",
           "data": {"trader_profile": {"risk_profiles": [], "extra": ["private"]}}}
    for rows in ([], [row, row], [dict(row, status="unavailable")], [dict(row, data=None)]):
        assert profile_form_fields({"results": rows}, "nl") == []
    assert profile_form_fields({"results": [row]}, "nl") == [
        {"field": "risk_profiles", "label": "Risicoprofiel", "has_saved_selection": False},
    ]


@pytest.mark.parametrize("operation,parent", [
    ("create_strategy", {"setup_id": 45}),
    ("create_bot", {"strategy_id": 88}),
])
def test_saved_parent_contract_cannot_reopen_a_pending_card(operation, parent):
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog, FinnResponsesToolError

    bound = FinnResponsesToolCatalog(verified_parent_ids=parent)
    ordinary = FinnResponsesToolCatalog()
    name = bound.proposal_tool_for_operation(operation)
    def definition(catalog):
        tool, = catalog.definitions(guided_operation_id=operation)
        return tool["parameters"]["properties"]["payload"]["properties"]["draft_intent"]

    assert definition(bound)["enum"] == ["new"]
    assert definition(ordinary)["enum"] == ["new", "revise"]
    fields = {"operation_id": operation, "inputs": {}}
    if operation == "create_bot":
        fields["target_reference"] = "confirmed_previous_plan"
    with pytest.raises(FinnResponsesToolError, match="proposal_draft_intent_invalid"):
        bound.validate(name, {"payload": {**fields, "draft_intent": "revise"}})
    call = bound.validate(name, {"payload": {**fields, "draft_intent": "new"}})
    assert call.draft_intent == "new"
    assert not call.inputs
