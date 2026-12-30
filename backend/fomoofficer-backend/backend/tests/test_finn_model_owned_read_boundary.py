from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from backend.domain.finn_v2_runtime_contract import RuntimeContractConflictError
from backend.services.finn_v2_model_owned_read import admit_model_owned_read, shadow_read_quality
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesVerifiedAnswer
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_loop import (
    _final_message_text, _native_final_message_text, _native_read_public_text,
)
from backend.services.finn_v2_run_service import (
    FinnV2RunService, _native_unverified_read_state, _owner_visible_turns,
    _trusted_cursor_previous_response, _trusted_latest_factual_response,
    _trusted_noncompleted_previous_response,
)
from backend.services.finn_v2_verified_turn_context import project_verified_turn
from backend.services.finn_v2_read_source_binding import ReadSourceScope, bind_current_read_source
from backend.services.finn_v2_read_time_projection import project_read_time_provenance
from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import (
    FinnV2RuntimeContractRepository,
)
from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService


def _read_response(*, name="get_active_plan_and_strategy", arguments=None, output=None):
    trace = ({"call_id": "call-1", "name": name, "arguments": arguments or {},
              "status": "completed", "result": output or {"status": "completed", "results": []}},)
    return SimpleNamespace(
        text="Mijn opgeslagen basisinleg is €400.", response_id="provider-1",
        tool_trace=trace, model_led_coach=True, answer_kind="free_text",
    )


def _admit(response, **changes):
    options = dict(run_id="run-1", user_id=7, response=response,
                   catalog=FinnResponsesToolCatalog(), read_only=True,
                   selected_proposal=False, pending_operation=False,
                   explicit_operation=False, open_draft=False)
    options.update(changes)
    return admit_model_owned_read(**options)


def test_server_catalog_read_admission_binds_owner_run_text_and_trace():
    response = _read_response()
    admitted = _admit(response)
    assert admitted is not None
    assert admitted.matches(run_id="run-1", user_id=7, response=response)
    assert admitted.matches_exchange(
        run_id="run-1", user_id=7, response_id="provider-1",
        text=response.text, trace=list(response.tool_trace),
    )
    assert not admitted.matches(run_id="foreign", user_id=7, response=response)
    assert not admitted.matches(run_id="run-1", user_id=8, response=response)
    assert not admitted.matches_exchange(
        run_id="run-1", user_id=7, response_id="provider-1",
        text="Een herschreven antwoord.", trace=list(response.tool_trace),
    )
    response.tool_trace[0]["result"]["proposal_id"] = "proposal-1"
    assert not admitted.matches(run_id="run-1", user_id=7, response=response)


def test_source_free_native_read_has_empty_evidence_and_no_fact_pass_claim():
    response = _read_response()
    response.tool_trace = ()
    admitted = _admit(response)
    assert admitted is not None
    service, _state = _service_with_exchange(response)
    asyncio.run(service.complete_responses_read(
        run_id="run-1", user_id=7, response_id=response.response_id,
        answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
        verifier_ran=False, model_owned_read_admission=admitted,
    ))
    public = service.runs.update_status.await_args.kwargs["response_json"]
    assert public["content"] == response.text
    assert public["evidence"] == []
    assert public["verifier_status"] == "not_run"
    assert public["reasoning_provenance"]["factual_verification_status"] == "not_run"


def test_front_door_keeps_original_main_public_text_before_legacy_renderers():
    original = "Dit opgeslagen plan past bij de eerder opgegeven swingstijl."

    class Responses:
        def __init__(self):
            self.calls = []
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="get_active_plan_and_strategy",
                                                        arguments=json.dumps({"asset": "AAPL", "quote_currency": "USD",
                                                                              "selection_scope": "single_subject"}))]),
                SimpleNamespace(id="main-1", status="completed", output_text=original, output=[]),
            ]

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return self.items.pop(0)

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )

    async def read(_call):
        return {"status": "completed", "results": []}

    front.reads = read
    prepared = asyncio.run(front.run(
        message="Wat zegt mijn AAPL/USD-plan over mijn swingstijl? Lees alleen.",
        instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset="AAPL", locale="nl",
    ))
    assert prepared.proposal_analysis is None
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == original
    assert prepared.model_owned_read_admission.matches(
        run_id="run-1", user_id=7, response=prepared.response)
    assert front.client.responses.calls[0]["tool_choice"] == "auto"
    assert all(item["name"] in (
        FinnResponsesToolCatalog().read_tools | FinnResponsesToolCatalog().evaluation_contracts
    )
               for item in front.client.responses.calls[0]["tools"])
    assert "text" not in front.client.responses.calls[1]


def test_native_read_enters_before_legacy_content_selection_for_evaluate_question():
    original = "De score is 99."  # Deliberately wrong versus the owner read's 55.

    class Responses:
        def __init__(self):
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="get_active_plan_and_strategy",
                                                        arguments=json.dumps({"asset": "SPY", "quote_currency": "USD"}))]),
                SimpleNamespace(id="main-1", status="completed", output_text=original, output=[]),
            ]

        async def create(self, **_kwargs):
            return self.items.pop(0)

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    seen = []

    async def read(call):
        seen.append(call)
        return {"status": "completed", "results": [{"scope": "read_asset_scores",
                "status": "completed", "data": {"benchmark_score": 55, "pair": "SPY/USD"}}]}

    front.reads = read
    front._run = AsyncMock(side_effect=AssertionError("legacy content route ran"))
    prepared = asyncio.run(front.run(
        message="Wat betekent mijn SPY/USD-positie voor mijn opgeslagen SPY-plan? Lees alleen.",
        instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset="SPY", locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == original
    assert seen and seen[0].inputs["asset"] == "SPY"
    assert seen[0].inputs["quote_currency"] == "USD"


@pytest.mark.parametrize("message", [
    "Lees mijn trade-review #123 en mijn bevestigde les terug. Wat staat daarin? Alleen teruglezen; geen voorstel of actie.",
    "Kun je review #123 teruglezen en de bevestigde les noemen?",
    "Bevestig.",
])
def test_native_read_capability_does_not_take_discourse_polarity_as_action_authority(message):
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert facts.action_polarity == "confirm"
    assert facts.financial_execution_intent is False
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={}, facts=facts, model_led_coach=True)
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={"open_proposal_id": "owner-proposal"},
        facts=facts, model_led_coach=True)
    assert FinnResponsesFrontDoor.native_read_server_capability(
        message=message, context={"active_guided_operation": {
            "status": "collecting", "operation_id": "create_setup",
            "missing_required_inputs": ["name"]}},
        facts=facts, model_led_coach=True)


@pytest.mark.parametrize("message", [
    "Lees mijn trade-review #123 en mijn bevestigde les terug. Wat staat daarin? Alleen teruglezen; geen voorstel of actie.",
    "Kun je review #123 teruglezen en de bevestigde les noemen?",
    "Bevestig.",
])
def test_false_confirm_discourse_still_uses_native_main_without_operation(message):
    original = "Dit is alleen de zichtbare Main-reactie."

    class Responses:
        def __init__(self):
            self.calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(id="main-1", status="completed", output_text=original, output=[])

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    front._run = AsyncMock(side_effect=AssertionError("legacy content route ran"))
    prepared = asyncio.run(front.run(
        message=message, instructions=front._model_led_instructions("nl"),
        conversation_context={}, locale="nl",
    ))
    assert prepared.proposal_analysis is None
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == original
    assert prepared.response.tool_trace == ()
    assert responses.calls[0]["tool_choice"] == "auto"


@pytest.mark.parametrize("message,context", [
    ("Wat staat er in mijn AAPL/EUR-plan? Lees alleen.", {}),
    ("Wat staat er in mijn BTC/XYZ-plan? Lees alleen.", {}),
    ("De portefeuille, graag.", {"responses_clarification": {
        "reason": "coach_read_scope_choice", "original_message": "Wat bedoelde je?",
        "choices": ["je portefeuille", "het botbesluit"],
    }}),
])
def test_native_read_entry_does_not_restore_pair_or_read_scope_content_router(message, context):
    original = "Dit is de zichtbare Main-tekst."

    class Responses:
        def __init__(self):
            self.calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(id="main-1", status="completed", output_text=original, output=[])

    responses = Responses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=responses), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    front._run = AsyncMock(side_effect=AssertionError("legacy content route ran"))
    prepared = asyncio.run(front.run(
        message=message, instructions=front._model_led_instructions("nl"),
        conversation_context=context, locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == original
    assert responses.calls[0]["tool_choice"] == "auto"


def test_native_read_reuses_registered_owner_bound_evaluation_as_a_source():
    class Responses:
        def __init__(self):
            self.calls = []
            self.items = [
                SimpleNamespace(id="eval-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="evaluate_plan",
                                                        arguments=json.dumps({"asset": "SPY"}))]),
                SimpleNamespace(id="main-1", status="completed", output_text=(
                    "Ik kan je plan beoordelen voor zover de gelezen bronnen dat dragen."), output=[]),
            ]

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return self.items.pop(0)

    class Reads:
        def __init__(self):
            self.calls = []

        async def execute_tool(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(
                success=False, availability="unavailable", freshness_status="unknown",
                source="owner_database", asset="SPY", result=None,
                error_codes=["source_unavailable"], as_of=None,
            )

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    owner_reads = Reads()
    front.reads.reads = owner_reads
    prepared = asyncio.run(front.run(
        message="Beoordeel mijn opgeslagen SPY/USD-plan.", instructions="",
        conversation_context={}, verified_asset="SPY", locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == (
        "Ik kan je plan beoordelen voor zover de gelezen bronnen dat dragen."
    )
    assert owner_reads.calls and all(call["user_id"] == 7 and call["run_id"] == "run-1"
                                     for call in owner_reads.calls)
    instrument_reads = [call for call in owner_reads.calls
                        if call["tool_name"] in {"read_active_asset", "read_active_setup", "read_asset_scores"}]
    assert instrument_reads and all(call["selector"]["asset"] == "SPY"
                                    and call["selector"]["quote_currency"] == "USD"
                                    for call in instrument_reads)
    assert all("asset" not in call["selector"] for call in owner_reads.calls
               if call["tool_name"] == "read_portfolio")
    result = prepared.response.tool_trace[0]["result"]
    assert result["evaluation_operation_id"] == "evaluate_plan"
    assert result["assessment_status"] == "insufficient_evidence"
    assert "evaluate_plan" in {item["name"] for item in front.client.responses.calls[0]["tools"]}
    proposal_tools = [item for item in front.client.responses.calls[0]["tools"]
                      if item["name"].endswith("_proposal")]
    assert [item["name"] for item in proposal_tools] == ["begin_existing_proposal"]
    assert set(proposal_tools[0]["parameters"]["properties"]) == {
        "operation_id", "reference_source",
    }


@pytest.mark.parametrize("name,output", [
    ("evaluate_plan", {"status": "partial", "evaluation_operation_id": "evaluate_bot",
                       "assessment_status": "insufficient_evidence", "missing_required_scopes": [], "results": []}),
    ("evaluate_plan", {"status": "partial", "evaluation_operation_id": "evaluate_plan",
                       "assessment_status": "insufficient_evidence", "missing_required_scopes": [],
                       "proposal_id": "proposal-1", "results": []}),
    ("evaluate_plan", {"status": "partial", "evaluation_operation_id": "evaluate_plan",
                       "assessment_status": "evidence_collected_not_yet_judged",
                       "missing_required_scopes": ["not_registered"], "results": []}),
    ("get_active_plan_and_strategy", {"status": "completed",
                                      "evaluation_operation_id": "evaluate_plan", "results": []}),
])
def test_native_evaluation_receipt_cannot_be_forged_or_used_as_action(name, output):
    response = _read_response(name=name, output=output)
    assert _admit(response) is None


def test_registered_evaluation_receipt_is_sealed_to_owner_and_run():
    response = _read_response(name="evaluate_plan", output={
        "status": "partial", "evaluation_operation_id": "evaluate_plan",
        "assessment_status": "insufficient_evidence", "missing_required_scopes": ["scores"],
        "results": [],
    })
    admitted = _admit(response)
    assert admitted is not None
    assert admitted.matches(run_id="run-1", user_id=7, response=response)
    assert not admitted.matches(run_id="run-1", user_id=8, response=response)
    response.tool_trace[0]["result"]["evaluation_operation_id"] = "evaluate_bot"
    assert not admitted.matches(run_id="run-1", user_id=7, response=response)


def test_decision_history_model_guidance_does_not_promote_unknown_zone_to_cet():
    class Reads:
        async def execute_tool(self, **kwargs):
            data = ({"latest_bot_decisions": [{
                "bot_id": 21, "decision_source_time_raw": "2026-12-25 20:44:05",
                "decision_time_zone_verified": False,
                "decision_at_amsterdam": "25 december 2026 21:44 CET",
            }]} if kwargs["tool_name"] == "read_review_history" else {})
            return SimpleNamespace(
                success=True, availability="available", freshness_status="unknown",
                source="owner_database", asset="AAPL", result=data,
                error_codes=[], as_of=None,
            )

    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-1")
    executor.reads = Reads()
    result = asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_decision_history", {"asset": "AAPL"})))
    model_view = project_read_time_provenance(result)
    decision = next(row for row in model_view["results"]
                    if row["scope"] == "read_review_history")["data"]["latest_bot_decisions"][0]
    assert decision["decision_clock"]["zone_verified"] is False
    assert decision["decision_clock"]["instant"] is None
    assert "decision_at_amsterdam" not in decision
    boundary = model_view["evidence_boundary"]
    assert "decision_clock.zone_verified=true" in boundary
    assert "unknown-zone saved calendar" in boundary
    assert "do not leave it in UTC" not in boundary


@pytest.mark.parametrize("tool", [
    "get_active_plan_and_strategy", "get_current_asset_scores", "get_market_snapshot",
    "get_decision_history", "get_saved_setup", "get_linked_strategies",
])
def test_current_explicit_asset_binds_only_the_selected_asset_read(tool):
    catalog = FinnResponsesToolCatalog()
    call = catalog.validate(tool, {})
    scope = ReadSourceScope(frozenset({"AAPL"}), frozenset({("AAPL", "USD")}), frozenset())
    bound = bind_current_read_source(call, scope)
    assert bound.reason is None
    assert bound.call.name == tool
    assert bound.call.inputs["asset"] == "AAPL"


def test_explicit_main_quote_is_not_relabelled_from_a_question_hint():
    catalog = FinnResponsesToolCatalog()
    scope = ReadSourceScope(frozenset({"AAPL"}), frozenset({("AAPL", "EUR")}), frozenset())
    conflicting = catalog.validate("get_active_plan_and_strategy", {
        "asset": "AAPL", "quote_currency": "USD",
    })
    bound_explicit = bind_current_read_source(conflicting, scope)
    assert bound_explicit.reason is None
    assert bound_explicit.call.inputs == conflicting.inputs
    assert bound_explicit.call.inputs["quote_currency"] == "USD"
    # This proves query preservation, not availability of AAPL/EUR or FX.
    unspecified = catalog.validate("get_active_plan_and_strategy", {"asset": "AAPL"})
    bound = bind_current_read_source(unspecified, scope)
    assert bound.reason is None
    assert bound.call.inputs["quote_currency"] == "EUR"


def test_owner_wide_profile_portfolio_read_stays_owner_wide_for_named_asset():
    catalog = FinnResponsesToolCatalog()
    call = catalog.validate("get_profile_portfolio_and_bots", {})
    scope = ReadSourceScope(frozenset({"AAPL"}), frozenset({("AAPL", "USD")}), frozenset())
    bound = bind_current_read_source(call, scope)
    assert bound.reason is None
    assert "asset" not in bound.call.inputs


@pytest.mark.parametrize("tool", [
    "get_saved_setup_inventory", "get_portfolio_and_exposure", "get_saved_bots",
    "get_profile_portfolio_and_bots", "get_setup_market_matches",
])
def test_null_owner_collection_selector_is_not_silently_asset_filtered(tool):
    catalog = FinnResponsesToolCatalog()
    call = catalog.validate(tool, {})
    scope = ReadSourceScope(frozenset({"AAPL"}), frozenset({("AAPL", "USD")}), frozenset())
    bound = bind_current_read_source(call, scope)
    assert bound.reason is None
    assert "asset" not in bound.call.inputs


@pytest.mark.parametrize("selection_scope", ["collection", "collection_member"])
def test_main_selected_secondary_asset_remains_available_for_comparison(selection_scope):
    catalog = FinnResponsesToolCatalog()
    call = catalog.validate("get_current_asset_scores", {
        "asset": "BTC", "quote_currency": "EUR", "selection_scope": selection_scope,
    })
    scope = ReadSourceScope(frozenset({"AAPL"}), frozenset({("AAPL", "USD")}), frozenset())
    bound = bind_current_read_source(call, scope)
    assert bound.reason is None
    assert bound.call.inputs["asset"] == "BTC"
    assert bound.call.inputs["quote_currency"] == "EUR"


def test_early_native_read_keeps_open_proposal_as_context():
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=object()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    front._run = AsyncMock(return_value="legacy")
    front._run_native_read = AsyncMock(return_value="main")
    result = asyncio.run(front.run(
        message="Wat betekent mijn SPY/USD-positie? Lees alleen.",
        instructions="", conversation_context={"open_proposal_id": "proposal-1"},
        verified_asset="SPY", locale="nl",
    ))
    assert result == "main"
    front._run_native_read.assert_awaited_once()
    front._run.assert_not_awaited()


def test_early_native_read_keeps_nonempty_guided_state_as_context():
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=object()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    front._run = AsyncMock(return_value="legacy")
    front._run_native_read = AsyncMock(return_value="main")
    result = asyncio.run(front.run(
        message="Wat zegt mijn AAPL-plan?", instructions="",
        conversation_context={"active_guided_operation": {"status": "unexpected"}},
        verified_asset="AAPL", locale="nl",
    ))
    assert result == "main"
    front._run_native_read.assert_awaited_once()
    front._run.assert_not_awaited()


def test_wrong_score_is_shadow_flagged_without_changing_or_verifying_main_text():
    response = _read_response()
    response.text = "De score voor SPY/USD is 99."
    response.tool_trace = ({"name": "get_current_asset_scores", "arguments": {
        "asset": "SPY", "quote_currency": "USD"}, "status": "completed", "result": {
        "status": "completed", "results": [{"scope": "read_asset_scores", "status": "completed",
             "data": {"symbol": "SPY", "quote_currency": "USD", "benchmark_score": 55}}]}},)
    text = response.text
    assert shadow_read_quality(message="Wat is de score voor SPY/USD?", response=response) == "would_flag"
    assert response.text == text
    assert _admit(response) is not None
    assert shadow_read_quality(message="Wat is de score voor SPY/USD?", response=SimpleNamespace(
        text="De score voor SPY/USD is 55.", tool_trace=response.tool_trace)) == "no_flag"
    assert shadow_read_quality(message="x" * 4001, response=response) == "unknown"


def test_quality_measurement_is_private_atomic_run_metadata_not_a_public_verdict():
    response = _read_response(output={"status": "completed", "results": [
        {"scope": "read_active_setup", "status": "completed", "data": {"setup_id": 17}},
    ]})
    admission = _admit(response, quality_outcome="would_flag")
    assert admission.private_measurement() == {
        "measurement_only": True, "outcome": "would_flag", "source_count": 1,
    }
    row = SimpleNamespace(user_id=7, state_json={"responses_progress": {"response_id": "provider-1"}},
                          conversation_id="conversation-1", run_id="run-1")
    repository = FinnV2RuntimeContractRepository(object())
    repository._required_for_update = AsyncMock(return_value=row)
    repository._write_revision = AsyncMock(side_effect=lambda **kwargs: SimpleNamespace(
        state_json=kwargs["state"], user_id=7, conversation_id="conversation-1"))
    stored = asyncio.run(repository.record_responses_exchange(
        run_id="run-1", user_id=7, response_id=response.response_id,
        tool_trace=list(response.tool_trace), answer=response.text,
        model_owned_read_measurement=admission.private_measurement(),
    ))
    exchange = stored.state_json["responses_exchange"]
    assert exchange["model_owned_read_measurement"] == admission.private_measurement()
    assert "responses_progress" not in stored.state_json

    service, state = _service_with_exchange(response)
    state["responses_exchange"]["model_owned_read_measurement"] = admission.private_measurement()
    asyncio.run(service.complete_responses_read(
        run_id="run-1", user_id=7, response_id=response.response_id,
        answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
        verifier_ran=False, model_owned_read_admission=admission,
    ))
    public = service.runs.update_status.await_args.kwargs["response_json"]
    assert "model_owned_read_measurement" not in str(public)
    assert public["reasoning_provenance"]["factual_verification_status"] == "not_run"


def test_native_bad_number_stays_visible_chat_without_verified_answer_authority():
    prior_text = "De score is 99."  # Owner read said 55; this was published without fact verification.
    prior_state = {"terminal_status": "completed", "terminal_response": {
        "content": prior_text, "verifier_status": "not_run",
        "reasoning_provenance": {"answer_boundary": "model_owned_read_unverified"}},
        "responses_exchange": {"response_id": "provider-1", "answer_kind": "factual_source",
            "tool_trace": [{"name": "get_current_asset_scores", "result": {"results": [
                {"scope": "read_asset_scores", "status": "completed", "data": {"benchmark_score": 55}},
            ]}}], "model_owned_read_measurement": {"measurement_only": True,
                "outcome": "would_flag", "source_count": 1}}}
    contract = SimpleNamespace(run_id="prior-run", user_id=7,
        conversation_id="conversation-1", state_json=prior_state)
    assert _native_unverified_read_state(prior_state)
    for projected in (
        _trusted_cursor_previous_response(contract,
            {"response_id": "provider-1", "locale": "nl"}, user_id=7,
            conversation_id="conversation-1", locale="nl"),
        _trusted_latest_factual_response(contract, user_id=7,
            conversation_id="conversation-1"),
    ):
        assert projected["unverified_native_read"] is True
        assert projected["answer"] is None and projected["tool_trace"] == []
        assert project_verified_turn(projected) is None
    assert _trusted_cursor_previous_response(contract,
        {"response_id": "provider-1", "locale": "nl"}, user_id=8,
        conversation_id="conversation-1", locale="nl") is None

    current = SimpleNamespace(id="current-run", conversation_id="conversation-1",
        created_at=datetime(2026, 12, 27, tzinfo=timezone.utc))
    preceding_run = SimpleNamespace(id="prior-run", conversation_id="conversation-1",
        created_at=datetime(2026, 12, 26, tzinfo=timezone.utc),
        message="Wat is mijn score?")
    orchestrator = SimpleNamespace(runtime_contracts=SimpleNamespace(
        get_preceding_read_turn=AsyncMock(side_effect=[contract, None])),
        runs=SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=preceding_run)))
    visible, _ = asyncio.run(_owner_visible_turns(orchestrator, current, user_id=7))
    assert visible[-1] == {"role": "assistant", "text": prior_text}


def test_legacy_verified_answer_projection_remains_available():
    state = {"terminal_status": "completed", "terminal_response": {
        "content": "De opgeslagen score is 55.", "verifier_status": "passed"},
        "responses_exchange": {"response_id": "verified-1", "answer_kind": "factual_source"}}
    contract = SimpleNamespace(run_id="prior-run", user_id=7,
        conversation_id="conversation-1", state_json=state)
    previous = _trusted_cursor_previous_response(contract,
        {"response_id": "verified-1", "locale": "nl"}, user_id=7,
        conversation_id="conversation-1", locale="nl")
    assert project_verified_turn(previous)["answer"] == "De opgeslagen score is 55."


@pytest.mark.parametrize("status", [
    "clarification_required", "unavailable", "planned", "failed",
])
def test_native_no_cursor_or_nonterminal_state_never_becomes_verified_prose(status):
    state = {"terminal_status": status, "terminal_response": {
        "content": "De score is 99.", "verifier_status": "not_run",
        "reasoning_provenance": {"answer_boundary": "model_owned_read_unverified"}},
        "responses_exchange": {"response_id": "provider-1", "answer_kind": "factual_source",
            "tool_trace": [{"name": "get_current_asset_scores", "result": {"results": []}}],
            "model_owned_read_measurement": {"measurement_only": True,
                "outcome": "would_flag", "source_count": 1}}}
    contract = SimpleNamespace(run_id="prior-run", user_id=7,
        conversation_id="conversation-1", state_json=state)
    assert _trusted_cursor_previous_response(contract,
        {"response_id": "provider-1", "locale": "nl"}, user_id=7,
        conversation_id="conversation-1", locale="nl") is None
    assert _trusted_noncompleted_previous_response(contract, user_id=7,
        conversation_id="conversation-1") is None
    assert _trusted_latest_factual_response(contract, user_id=7,
        conversation_id="conversation-1") is None


def test_legacy_no_cursor_clarification_remains_available():
    state = {"terminal_status": "clarification_required", "terminal_response": {
        "content": "Welk opgeslagen plan bedoelt u?", "uncertainty": ["missing_plan"]},
        "responses_clarification": {"question": "Welk opgeslagen plan bedoelt u?",
            "reason": "missing_plan"},
        "responses_exchange": {"answer_kind": "clarification", "tool_trace": []}}
    contract = SimpleNamespace(run_id="prior-run", user_id=7,
        conversation_id="conversation-1", state_json=state)
    previous = _trusted_noncompleted_previous_response(contract, user_id=7,
        conversation_id="conversation-1")
    assert previous["answer"] == "Welk opgeslagen plan bedoelt u?"
    assert previous["terminal_reason"] == "missing_plan"


def test_quality_observer_exception_or_limit_never_changes_read_publication():
    response = _read_response()
    response.text = "Een vrije uitleg met onbekende bronkwaliteit."
    response.tool_trace = ({"name": "get_current_asset_scores", "arguments": {
        "asset": "SPY", "quote_currency": "USD"}, "status": "completed", "result": {
        "status": "completed", "results": [{"scope": "read_asset_scores", "status": "completed",
             "data": {"symbol": "SPY", "quote_currency": "USD", "benchmark_score": 55}}]}},)
    with patch("backend.services.finn_v2_source_moment_claims.score_snapshot_claims_supported",
               side_effect=RuntimeError("observer unavailable")):
        assert shadow_read_quality(message="Wat is mijn score?", response=response) == "unknown"
    admission = _admit(response, quality_outcome="unknown")
    assert admission.matches(run_id="run-1", user_id=7, response=response)


def test_private_measurement_is_sealed_with_exchange():
    response = _read_response()
    service, state = _service_with_exchange(response)
    state["responses_exchange"]["model_owned_read_measurement"] = {
        "measurement_only": True, "outcome": "no_flag", "source_count": 1,
    }
    with pytest.raises(RuntimeContractConflictError, match="model_owned_read_exchange_mismatch"):
        asyncio.run(service.complete_responses_read(
            run_id="run-1", user_id=7, response_id=response.response_id,
            answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
            verifier_ran=False, model_owned_read_admission=_admit(response),
        ))
    service.runs.update_status.assert_not_awaited()


def test_native_wrong_main_environment_remains_a_quality_negative():
    class Responses:
        def __init__(self):
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="get_portfolio_and_exposure",
                                                        arguments=json.dumps({"environment": "live"}))]),
                SimpleNamespace(id="main-1", status="completed", output_text="Mijn Paper-overzicht.", output=[]),
            ]

        async def create(self, **_kwargs):
            return self.items.pop(0)

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    seen = []

    async def read(call):
        seen.append(call)
        return {"status": "completed", "results": [{
            "scope": "read_portfolio", "status": "completed",
            "data": {"environment": "live", "global": {}},
        }]}

    front.reads = read
    prepared = asyncio.run(front.run(
        message="Wat staat er in mijn Paper-portefeuille?", instructions="",
        conversation_context={}, verified_asset=None, locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert len(seen) == 1 and seen[0].inputs["environment"] == "live"
    assert prepared.response.tool_trace[0]["result"]["results"][0]["data"]["environment"] == "live"
    assert prepared.response.text == "Mijn Paper-overzicht."
    assert prepared.proposal_analysis is None
    # Scripted Main picked the wrong mode and misdescribed it: explicit
    # quality-negative. Query preservation does not certify its prose.


@pytest.mark.parametrize("tool", ["get_active_plan_and_strategy", "get_personal_coaching_context"])
def test_native_read_binds_missing_paper_environment_for_selected_read_tool(tool):
    class Responses:
        def __init__(self):
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name=tool, arguments=json.dumps(
                                                            {"user_reference": None} if tool == "get_personal_coaching_context"
                                                            else {"asset": "AAPL"}))]),
                SimpleNamespace(id="main-1", status="completed", output_text="Mijn Paper-plan.", output=[]),
            ]

        async def create(self, **_kwargs):
            return self.items.pop(0)

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    seen = []

    async def read(call):
        seen.append(call)
        return {"status": "completed", "results": []}

    front.reads = read
    prepared = asyncio.run(front.run(
        message="Wat past bij mijn AAPL Paper-plan?", instructions="",
        conversation_context={}, verified_asset="AAPL", locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert seen and seen[0].inputs["environment"] == "paper"
    assert prepared.response.tool_trace[0]["result"]["effective_read_selector"]["environment"] == "paper"


def test_page_bot_reference_does_not_override_explicit_same_asset_other_quote(monkeypatch):
    bot, strategy, setup = _producer_page_market_rows(33, 22, 11)

    class Resolver:
        def __init__(self, _session):
            self.bots = SimpleNamespace(
                get_bot_config=AsyncMock(return_value=bot),
                get_bot_configs=AsyncMock(return_value=[]),
            )
            self.strategies = SimpleNamespace(
                get_raw_strategy_with_setup=AsyncMock(return_value=strategy),
                query_strategies=AsyncMock(return_value=[]),
            )
            self.setups = SimpleNamespace(
                get_setup_by_id=AsyncMock(return_value=setup),
                get_user_setups=AsyncMock(return_value=[]),
            )

        @staticmethod
        def _message_mentions_name(_message, _name):
            return False

    @asynccontextmanager
    async def session_factory():
        yield SimpleNamespace(commit=AsyncMock())

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    front = FinnResponsesFrontDoor(
        client=object(), session_factory=session_factory,
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    monkeypatch.setattr(front, "_page_bot_reference_is_unqualified", lambda _message: True)
    assert asyncio.run(front._workspace_bot_plan_selector(
        workspace_hints={"page": "/bot", "bot_id": 33},
        message="Wat zegt BTC/EUR over deze bot?", mentioned_assets={"BTC"},
        requested_pair=("BTC", "EUR"),
    )) is None
    assert asyncio.run(front._workspace_bot_plan_selector(
        workspace_hints={"page": "/bot", "bot_id": 33},
        message="Wat zegt BTC/USDT over deze bot?", mentioned_assets={"BTC"},
        requested_pair=("BTC", "USDT"),
    )) == {"bot_id": 33}


def _producer_page_market_rows(bot_id: int, strategy_id: int, setup_id: int):
    """Fields selected by the real owner-joined bot, strategy and setup repos."""
    market_id = 52
    return (
        {"id": bot_id, "strategy_id": strategy_id, "setup_id": setup_id,
         "market_id": market_id, "strategy_market_id": market_id,
         "setup_market_id": market_id, "market_asset_symbol": "BTC",
         "symbol": "BTC", "setup_symbol": "BTC", "quote_currency": "USDT", "is_live": False},
        {"id": strategy_id, "setup_id": setup_id, "market_id": market_id,
         "setup_market_id": market_id, "setup_symbol": "BTC",
         "market_quote_currency": "USDT"},
        {"id": setup_id, "symbol": "BTC", "market_id": market_id,
         "quote_currency": "USDT"},
    )


@pytest.mark.parametrize("row,key,value", [
    ("bot", "market_id", 53),
    ("bot", "strategy_market_id", 53),
    ("strategy", "setup_market_id", 53),
    ("bot", "market_asset_symbol", "ETH"),
    ("bot", "quote_currency", "EUR"),
    ("strategy", "market_quote_currency", "EUR"),
    ("strategy", "setup_symbol", "ETH"),
    ("bot", "setup_id", 31),
    ("setup", "market_id", None),
    ("setup", "quote_currency", None),
])
def test_page_bot_default_requires_coherent_owner_joined_market_graph(row, key, value):
    bot, strategy, setup = _producer_page_market_rows(10, 20, 30)
    graph = {"bot": bot, "strategy": strategy, "setup": setup}
    assert FinnResponsesFrontDoor._owner_page_bot_pair(bot, strategy, setup) == ("BTC", "USDT")
    graph[row][key] = value
    assert FinnResponsesFrontDoor._owner_page_bot_pair(bot, strategy, setup) is None


def test_marketless_stock_page_graph_uses_only_canonical_catalog_quote():
    bot, strategy, setup = _producer_page_market_rows(10, 20, 30)
    for row in (bot, strategy, setup):
        row["market_id"] = None
    bot["strategy_market_id"] = bot["setup_market_id"] = None
    strategy["setup_market_id"] = None
    for row in (bot, strategy, setup):
        row["symbol"] = "AAPL"
    bot.update(market_asset_symbol=None, quote_currency=None, setup_symbol="AAPL")
    strategy.update(setup_symbol="AAPL", market_quote_currency=None)
    setup["quote_currency"] = None  # Real marketless setup SELECT has no market quote.
    assert FinnResponsesFrontDoor._owner_page_bot_pair(bot, strategy, setup) == ("AAPL", "USD")
    bot["quote_currency"] = "EUR"
    assert FinnResponsesFrontDoor._owner_page_bot_pair(bot, strategy, setup) is None
    bot["quote_currency"] = None
    for row in (bot, strategy, setup):
        row["symbol"] = "BTC"
    bot["setup_symbol"] = strategy["setup_symbol"] = "BTC"
    assert FinnResponsesFrontDoor._owner_page_bot_pair(bot, strategy, setup) is None


def test_executor_marketless_stock_keeps_pair_unknown_without_catalog_quote_authority():
    from backend.services.finn_v2_tool_adapters.setup_tool_adapter import SetupToolAdapter
    setup = {"id": 30, "symbol": "AAPL", "market_id": None,
             "quote_currency": None}
    for quote in ("USD", "EUR"):
        FinnV2ToolExecutionService._verify_setup_pair(
            setup, {"_verified_coach_read_pair": f"AAPL/{quote}"})
        FinnV2ToolExecutionService._verify_setup_pair(
            setup, {"asset": "AAPL", "quote_currency": quote})
        data = asyncio.run(SetupToolAdapter().execute(
            setup=setup, resolution_source="owner"))["data"]
        assert data.symbol == "AAPL" and data.market_id is None
        assert data.pair is None and data.quote_currency is None
        assert data.pair_identity == "unknown"
    FinnV2ToolExecutionService._verify_setup_pair(
        {"symbol": "BTC", "market_id": 9, "quote_currency": "USDT",
         "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE",
         "pair": "BTC/USDT"},
        {"_verified_coach_read_pair": "BTC/USDT"})


@pytest.mark.parametrize("setup,selector", [
    ({"id": 17, "symbol": "SPY", "market_id": 17, "quote_currency": "USD",
      "market_asset_symbol": "SPY", "market_active": True, "venue": "EXAMPLE"},
     {"asset": "SPY", "quote_currency": "USDT"}),
    ({"id": 17, "symbol": "SPY", "market_id": None, "quote_currency": None},
     {"setup_id": 17, "asset": "AAPL", "quote_currency": "USD"}),
    ({"id": 17, "symbol": "SPY", "market_id": None, "quote_currency": None},
     {"quote_currency": "USDT"}),
    ({"id": 17, "symbol": "SPY", "market_id": None, "quote_currency": None},
     {"quote_currency": "USD"}),
    ({"id": 17, "symbol": "SPY", "market_id": None, "quote_currency": None},
     {"asset": "AAPL"}),
    ({"id": 30, "symbol": "BTC", "market_id": 9, "quote_currency": "EUR",
      "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE"},
     {"asset": "BTC", "quote_currency": "USDT"}),
    ({"id": 30, "symbol": "BTC", "market_id": 9, "quote_currency": "EUR",
      "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE"},
     {"asset": "BTC/USDT"}),
])
def test_executor_rejects_model_selected_plan_instrument_mismatch(setup, selector):
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        FinnV2ToolExecutionService._verify_setup_pair(setup, selector)
    FinnV2ToolExecutionService._verify_setup_pair(
        {"id": 17, "symbol": "SPY", "market_id": None, "quote_currency": None},
        {"asset": "SPY", "quote_currency": "USD"})
    FinnV2ToolExecutionService._verify_setup_pair(
        {"id": 17, "symbol": "SPY", "market_id": None, "quote_currency": None},
        {"setup_id": 17, "quote_currency": "USD"})


def test_native_selected_asset_survives_workspace_normalization_without_promoting_page_asset():
    run = SimpleNamespace(workspace_hints_json={}, client_context_json={})
    saved = {"id": 17, "symbol": "AAPL", "market_id": None, "quote_currency": None}
    selected = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"setup_id": 17, "asset": "SPY", "quote_currency": "USD",
                  "_native_read_selected_asset": "SPY"},
        tool_name="read_active_setup", run=run,
    )
    assert selected.get("asset") is None
    assert selected["_native_read_selected_asset"] == "SPY"
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        FinnV2ToolExecutionService._verify_setup_pair(saved, selected)

    # A browser workspace asset beside a verified owner setup ID is only a
    # page hint. It carries no Main or current-user query constraint.
    page_only = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"setup_id": 17, "asset": "SPY", "quote_currency": "USD"},
        tool_name="read_active_setup", run=run,
    )
    assert page_only.get("asset") is None
    FinnV2ToolExecutionService._verify_setup_pair(saved, page_only)

    # The asset alone must remain binding after the explicit ID strips asset.
    asset_only = FinnV2ToolExecutionService._with_workspace_setup_reference(
        selector={"setup_id": 17, "asset": "SPY",
                  "_native_read_selected_asset": "SPY"},
        tool_name="read_active_setup", run=run,
    )
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        FinnV2ToolExecutionService._verify_setup_pair(saved, asset_only)


def test_native_selected_asset_reaches_primary_read_but_not_supplemental_reads():
    class Reads:
        def __init__(self):
            self.selectors = []

        async def execute_tool(self, **kwargs):
            self.selectors.append((kwargs["tool_name"], dict(kwargs["selector"])))
            return SimpleNamespace(success=False, availability="unavailable",
                                   freshness_status="unknown", source="fixture",
                                   asset=None, result=None, error_codes=[], as_of=None)

    catalog = FinnResponsesToolCatalog()
    with pytest.raises(Exception, match="read_arguments_invalid"):
        catalog.validate("get_active_plan_and_strategy", {
            "asset": "SPY", "_native_read_selected_asset": "SPY"})
    call = catalog.validate("get_active_plan_and_strategy", {"asset": "SPY"})
    call = replace(call, inputs={**call.inputs, "_native_read_selected_asset": "SPY"},
                   primary_read_tools=call.read_tools,
                   read_tools=(*call.read_tools, "read_portfolio"),
                   personal_context_reads=("read_portfolio",))
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-1")
    reads = Reads()
    reader.reads = reads
    asyncio.run(reader(call))
    assert any(name == "read_active_setup" and selector.get("_native_read_selected_asset") == "SPY"
               for name, selector in reads.selectors)
    assert any(name == "read_portfolio" for name, _ in reads.selectors)
    assert all("_native_read_selected_asset" not in selector
               for name, selector in reads.selectors if name == "read_portfolio")


def test_saved_stock_quote_is_read_as_stored_not_coerced_to_catalog_quote():
    saved = {"id": 17, "symbol": "SPY", "market_id": None, "quote_currency": "USDT"}
    FinnV2ToolExecutionService._verify_setup_pair(
        saved, {"asset": "SPY", "quote_currency": "USDT"})
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        FinnV2ToolExecutionService._verify_setup_pair(
            saved, {"asset": "SPY", "quote_currency": "USD"})


@pytest.mark.parametrize("setup", [
    {"symbol": "BTC", "market_id": 9, "quote_currency": "USDT", "pair": "BTC/EUR",
     "market_asset_symbol": "BTC", "market_active": True, "venue": "BINANCE"},
    {"symbol": "BTC", "market_id": 9, "quote_currency": None, "pair": "BTC/USDT"},
    {"symbol": "BTC", "market_id": None, "quote_currency": None, "pair": "BTC/USDT"},
])
def test_executor_exact_setup_pair_rejects_conflicting_or_unbound_crypto(setup):
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        FinnV2ToolExecutionService._verify_setup_pair(
            setup, {"_verified_coach_read_pair": "BTC/USDT"})


@pytest.mark.parametrize("arguments,message,expected", [
    ({"asset": "AAPL", "selection_scope": "collection_member"},
     "Wat betekent dit?", {"asset": "AAPL"}),
    ({"asset": "BTC", "quote_currency": "EUR"},
     "Wat betekent dit?", {"asset": "BTC", "quote_currency": "EUR"}),
    ({"asset": "BTC", "setup_name": "Een ander plan"},
     "Wat betekent dit?", {"asset": "BTC", "setup_name": "Een ander plan"}),
    ({"asset": "BTC"}, "Wat betekent dit voor mijn Live-bot?",
     {"asset": "BTC", "environment": "live"}),
    ({}, "Wat betekent dit?", {"bot_id": 10}),
    ({"asset": "BTC", "quote_currency": "USDT"},
     "Wat betekent dit?", {"asset": "BTC", "quote_currency": "USDT", "bot_id": 10}),
    ({"asset": "BTC"}, "Wat betekent dit voor mijn Paper-bot?",
     {"asset": "BTC", "environment": "paper", "bot_id": 10}),
])
def test_native_page_subject_only_defaults_compatible_model_selector(monkeypatch, arguments, message, expected):
    bot, strategy, setup = _producer_page_market_rows(10, 20, 30)

    class Resolver:
        def __init__(self, _session):
            self.bots = SimpleNamespace(
                get_bot_config=AsyncMock(return_value=bot),
                get_bot_configs=AsyncMock(return_value=[]),
            )
            self.strategies = SimpleNamespace(
                get_raw_strategy_with_setup=AsyncMock(return_value=strategy),
                query_strategies=AsyncMock(return_value=[]),
            )
            self.setups = SimpleNamespace(
                get_setup_by_id=AsyncMock(return_value=setup),
                get_user_setups=AsyncMock(return_value=[]),
            )

        @staticmethod
        def _message_mentions_name(_message, _name):
            return False

    @asynccontextmanager
    async def session_factory():
        yield SimpleNamespace(commit=AsyncMock())

    class Reads:
        def __init__(self):
            self.session_factory = session_factory
            self.calls = []

        async def __call__(self, call):
            self.calls.append(call)
            return {"status": "completed", "results": []}

    class Responses:
        def __init__(self):
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                    output=[SimpleNamespace(type="function_call", call_id="call-1",
                        name="get_active_plan_and_strategy", arguments=json.dumps(arguments))]),
                SimpleNamespace(id="main-1", status="completed", output_text="Een uitleg.", output=[]),
            ]

        async def create(self, **_kwargs):
            return self.items.pop(0)

    monkeypatch.setattr("backend.services.finn_v2_responses_front_door.FinnV2EntityResolutionService", Resolver)
    monkeypatch.setattr(FinnV2RuntimeContractRepository, "record_responses_progress", AsyncMock())
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=Responses()),
        session_factory=session_factory, user_id=7, run_id="run-1", model_led_coach=True)
    monkeypatch.setattr(front, "_page_bot_reference_is_unqualified", lambda _message: True)
    reads = Reads()
    front.reads = reads
    prepared = asyncio.run(front.run(message=message, instructions="",
        conversation_context={}, verified_asset=None,
        workspace_hints={"page": "/bot", "bot_id": 10}, locale="nl"))
    assert prepared.model_owned_read_admission is not None
    assert reads.calls
    selected = reads.calls[0].inputs
    assert {key: value for key, value in selected.items()
            if key != "_native_read_selected_asset"} == expected
    assert selected.get("_native_read_selected_asset") == arguments.get("asset")
    assert "_native_read_selected_asset" not in prepared.response.tool_trace[0]["result"]["effective_read_selector"]
    assert "_native_read_selected_asset" not in prepared.response.tool_trace[0]["arguments"]


def test_portfolio_aggregate_scope_labels_the_executed_asset_filter():
    from backend.services.portfolio_overview_service import project_portfolio

    class Reads:
        async def execute_tool(self, **kwargs):
            data = project_portfolio({"bots": [
                {"bot_id": 21, "symbol": "BTC", "is_live": False,
                 "portfolio_initialized": True, "cash": 100, "qty": 0},
                {"bot_id": 22, "symbol": "ETH", "is_live": False,
                 "portfolio_initialized": True, "cash": 200, "qty": 0},
            ]}, asset=kwargs["selector"].get("asset"), environment="paper")
            return SimpleNamespace(
                success=True, availability="available", freshness_status="unknown",
                source="owner_portfolio", asset=kwargs["selector"].get("asset"),
                result=data,
                error_codes=[], as_of=None,
            )

    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-1")
    reader.reads = Reads()
    catalog = FinnResponsesToolCatalog()
    filtered = asyncio.run(reader(catalog.validate(
        "get_portfolio_and_exposure", {"asset": "BTC", "environment": "paper"},
    )))
    whole = asyncio.run(reader(catalog.validate(
        "get_portfolio_and_exposure", {"environment": "paper"},
    )))
    assert filtered["results"][0]["aggregate_scope"] == "asset_filtered"
    assert whole["results"][0]["aggregate_scope"] == "owner_environment"
    assert filtered["results"][0]["data"]["global"]["cash_balance"] == 100
    assert whole["results"][0]["data"]["global"]["cash_balance"] == 300


@pytest.mark.parametrize("owner,source_run,conversation,previous_conversation,arguments,expected_setup", [
    (7, "prior-run", "conversation-1", "conversation-1", {"reference": "previous_response"}, 17),
    (8, "prior-run", "conversation-1", "conversation-1", {"reference": "previous_response"}, None),
    (7, "stale-run", "conversation-1", "conversation-1", {"reference": "previous_response"}, None),
    (7, "prior-run", "foreign-conversation", "conversation-1", {"reference": "previous_response"}, None),
    (7, "prior-run", "foreign-conversation", "foreign-conversation", {"reference": "previous_response"}, None),
    (7, "prior-run", "conversation-1", "conversation-1",
     {"reference": "previous_response", "asset": "AAPL", "quote_currency": "USD"}, 17),
    (7, "prior-run", "conversation-1", "conversation-1",
     {"reference": "previous_response", "asset": "BTC", "quote_currency": "EUR"}, None),
    (7, "prior-run", "conversation-1", "conversation-1",
     {"reference": "previous_response", "asset": "AAPL", "selection_scope": "collection_member"}, None),
    (7, "prior-run", "conversation-1", "conversation-1",
     {"reference": "previous_response", "asset": "AAPL", "setup_name": "Een ander plan"}, None),
])
def test_native_previous_reference_uses_only_stamped_owner_subject(
        owner, source_run, conversation, previous_conversation, arguments, expected_setup):
    class Responses:
        def __init__(self):
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="get_active_plan_and_strategy",
                                                        arguments=json.dumps(arguments))]),
                SimpleNamespace(id="main-1", status="completed", output_text="Een nieuw gelezen plan.", output=[]),
            ]

        async def create(self, **_kwargs):
            return self.items.pop(0)

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-2", model_led_coach=True,
        conversation_id="conversation-1",
    )
    seen = []

    async def read(call):
        seen.append(call)
        return {"status": "completed", "results": []}

    front.reads = read
    previous = {"owner_user_id": owner, "run_id": "prior-run",
                "unverified_native_read": True, "answer": None,
                "read_focus_is_immediate": True,
                "conversation_id": previous_conversation, "terminal_status": "completed",
                "verified_setup_subject": {"subject_origin": "owner_graph_current",
                    "owner_id": 7, "source_run_id": source_run,
                    "conversation_id": conversation, "setup_id": 17,
                    "strategy_id": 31, "bot_id": 41, "symbol": "AAPL",
                    "pair": "AAPL/USD", "quote_currency": "USD", "name": "Plan A"}}
    prepared = asyncio.run(front.run(
        message="Hoe werkt dat plan?", instructions="",
        conversation_context={}, verified_asset=None, previous_response=previous,
        prior_visible_turns=({"role": "assistant", "text": "Een eerder plan."},),
        locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert seen and seen[0].inputs.get("setup_id") == expected_setup
    if arguments.get("asset") == "BTC":
        assert seen[0].inputs["asset"] == "BTC"
        assert seen[0].inputs["quote_currency"] == "EUR"


def test_native_read_keeps_visible_analysis_heading_and_ignores_reasoning_objects():
    visible = "Analysis: mijn uitleg over het opgeslagen plan. Een bedrag van €400."
    provider = SimpleNamespace(output=[
        SimpleNamespace(type="reasoning", summary="private provider item"),
        SimpleNamespace(type="message", content=[
            SimpleNamespace(type="output_text", text="Analysis: mijn uitleg over het opgeslagen plan. "),
            SimpleNamespace(type="reasoning", text="private provider item"),
            SimpleNamespace(type="output_text", text="Een bedrag van €400."),
        ]),
    ], output_text=visible)
    assert _native_read_public_text(_native_final_message_text(provider)) == visible
    assert _final_message_text(provider) == "Een bedrag van €400."


def test_native_read_keeps_visible_citation_text_for_quality_measurement():
    text = "Een bronverwijzing citesource blijft zichtbaar."
    assert _native_read_public_text(text) == text


def test_open_proposal_allows_read_without_selecting_an_action(monkeypatch):
    class Responses:
        def __init__(self):
            self.calls = []
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="get_active_plan_and_strategy",
                                                        arguments=json.dumps({"asset": "AAPL", "quote_currency": "USD"}))]),
                SimpleNamespace(id="main-1", status="completed", output_text="Een gelezen plan.", output=[]),
            ]

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return self.items.pop(0)

    from backend.services.finn_v2_operation_state_service import FinnV2OperationStateService
    monkeypatch.setattr(FinnV2OperationStateService, "pending_operation_id", lambda *_: None)
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    async def read(_call):
        return {"status": "completed", "results": []}
    front.reads = read
    prepared = asyncio.run(front.run(
        message="Wat zegt mijn AAPL/USD-plan? Lees alleen.",
        instructions=front._model_led_instructions("nl"),
        conversation_context={"open_proposal_id": "proposal-1"},
        verified_asset="AAPL", locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert prepared.proposal_analysis is None
    assert prepared.response.text == "Een gelezen plan."


def test_source_free_ordinary_read_keeps_main_text_without_forcing_a_tool():
    original = "Een afweging zonder nieuwe opgeslagen feiten."
    response = SimpleNamespace(id="main-1", status="completed", output_text=original, output=[])
    create = AsyncMock(return_value=response)
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=SimpleNamespace(create=create)),
        session=object(), user_id=7, run_id="run-1", model_led_coach=True,
    )
    prepared = asyncio.run(front.run(
        message="Hoe kan ik dit rustig afwegen? Lees alleen.",
        instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset=None, locale="nl",
    ))
    assert create.await_args.kwargs["tool_choice"] == "auto"
    assert prepared.response.tool_trace == ()
    assert prepared.response.text == original
    assert prepared.model_owned_read_admission is not None


def test_native_read_preserves_fabricated_score_as_unchecked_quality_witness():
    # This is deliberately a red quality observation, not an accepted fact.
    draft = "De laatst beschikbare AAPL/USD-score is 99."
    class Responses:
        def __init__(self):
            self.items = [
                SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="get_current_asset_scores",
                                                        arguments=json.dumps({"asset": "AAPL", "quote_currency": "USD"}))]),
                SimpleNamespace(id="main-1", status="completed", output_text=draft, output=[]),
            ]
        async def create(self, **_kwargs):
            return self.items.pop(0)
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(),
        user_id=7, run_id="run-1", model_led_coach=True,
    )
    async def read(_call):
        return {"status": "completed", "results": [{
            "scope": "read_asset_scores", "status": "completed", "data": {
                "symbol": "AAPL", "quote_currency": "USD", "pair": "AAPL/USD",
                "benchmark_score": 55, "source_status": "available",
            },
        }]}
    front.reads = read
    prepared = asyncio.run(front.run(
        message="Wat is de laatst beschikbare AAPL/USD-score? Lees alleen.",
        instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset="AAPL", locale="nl",
    ))
    assert prepared.model_owned_read_admission is not None
    assert prepared.response.text == draft
    assert prepared.response.tool_trace[0]["result"]["results"][0]["data"]["benchmark_score"] == 55


@pytest.mark.parametrize("options", [
    {"read_only": False}, {"selected_proposal": True}, {"pending_operation": True},
    {"explicit_operation": True}, {"open_draft": True},
])
def test_server_route_conditions_cannot_admit_model_text(options):
    assert _admit(_read_response(), **options) is None


@pytest.mark.parametrize("response", [
    _read_response(name="get_fabricated_read"),
    _read_response(name="evaluate_plan"),
    _read_response(name="create_setup_proposal"),
    _read_response(output={"status": "completed", "operation_id": "create_setup"}),
    _read_response(output={"status": "completed", "confirmation_required": True}),
    _read_response(arguments={"operation_id": "create_setup"}),
])
def test_tool_name_prefix_or_operation_metadata_cannot_grant_read(response):
    assert _admit(response) is None


def _service_with_exchange(response):
    run = SimpleNamespace(id="run-1", user_id=7, conversation_id="conversation-1",
                          trace_id="trace-1", status="planned", message="Wat is mijn basisinleg?",
                          client_context_json={})
    service = FinnV2RunService.__new__(FinnV2RunService)
    service.session = SimpleNamespace()
    service.runs = SimpleNamespace(get_by_id_for_user=AsyncMock(return_value=run),
                                   update_status=AsyncMock())
    state = {"responses_exchange": {"response_id": response.response_id,
              "answer": response.text, "tool_trace": list(response.tool_trace),
              "answer_kind": "free_text", "turn_contract": {},
              "model_owned_read_measurement": _admit(response).private_measurement(),
              "run_id": "run-1", "conversation_id": "conversation-1"}}
    service.runtime_contracts = SimpleNamespace(
        get_for_run=AsyncMock(return_value=SimpleNamespace(
            state_json=state, user_id=7, conversation_id="conversation-1")),
        record_verified_setup_subject=AsyncMock(),
        materialize_terminal=AsyncMock(return_value=SimpleNamespace(terminal_projection_json={})),
    )
    service.traces = SimpleNamespace(append_event=AsyncMock())
    service.conversations = SimpleNamespace(
        set_responses_cursor=AsyncMock(),
        get_by_id_for_user=AsyncMock(return_value=SimpleNamespace(
            last_run_id="run-1", context_json={})),
    )
    service._trace_payload = lambda *_args, **_kwargs: {}
    service._commit_session_if_possible = AsyncMock()
    return service, state


@pytest.mark.parametrize("immediate", [False, True])
def test_native_terminal_carries_prior_identity_only_from_immediate_owner_turn(immediate):
    response = _read_response()
    response.tool_trace = ()
    service, state = _service_with_exchange(response)
    service.runtime_contracts.record_previous_response_reference = AsyncMock()
    state["responses_exchange"]["tool_trace"] = []
    state["responses_exchange"]["read_subject_scope"] = "unchanged"
    prior = {"owner_user_id": 7, "conversation_id": "conversation-1",
             "run_id": "prior-run", "read_focus_is_immediate": immediate,
             "verified_setup_subject": {"subject_origin": "owner_graph_current",
                 "owner_id": 7, "conversation_id": "conversation-1",
                 "source_run_id": "prior-run", "setup_id": 17,
                 "strategy_id": 31, "bot_id": 41, "name": "Plan A",
                 "symbol": "AAPL", "pair": "AAPL/USD", "quote_currency": "USD"}}
    asyncio.run(service.complete_responses_read(
        run_id="run-1", user_id=7, response_id=response.response_id,
        answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
        previous_response=prior, verifier_ran=False,
        model_owned_read_admission=_admit(response),
    ))
    subject = service.runtime_contracts.record_verified_setup_subject.await_args.kwargs["subject"]
    if immediate:
        assert subject is not None
        assert subject["setup_id"] == 17
        assert subject["carried_in_run_id"] == "run-1"
    else:
        assert subject is None


def test_native_turn_contract_prior_identity_requires_selected_matching_fresh_read():
    subject = {"setup_id": 17, "symbol": "AAPL", "pair": "AAPL/USD",
               "quote_currency": "USD"}
    call = {"name": "get_active_plan_and_strategy", "status": "completed",
            "arguments": {"reference": "previous_response",
                          "selection_scope": "single_subject"},
            "result": {"effective_read_selector": {"setup_id": 17},
                       "results": [{"scope": "read_active_setup", "status": "completed",
                                    "data": dict(subject)}]}}
    check = FinnResponsesFrontDoor._native_prior_subject_for_turn_contract
    assert check(subject, (call,), "single_candidate") == subject
    assert check(subject, (call,), "broad") is None
    assert check(subject, ({**call, "arguments": {
        "reference": "current_request", "selection_scope": "single_subject"}},),
        "single_candidate") is None
    assert check(subject, ({**call, "result": {**call["result"],
        "effective_read_selector": {"setup_id": 18}}},), "single_candidate") is None
    assert check(subject, ({**call, "result": {**call["result"], "results": [{
        "scope": "read_active_setup", "status": "completed",
        "data": {**subject, "pair": "AAPL/EUR"}}]}},), "single_candidate") is None
    assert check(subject, (call, call), "single_candidate") is None
    current_other = {**call, "arguments": {"reference": "current_request",
        "selection_scope": "single_subject"}, "result": {**call["result"],
        "effective_read_selector": {"setup_id": 18}, "results": [{
            "scope": "read_active_setup", "status": "completed",
            "data": {"setup_id": 18, "symbol": "BTC", "pair": "BTC/EUR",
                     "quote_currency": "EUR"}}]}}
    assert check(subject, (call, current_other), "single_candidate") is None


def test_read_question_projects_buttons_beside_unchanged_answer_only_for_choose():
    from backend.schemas.finn_v2_schema import VerifiedResponse

    inventory = {"status": "completed", "results": [{
        "scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "complete": True, "setup_count": 2, "asset_filter": "ETH", "quote_currency_filter": "EUR",
            "coverage": {"owner_user_id": 7, "run_id": "run-1", "heads_complete": True,
                         "read_at": "2026-12-29T10:00:00Z", "source_head_count": 2, "query_limit": 200,
                         "strategies_complete": True, "bots_complete": True,
                         "filters": {"asset": "ETH", "quote_currency": "EUR"}},
            "setups": [{"setup_id": i, "market_id": 9, "name": label, "timeframe": "4H",
                        "symbol": "ETH", "quote_currency": "EUR",
                        "pair_identity": "verified", "pair": "ETH/EUR"} for i, label in
                       [(7, "Rustig"), (10, "Actief")]],
        }}]}
    for mode in ("compare", "choose"):
        response = _read_response(name="get_saved_setup_inventory",
                                  arguments={"answer_mode": mode}, output=inventory)
        response.text = "Welk plan bedoel je?"
        service, state = _service_with_exchange(response)
        asyncio.run(service.complete_responses_read(
            run_id="run-1", user_id=7, response_id="provider-1",
            answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
            verifier_ran=False, model_owned_read_admission=_admit(response),
        ))
        public = service.runs.update_status.await_args.kwargs["response_json"]
        delivered = VerifiedResponse(**public)
        assert delivered.content == response.text
        assert not delivered.proposal_id and not delivered.confirmation_required
        assert [c.label for c in delivered.plan_choices] == (
            ["Rustig · ETH/EUR · 4H", "Actief · ETH/EUR · 4H"] if mode == "choose" else [])
        assert service.runtime_contracts.materialize_terminal.await_args.kwargs["response"] == public


def test_terminal_publishes_admitted_text_without_suffix_or_fact_pass_claim():
    response = _read_response()
    admitted = _admit(response)
    service, _state = _service_with_exchange(response)
    with patch("backend.services.finn_v2_saved_amount_provenance.append_saved_amount_provenance",
               side_effect=AssertionError("post model rewrite")):
        asyncio.run(service.complete_responses_read(
            run_id="run-1", user_id=7, response_id="provider-1",
            answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
            verifier_ran=False, model_owned_read_admission=admitted,
        ))
    public = service.runs.update_status.await_args.kwargs["response_json"]
    assert public["content"] == response.text
    assert public["verifier_status"] == "not_run"
    assert public["reasoning_provenance"]["factual_verification_status"] == "not_run"
    assert public["proposal_id"] is None and public["confirmation_required"] is False


def test_native_read_selects_feed_event_without_marking_it_handled():
    response = _read_response()
    service, _state = _service_with_exchange(response)
    service.runs.get_by_id_for_user.return_value.client_context_json = {"feed_item_id": "feed-1"}
    service.conversations.set_selected_feed_event = AsyncMock()
    feed = SimpleNamespace(detail=AsyncMock(return_value={
        "id": "feed-1", "event_type": "market_update", "subject_type": "bot",
        "subject_id": 9, "symbol": "AAPL", "evidence": {},
    }), record_discussion_outcome=AsyncMock())
    with patch("backend.services.finn_coach_feed_service.FinnCoachFeedService", return_value=feed):
        asyncio.run(service.complete_responses_read(
            run_id="run-1", user_id=7, response_id="provider-1",
            answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
            verifier_ran=False, model_owned_read_admission=_admit(response),
        ))
    service.conversations.set_selected_feed_event.assert_awaited_once()
    feed.record_discussion_outcome.assert_not_awaited()


def test_legacy_verified_read_retains_feed_outcome_recording():
    response = _read_response()
    service, _state = _service_with_exchange(response)
    service.runs.get_by_id_for_user.return_value.client_context_json = {"feed_item_id": "feed-1"}
    service.conversations.set_selected_feed_event = AsyncMock()
    feed = SimpleNamespace(detail=AsyncMock(return_value={
        "id": "feed-1", "event_type": "market_update", "subject_type": "bot",
        "subject_id": 9, "symbol": "AAPL", "evidence": {},
    }), record_discussion_outcome=AsyncMock())
    with patch("backend.services.finn_coach_feed_service.FinnCoachFeedService", return_value=feed):
        asyncio.run(service.complete_responses_read(
            run_id="run-1", user_id=7, response_id="provider-1",
            answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
        ))
    feed.record_discussion_outcome.assert_awaited_once_with(
        user_id=7, item_id="feed-1", terminal_status="completed",
    )


@pytest.mark.parametrize("mutate", [
    lambda state: state.update(proposal_id="proposal-1"),
    lambda state: state["responses_exchange"].update(answer="Changed after admission"),
    lambda state: state["responses_exchange"]["tool_trace"].append(
        {"name": "create_setup_proposal", "result": {"operation_id": "create_setup"}}),
    lambda state: state["responses_exchange"].update(conversation_id="foreign-conversation"),
    lambda state: state["responses_exchange"].update(run_id="foreign-run"),
])
def test_terminal_rechecks_sealed_exchange_and_operation_state(mutate):
    response = _read_response()
    service, state = _service_with_exchange(response)
    mutate(state)
    with pytest.raises(RuntimeContractConflictError):
        asyncio.run(service.complete_responses_read(
            run_id="run-1", user_id=7, response_id="provider-1",
            answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
            verifier_ran=False, model_owned_read_admission=_admit(response),
        ))
    service.runs.update_status.assert_not_awaited()


@pytest.mark.parametrize("context,last_run", [
    ({"open_proposal_id": "proposal-1"}, "run-1"),
    ({"active_guided_operation": {"status": "collecting"}}, "run-1"),
    ({"active_guided_operation": {"status": "unexpected"}}, "run-1"),
    ({}, "newer-run"),
])
def test_terminal_rechecks_current_conversation_state_after_provider(context, last_run):
    response = _read_response()
    service, _state = _service_with_exchange(response)
    service.conversations.get_by_id_for_user.return_value = SimpleNamespace(
        last_run_id=last_run, context_json=context)
    with pytest.raises(RuntimeContractConflictError, match="model_owned_read_conversation_state_changed"):
        asyncio.run(service.complete_responses_read(
            run_id="run-1", user_id=7, response_id="provider-1",
            answer=FinnResponsesVerifiedAnswer("completed", response.text, None, ()),
            verifier_ran=False, model_owned_read_admission=_admit(response),
        ))
    service.runs.update_status.assert_not_awaited()
