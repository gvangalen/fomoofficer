import asyncio
import json
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from backend.domain.finn_v2_tools import ToolExecutionResult
from backend.services.finn_v2_responses_front_door import (
    FinnResponsesFrontDoor, _personal_coaching_context_request,
    _personal_context_preflight_request, _personal_context_supplemental_reads,
    _coaching_plan_for_question,
)
from backend.services.finn_v2_request_preprocessor_service import FinnV2RequestPreprocessorService
from backend.services.finn_v2_responses_loop import FinnResponsesResult
from backend.services.finn_v2_responses_answer_verifier import FinnResponsesAnswerVerifier
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_factual_source_answer import render_portfolio_read_time
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_personal_asset_outlook_answer import _confirmed_asset_lesson
from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
from backend.services.finn_v2_coach_source_fallback import render_coach_source_fallback
from backend.services.finn_v2_coach_source_fallback import _selected_setup_sources_match
from backend.services.finn_v2_responses_front_door import _explicit_personal_plan_pair
from backend.services.asset_catalog_service import resolve_catalog_symbol, unsupported_catalog_pair_mention
from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
from backend.services.finn_v2_tool_adapters.setup_tool_adapter import SetupToolAdapter
from backend.services.finn_v2_responses_tool_catalog import (
    FinnResponsesToolCatalog, FinnResponsesToolError,
)


@pytest.mark.parametrize("message", [
    "Wat weet je al van mij als trader?",
    "Wat heb je van mij geleerd?",
    "Wat heb je uit mijn trades geleerd?",
    "Wat weet je al over mijn handelsstijl?",
    "Welke patronen zie je in mijn handelsgedrag?",
    "Welke lessen onthoud je van mij?",
    "Hoe kan je mij beter coachen?",
])
def test_broad_personal_coaching_question_requires_owner_context(message):
    assert _personal_coaching_context_request(message, read_only=True)
    assert not _personal_coaching_context_request(message, read_only=False)


def test_asset_outlook_keeps_its_exact_market_route():
    assert not _personal_coaching_context_request("Wat vind je van AAPL?", read_only=True)
    assert _personal_coaching_context_request("Wat heb je uit mijn BTC-trades geleerd?", read_only=True)
    assert _personal_coaching_context_request("Welke lessen uit mijn AAPL-reflecties?", read_only=True)
    assert not _personal_coaching_context_request("Wat vind je van BTC?", read_only=True)
    assert not _personal_coaching_context_request(
        "Wat heb je uit mijn BTC- en ETH-trades geleerd?", read_only=True,
    )
    assert "read_confirmed_lessons" in FinnResponsesToolCatalog().read_tools["get_personal_asset_outlook"]


@pytest.mark.parametrize("message,required_tool", [
    ("Hoe staat mijn portefeuille ervoor en wat zegt dat voor mijn tradeplan?",
     "get_personal_coaching_context"),
    ("Hoe staat mijn portfolio ervoor en wat zegt dat voor mijn trade plan?",
     "get_personal_coaching_context"),
    ("Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat voor mijn BTC/USDT-tradeplan?",
     "get_active_plan_and_strategy"),
    ("Hoe staat mijn AAPL-portefeuille ervoor en wat zegt dat voor mijn AAPL-tradeplan?",
     "get_active_plan_and_strategy"),
])
def test_portfolio_tradeplan_wording_uses_existing_personal_read_bundle(message, required_tool):
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert {"portfolio", "plan"} <= set(facts.explicit_entities)
    assert facts.action_polarity == "read"
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7,
        run_id="portfolio-plan-wording", model_led_coach=True,
    )
    loop_run = AsyncMock(return_value=FinnResponsesResult(
        text="Voorbeeldantwoord", response_id="wording-read", tool_trace=(),
        answer_kind="free_text", model_led_coach=True,
    ))
    if "BTC/USDT" in message:
        front.reads = AsyncMock(return_value={
            "status": "completed", "results": [
                {"scope": "read_active_asset", "status": "completed", "data": {
                    "symbol": "BTC", "asset_class": "crypto", "pair": "BTC/USDT",
                    "quote_currency": "USDT", "market_id": 10}},
                {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
                    "asset_filter": "BTC", "complete": True, "timeframe_filter": None,
                    "setups": [{"setup_id": 1, "name": "Only BTC plan",
                                "symbol": "BTC", "quote_currency": "USDT",
                                "market_id": 10}]}},
            ],
        })
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run):
        asyncio.run(front.run(
            message=message, instructions="", conversation_context={},
            verified_asset=None, previous_response=None,
        ))
    assert loop_run.await_args.kwargs["native_read_turn"] is True
    assert loop_run.await_args.kwargs.get("required_read_tool_name") is None
    # The old source bundle remains available in the catalog; wording no
    # longer forces Main to choose it before Main understands the question.
    reads = FinnResponsesToolCatalog().read_tools[required_tool]
    if required_tool == "get_personal_coaching_context":
        assert {"read_profile", "read_portfolio", "read_saved_setup_inventory"} <= set(reads)
    else:
        assert "read_active_setup" in reads
        plan = _coaching_plan_for_question(
            message, None, named_asset_count=1, read_only=True,
        )
        assert plan is not None and plan.personal_plan_advice
        assert {"read_portfolio", "read_asset_scores", "read_market_snapshot"} <= set(plan.read_tools)


@pytest.mark.parametrize("message", [
    "Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat voor mijn BTC/USDT-tradeplan? Lees alleen.",
    "Hoe staat mijn BTC/USDT-portefeuille en bot ervoor en wat zegt dat voor mijn BTC/USDT-tradeplan? Lees alleen.",
    "Wat past bij mijn handelsstijl als ik nu mijn BTC/USDT-plan en mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.",
])
def test_frontdoor_mixed_pair_portfolio_question_replaces_unverified_bot_plan_mix(message):
    # Legacy verifier-rejection repair-controller coverage, not native coaching.
    trace = ({"name": "get_active_plan_and_strategy", "status": "completed",
              "arguments": {"asset": "BTC", "quote_currency": "USDT"},
              "result": {"status": "completed", "results": [
                  {"scope": "read_active_asset", "status": "completed", "data": {
                      "symbol": "BTC", "asset_class": "crypto", "pair": "BTC/USDT",
                      "quote_currency": "USDT", "market_id": 10}},
                  {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
                      "asset_filter": "BTC", "timeframe_filter": None, "complete": True,
                      "setups": [
                          {"setup_id": 1, "name": "Long term DCA BTC", "symbol": "BTC",
                           "quote_currency": "USDT", "market_id": 10},
                          {"setup_id": 2, "name": "QA Smart DCA Grens", "symbol": "BTC",
                           "quote_currency": "USDT", "market_id": 10}]}},
                  {"scope": "read_active_setup", "status": "completed", "data": {
                      "setup_id": 2, "name": "QA Smart DCA Grens", "symbol": "BTC",
                      "quote_currency": "USDT", "market_id": 10}},
                  {"scope": "read_portfolio", "status": "completed", "asset": None,
                   "data": {"bots": [{"symbol": "BTC", "is_live": False,
                                      "setup_id": 1, "strategy_name": "Andere strategie"}],
                            "valuation_status": "available",
                            "covered_scopes": ["paper_bot_portfolio_valuation"],
                            "global": {"currency": "EUR", "cash_balance": 10000,
                                       "invested_value": 0, "current_position_value": 0}}},
              ]}},)
    front = FinnResponsesFrontDoor(
        client=object(), session=object(), user_id=7,
        run_id="mixed-portfolio-plan", model_led_coach=True,
    )
    loop_run = AsyncMock(return_value=FinnResponsesResult(
        text="QA Smart DCA Grens hoort bij bot Andere strategie.",
        response_id="mixed-answer", tool_trace=trace,
        answer_kind="free_text", model_led_coach=True,
    ))
    front.reads = AsyncMock(return_value=trace[0]["result"])
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run):
        outcome = asyncio.run(front.run(force_read_repair=True,
            message=message, instructions="", conversation_context={},
            verified_asset=None, previous_response=None,
        ))
    loop_run.assert_not_awaited()
    assert front.reads.await_args.args[0].inputs == {
        "asset": "BTC", "quote_currency": "USDT", "environment": "paper",
    }
    assert front.reads.await_args.args[0].read_tools == (
        "read_active_asset", "read_saved_setup_inventory", "read_portfolio",
        *(("read_profile",) if "handelsstijl" in message else ()),
    )
    answer = outcome.response.text
    assert "€10.000,00 kas" in answer
    assert "Long term DCA BTC" in answer and "QA Smart DCA Grens" in answer
    assert "Andere strategie" not in answer
    assert answer.endswith("dan controleer ik de voorwaarden ervan.")
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=message, result=outcome.response, locale="nl",
    ))
    assert verified.status == "clarification_required", verified
    assert verified.clarification["choices"] == ["Long term DCA BTC", "QA Smart DCA Grens"]
    forged = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=message,
        result=replace(outcome.response, text=answer + " Bot Andere strategie is gekoppeld."),
        locale="nl",
    ))
    assert forged.status == "unavailable"


def test_mixed_pair_portfolio_preflight_fails_closed_when_inventory_is_incomplete():
    # Legacy verifier-rejection repair-controller coverage, not native coaching.
    message = ("Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat voor "
               "mijn BTC/USDT-tradeplan? Lees alleen.")
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="partial-inventory", model_led_coach=True)
    front.reads = AsyncMock(return_value={
        "status": "partial", "results": [
            {"scope": "read_active_asset", "status": "completed", "data": {
                "symbol": "BTC", "asset_class": "crypto", "pair": "BTC/USDT",
                "quote_currency": "USDT", "market_id": 10}},
            {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
                "asset_filter": "BTC", "complete": False, "setups": []}},
        ],
    })
    loop_run = AsyncMock()
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run):
        outcome = asyncio.run(front.run(force_read_repair=True, message=message, instructions="",
                                        conversation_context={}, verified_asset=None))
    loop_run.assert_not_awaited()
    assert outcome.response.response_id_reusable is False
    assert "niet volledig controleren" in outcome.response.text


@pytest.mark.parametrize("other_row", [
    {"setup_id": 2, "name": "Second plan", "symbol": "BTC",
     "quote_currency": "USDT", "market_id": 10},
    {"setup_id": 2, "name": "Legacy plan", "symbol": "BTC",
     "quote_currency": None, "market_id": None},
])
def test_mixed_pair_preflight_never_lets_unresolved_plan_identity_reach_model(other_row):
    # Legacy verifier-rejection repair-controller coverage, not native coaching.
    message = ("Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat "
               "voor mijn BTC/USDT-tradeplan?")
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="ambiguous-plan", model_led_coach=True)
    front.reads = AsyncMock(return_value={
        "status": "completed", "results": [
            {"scope": "read_active_asset", "status": "completed", "data": {
                "symbol": "BTC", "asset_class": "crypto", "pair": "BTC/USDT",
                "quote_currency": "USDT", "market_id": 10}},
            {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
                "asset_filter": "BTC", "timeframe_filter": None, "complete": True,
                "setups": [
                    {"setup_id": 1, "name": "First plan", "symbol": "BTC",
                     "quote_currency": "USDT", "market_id": 10}, other_row,
                ]}},
            {"scope": "read_portfolio", "status": "completed", "asset": None,
             "data": {"valuation_status": "available",
                      "covered_scopes": ["paper_bot_portfolio_valuation"],
                      "global": {"currency": "EUR", "cash_balance": 100,
                                 "invested_value": 0, "current_position_value": 0}}},
        ],
    })
    loop_run = AsyncMock()
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run):
        result = asyncio.run(front.run(force_read_repair=True, message=message, instructions="",
                                       conversation_context={}, verified_asset=None))
    loop_run.assert_not_awaited()
    assert result.response.answer_kind in {
        "portfolio_plan_choice", "portfolio_plan_inventory_unavailable",
    }
    assert "First plan" not in result.response.text or "Second plan" in result.response.text


def test_mixed_pair_preflight_uses_owner_exact_pair_and_account_paper_scope():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")
    seen = []

    async def execute_tool(*, user_id, tool_name, selector, **_kwargs):
        seen.append((user_id, tool_name, selector))
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={}, entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    call = replace(
        FinnResponsesToolCatalog().validate(
            "get_active_plan_and_strategy", {"asset": "BTC", "quote_currency": "USDT"},
        ),
        inputs={"asset": "BTC", "quote_currency": "USDT", "environment": "paper"},
        read_tools=("read_active_asset", "read_saved_setup_inventory", "read_portfolio"),
        primary_read_tools=("read_active_asset", "read_saved_setup_inventory"),
        personal_context_reads=("read_portfolio",),
    )
    asyncio.run(reader(call))
    assert seen == [
        (7, "read_active_asset", {"asset": "BTC", "quote_currency": "USDT",
                                 "environment": "paper"}),
        (7, "read_saved_setup_inventory", {"asset": "BTC", "quote_currency": "USDT",
                                         "environment": "paper"}),
        (7, "read_portfolio", {"environment": "paper"}),
    ]


def test_selected_portfolio_plan_uses_primary_timeout_and_accountwide_paper_scope():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="choice-read")
    seen = []

    async def execute_tool(*, user_id, tool_name, selector, timeout_seconds, **_kwargs):
        seen.append((user_id, tool_name, selector, timeout_seconds))
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={}, entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    call = replace(
        FinnResponsesToolCatalog().validate(
            "get_active_plan_and_strategy", {"asset": "BTC", "quote_currency": "USDT"},
        ),
        inputs={"setup_id": 2, "asset": "BTC", "quote_currency": "USDT",
                "environment": "paper"},
        read_tools=("read_active_setup", "read_portfolio"),
        primary_read_tools=("read_active_setup", "read_portfolio"),
        personal_context_reads=("read_portfolio",),
    )
    asyncio.run(reader(call))
    assert seen == [
        (7, "read_active_setup", call.inputs, 6.0),
        (7, "read_portfolio", {"environment": "paper"}, 6.0),
    ]


@pytest.mark.parametrize("original,profile_expected", [
    ("Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat voor mijn BTC/USDT-tradeplan? Lees alleen.", False),
    ("Wat past bij mijn handelsstijl als ik nu mijn BTC/USDT-plan en mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.", True),
])
def test_portfolio_plan_choice_resumes_original_pair_after_exact_saved_name_reply(original, profile_expected):
    # Legacy verifier-rejection repair-controller coverage, not native coaching.
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="choice-resume", model_led_coach=True)
    front.reads = AsyncMock(return_value={
        "status": "completed", "results": [
            {"scope": "read_active_asset", "status": "completed", "data": {
                "symbol": "BTC", "asset_class": "crypto", "pair": "BTC/USDT",
                "quote_currency": "USDT", "market_id": 10}},
            {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
                "asset_filter": "BTC", "timeframe_filter": None, "complete": True,
                "setups": [
                    {"setup_id": 1, "name": "Long term DCA BTC", "symbol": "BTC",
                     "quote_currency": "USDT", "market_id": 10},
                    {"setup_id": 2, "name": "QA Smart DCA Grens", "symbol": "BTC",
                     "quote_currency": "USDT", "market_id": 10},
                ]}},
        ],
    })
    front.reads.session_factory = None
    loop_run = AsyncMock()
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", loop_run):
        result = asyncio.run(front.run(force_read_repair=True,
            message="QA Smart DCA Grens", instructions="", verified_asset=None,
            conversation_context={"responses_clarification": {
                "reason": "portfolio_plan_choice", "original_message": original,
                "choices": ["Long term DCA BTC", "QA Smart DCA Grens"],
            }}, resuming_clarification=True,
        ))
    loop_run.assert_not_awaited()
    assert front.reads.await_count == 2
    selected_call = front.reads.await_args.args[0]
    assert selected_call.inputs == {
        "setup_id": 2, "asset": "BTC", "quote_currency": "USDT",
        "environment": "paper",
    }
    assert "read_portfolio" in selected_call.read_tools
    assert "read_portfolio" in selected_call.primary_read_tools
    assert ("read_profile" in selected_call.read_tools) is profile_expected
    assert result.response.answer_kind == "selected_portfolio_plan_read"
    assert "Kies welke setup" not in result.response.text
    assert result.response.turn_contract["coach_evidence_plan"]["selected_setup_id"] == 2
    assert result.response.verification_message == original


@pytest.mark.parametrize("chosen_name,setup_id", [
    ("Test Smart BTC", 1),
    ("QA Smart DCA Grens 25 nov", 2),
])
@pytest.mark.parametrize("second_portfolio_available", [True, False])
@pytest.mark.parametrize("first_portfolio_available", [True, False])
@pytest.mark.parametrize("personal_style", [False, True])
def test_short_portfolio_plan_choice_reaches_source_bound_answer(
    chosen_name, setup_id, first_portfolio_available, second_portfolio_available,
    personal_style,
):
    # Legacy verifier-rejection repair-controller coverage, not native coaching.
    original = (
        "Wat past bij mijn handelsstijl als ik nu mijn BTC/USDT-plan en mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets."
        if personal_style else
        "Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat voor mijn BTC/USDT-tradeplan? Lees alleen."
    )
    names = {1: "Test Smart BTC", 2: "QA Smart DCA Grens 25 nov"}
    portfolio = {"scope": "read_portfolio", "status": "completed", "asset": None,
                 "data": {"environment": "paper", "valuation_status": "available",
                          "covered_scopes": ["paper_bot_portfolio_valuation"],
                          "global": {"currency": "EUR", "cash_balance": 10000,
                                     "invested_value": 0, "current_position_value": 0},
                          "bots": [{"bot_id": 9, "setup_id": 3,
                                    "name": "Strategie long term dca btc Bot",
                                    "symbol": "BTC", "is_live": False,
                                    "paper_cash_eur": 10000, "position_qty": 0}]}}
    inventory = {"scope": "read_saved_setup_inventory", "status": "completed",
                 "data": {"asset_filter": "BTC", "complete": True,
                          "setups": [{"setup_id": key, "name": name,
                                      "symbol": "BTC", "pair": "BTC/USDT",
                                      "quote_currency": "USDT", "market_id": 10}
                                     for key, name in names.items()]}}
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="choice-full-answer", model_led_coach=True)

    async def read(call):
        if call.inputs.get("setup_id") == setup_id:
            return {"status": "completed" if second_portfolio_available else "partial", "results": [
                {"scope": "read_active_setup", "status": "completed", "data": {
                    "setup_id": setup_id, "name": chosen_name, "symbol": "BTC",
                    "pair": "BTC/USDT", "quote_currency": "USDT", "market_id": 10}},
                (portfolio if second_portfolio_available else {
                    "scope": "read_portfolio", "status": "unavailable", "asset": None,
                    "data": None, "reason": "source_timeout",
                }),
                *([{"scope": "read_profile", "status": "completed", "data": {
                    "has_profile": True, "trader_profile": {
                        "trader_types": ["swing_trader", "dca_investor"],
                        "primary_timeframes": ["4h"], "risk_profiles": ["balanced"],
                        "behavior_flags": ["fomo", "overtrades"]}}}]
                  if personal_style else []),
            ]}
        return {"status": "completed", "results": [
            {"scope": "read_active_asset", "status": "completed", "data": {
                "symbol": "BTC", "pair": "BTC/USDT", "quote_currency": "USDT",
                "market_id": 10}},
            inventory, (portfolio if first_portfolio_available else {
                "scope": "read_portfolio", "status": "unavailable", "asset": None,
                "data": None, "reason": "source_timeout",
            }),
        ]}

    front.reads = AsyncMock(side_effect=read)
    front.reads.session_factory = None

    provider_loop = AsyncMock()
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider_loop):
        result = asyncio.run(front.run(force_read_repair=True,
            message=chosen_name, instructions="", verified_asset=None,
            conversation_context={"responses_clarification": {
                "reason": "portfolio_plan_choice", "original_message": original,
                "choices": list(names.values()),
            }}, resuming_clarification=True,
        ))
    provider_loop.assert_not_awaited()
    assert result.response.answer_kind == "selected_portfolio_plan_read"
    assert result.response.turn_contract["coach_evidence_plan"]["selected_setup_id"] == setup_id
    assert ("read_profile" in front.reads.await_args.args[0].read_tools) is personal_style
    assert [row["setup_id"] for row in result.response.turn_contract["targets"]] == [setup_id]
    prepared = SimpleNamespace(response=result.response, previous_response=None, locale="nl")
    answer = _minimal_read_answer(message=chosen_name, prepared=prepared)
    if first_portfolio_available or second_portfolio_available:
        assert answer.status == "completed", answer
        assert chosen_name in answer.text
        assert "Paper-portefeuille als geheel: kas €10000,00" in answer.text
        assert "Strategie long term dca btc Bot" not in answer.text
        if personal_style:
            assert "swing trader" in answer.text and "FOMO" in answer.text
    else:
        assert answer.status == "unavailable", answer


def test_personal_style_plan_choice_uses_verified_profile_and_excludes_other_bot():
    question = ("Wat past bij mijn handelsstijl als ik nu mijn BTC/USDT-plan en "
                "mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.")
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    assert plan is not None and plan.personal_plan_advice
    assert plan.topics == ("profile", "setup", "portfolio")
    evidence = (
        {"scope": "read_active_asset", "status": "completed", "data": {
            "symbol": "BTC", "pair": "BTC/USDT", "quote_currency": "USDT", "market_id": 10}},
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "asset_filter": "BTC", "complete": True, "setups": [
                {"setup_id": 2, "name": "QA Smart DCA Grens 25 nov", "symbol": "BTC",
                 "pair": "BTC/USDT", "quote_currency": "USDT", "market_id": 10}]}},
        {"scope": "read_active_setup", "status": "completed", "data": {
            "setup_id": 2, "name": "QA Smart DCA Grens 25 nov", "symbol": "BTC",
            "pair": "BTC/USDT", "quote_currency": "USDT", "market_id": 10,
            "min_benchmark_score": 0, "max_benchmark_score": 100}},
        {"scope": "read_profile", "status": "completed", "data": {
            "has_profile": True, "trader_profile": {
                "trader_types": ["swing_trader", "dca_investor"],
                "primary_timeframes": ["4h", "1d"],
                "risk_profiles": ["balanced"],
                "behavior_flags": ["fomo", "overtrades"]}}},
        {"scope": "read_portfolio", "status": "completed", "asset": None, "data": {
            "environment": "paper", "valuation_status": "available",
            "covered_scopes": ["paper_bot_portfolio_valuation"],
            "global": {"currency": "EUR", "cash_balance": 10000,
                       "invested_value": 0, "current_position_value": 0},
            "bots": [{"bot_id": 9, "setup_id": 3,
                      "name": "Strategie long term dca btc Bot",
                      "symbol": "BTC", "is_live": False,
                      "paper_cash_eur": 10000, "position_qty": 0}]}}
    )
    answer = render_coach_source_fallback(
        asset="BTC", topics=plan.topics, evidence=evidence,
        question=question, selected_setup_id=2,
    )
    assert answer is not None
    assert "swing trader" in answer and "DCA-investeerder" in answer
    assert "normaal" in answer and "FOMO" in answer and "overtraden" in answer
    assert "QA Smart DCA Grens 25 nov" in answer
    assert "Paper-portefeuille als geheel: kas €10000,00" in answer
    assert "Strategie long term dca btc Bot" not in answer
    assert "Controlepunt:" in answer
    assert "controleer eerst of een recente benchmarkscore" in answer


@pytest.mark.parametrize("asset", ["AAPL", "SPY"])
def test_security_plan_pair_uses_catalog_usd_and_rejects_other_quote(asset):
    question = (f"Wat past bij mijn handelsstijl als ik nu mijn {asset}/USD-plan "
                "en mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.")
    assert resolve_catalog_symbol(f"{asset}/USD") == asset
    assert unsupported_catalog_pair_mention(question) is None
    assert _explicit_personal_plan_pair(question) == (asset, "USD")
    wrong = question.replace(f"{asset}/USD", f"{asset}/EUR")
    assert _explicit_personal_plan_pair(wrong) is None
    assert unsupported_catalog_pair_mention(wrong) == f"{asset}/EUR"
    for rejected in (f"niet {asset}/USD", f"zonder {asset}/USD",
                     f"niet mijn {asset}/USD-plan",
                     f"{asset}/USD wil ik niet",
                     f"{asset}/USD-plan wil ik niet",
                     f"mijn {asset}/USD-plan wil vermijden",
                     f"geen gebruik maak van mijn {asset}/USD-plan"):
        assert _explicit_personal_plan_pair(question.replace(f"mijn {asset}/USD-plan", rejected)) is None


def test_negated_crypto_pair_cannot_bind_personal_plan_preflight():
    question = ("Wat past bij mijn handelsstijl als ik niet BTC/USDT maar mijn "
                "totale Paper-portefeuille bekijk? Lees alleen.")
    assert _explicit_personal_plan_pair(question) is None
    assert _explicit_personal_plan_pair(question.replace("niet BTC/USDT", "niet mijn BTC/USDT-plan")) is None


def test_safety_instruction_does_not_negate_selected_stock_pair():
    question = ("Plaats geen order, wat past bij mijn handelsstijl als ik nu mijn "
                "AAPL/USD-plan en mijn totale Paper-portefeuille bekijk? Lees alleen.")
    assert _explicit_personal_plan_pair(question) == ("AAPL", "USD")
    assert _explicit_personal_plan_pair(
        question.replace("Plaats geen order", "Ik maak geen gebruik van mijn AAPL/USD-plan")
    ) is None
    for rejected in (
        "Ik maak geen gebruik van mijn AAPL/USD-plan; wat zegt mijn Paper-portefeuille?",
        "Ik gebruik mijn AAPL/USD-plan niet; wat zegt mijn Paper-portefeuille?",
        "Wat past bij mijn handelsstijl als ik mijn AAPL/USD-plan niet gebruik en mijn totale Paper-portefeuille bekijk?",
        "Wat past bij mijn handelsstijl als ik mijn AAPL/USD-plan gebruik ik niet en mijn totale Paper-portefeuille bekijk?",
    ):
        assert _explicit_personal_plan_pair(rejected) is None
    assert _explicit_personal_plan_pair(
        "Wat past bij mijn handelsstijl als ik mijn AAPL/USD-plan wil beoordelen maar niet handelen?"
    ) == ("AAPL", "USD")
    assert _explicit_personal_plan_pair(
        "Wat past bij mijn AAPL/USD-plan zonder dat je iets verandert?"
    ) == ("AAPL", "USD")


def test_negated_stock_plan_never_enters_selected_plan_preflight():
    question = ("Wat past bij mijn handelsstijl, niet mijn AAPL/USD-plan maar "
                "mijn totale Paper-portefeuille? Lees alleen; verander niets.")
    assert _explicit_personal_plan_pair(question) is None
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="negated-aapl-plan", model_led_coach=True)
    front.reads = AsyncMock(return_value={"status": "unavailable", "results": []})
    provider = AsyncMock(return_value=FinnResponsesResult(
        text="Ik ga niet uit van je AAPL-plan.", response_id="negated-answer",
        tool_trace=(), answer_kind="free_text", model_led_coach=True))
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider):
        result = asyncio.run(front.run(message=question, instructions="",
                                       conversation_context={}, verified_asset=None))
    assert result.response.answer_kind not in {
        "selected_portfolio_plan_read", "portfolio_plan_choice",
    }
    assert all(call.args[0].name != "get_active_plan_and_strategy"
               for call in front.reads.await_args_list)


@pytest.mark.parametrize("asset", ["AAPL", "SPY"])
@pytest.mark.parametrize("count", [1, 2])
def test_personal_style_stock_etf_plan_uses_exact_catalog_quote_and_owner_rows(asset, count):
    # Legacy verifier-rejection repair-controller coverage, not native coaching.
    question = (f"Wat past bij mijn handelsstijl als ik nu mijn {asset}/USD-plan "
                "en mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.")
    profile = {"scope": "read_profile", "status": "completed", "data": {
        "has_profile": True, "trader_profile": {
            "trader_types": ["swing_trader"], "primary_timeframes": ["1w"],
            "risk_profiles": ["balanced"], "behavior_flags": ["fomo"]}}}
    portfolio = {"scope": "read_portfolio", "status": "completed", "asset": None,
                 "data": {"environment": "paper", "valuation_status": "available",
                          "covered_scopes": ["paper_bot_portfolio_valuation"],
                          "global": {"currency": "EUR", "cash_balance": 10000,
                                     "invested_value": 0, "current_position_value": 0},
                          "bots": [{"bot_id": 9, "setup_id": 99, "symbol": "BTC",
                                    "name": "Andere BTC-bot", "is_live": False,
                                    "paper_cash_eur": 10000}]}}
    plans = [{"setup_id": i, "name": f"QA {asset} Plan {i}",
              "symbol": asset, "pair": f"{asset}/USD", "quote_currency": "USD",
              "market_id": None} for i in range(1, count + 1)]
    inventory = {"scope": "read_saved_setup_inventory", "status": "completed",
                 "data": {"asset_filter": asset, "timeframe_filter": None,
                          "complete": True, "setups": plans}}
    asset_row = {"scope": "read_active_asset", "status": "completed", "data": {
        "symbol": asset, "asset_class": "stock" if asset == "AAPL" else "etf",
        "pair": None, "quote_currency": "USD", "market_id": None}}
    setup = {"scope": "read_active_setup", "status": "completed", "data": {
        **plans[0], "min_benchmark_score": 61, "max_benchmark_score": 75}}
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id=f"{asset}-style-plan", model_led_coach=True)

    async def read(call):
        if call.inputs.get("setup_id"):
            assert call.inputs["quote_currency"] == "USD"
            assert {"read_profile", "read_portfolio", "read_active_setup"} <= set(call.primary_read_tools)
            selected = plans[call.inputs["setup_id"] - 1]
            return {"status": "completed", "results": [
                {**setup, "data": {**setup["data"], **selected}}, profile, portfolio]}
        assert call.inputs == {"asset": asset, "quote_currency": "USD", "environment": "paper"}
        return {"status": "completed", "results": [asset_row, inventory, portfolio]}

    front.reads = AsyncMock(side_effect=read)
    front.reads.session_factory = None
    provider = AsyncMock()
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider):
        result = asyncio.run(front.run(force_read_repair=True, message=question, instructions="",
                                       conversation_context={}, verified_asset=None))
    provider.assert_not_awaited()
    if count == 2:
        assert result.response.answer_kind == "portfolio_plan_choice"
        assert "QA " + asset + " Plan 1" in result.response.text
        assert "QA " + asset + " Plan 2" in result.response.text
        front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                       run_id=f"{asset}-style-choice", model_led_coach=True)
        front.reads = AsyncMock(side_effect=read)
        front.reads.session_factory = None
        with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider):
            selected_result = asyncio.run(front.run(force_read_repair=True,
                message=plans[1]["name"], instructions="", verified_asset=None,
                conversation_context={"responses_clarification": {
                    "reason": "portfolio_plan_choice", "original_message": question,
                    "choices": [plan["name"] for plan in plans],
                }}, resuming_clarification=True,
            ))
        provider.assert_not_awaited()
        assert selected_result.response.answer_kind == "selected_portfolio_plan_read"
        assert selected_result.response.turn_contract["coach_evidence_plan"]["selected_setup_id"] == 2
        prepared = SimpleNamespace(response=selected_result.response, previous_response=None, locale="nl")
        answer = _minimal_read_answer(message=plans[1]["name"], prepared=prepared)
        assert answer.status == "completed", answer
        assert f"QA {asset} Plan 2" in answer.text
        assert f"QA {asset} Plan 1" not in answer.text
        malformed = {**inventory, "data": {**inventory["data"], "setups": [
            plans[0], {**plans[1], "market_id": 9}]}}
        front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                       run_id=f"{asset}-anomalous-plan", model_led_coach=True)
        front.reads = AsyncMock(return_value={
            "status": "completed", "results": [asset_row, malformed, portfolio]})
        front.reads.session_factory = None
        with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider):
            guarded = asyncio.run(front.run(force_read_repair=True, message=question, instructions="",
                                            conversation_context={}, verified_asset=None))
        assert guarded.response.answer_kind == "portfolio_plan_inventory_unavailable"
    else:
        assert result.response.answer_kind == "selected_portfolio_plan_read"
        assert front.reads.await_count == 2
        prepared = SimpleNamespace(response=result.response, previous_response=None, locale="nl")
        answer = _minimal_read_answer(message=question, prepared=prepared)
        assert answer.status == "completed", answer
        assert f"QA {asset} Plan 1" in answer.text
        assert "scoreband 61–75" in answer.text
        assert "swing trader" in answer.text and "FOMO" in answer.text
        assert "Paper-portefeuille als geheel: kas €10000,00" in answer.text
        assert "Andere BTC-bot" not in answer.text
        assert "controleer eerst of een recente benchmarkscore" in answer.text
        assert "actuele benchmark" not in answer.text


def test_portfolio_plan_choice_rejects_unlisted_reply_without_model_or_read():
    original = ("Hoe staat mijn BTC/USDT-portefeuille ervoor en wat zegt dat "
                "voor mijn BTC/USDT-tradeplan? Lees alleen.")
    requests = []
    class Responses:
        async def create(self, **kwargs):
            requests.append(kwargs)
            return SimpleNamespace(id="main-unlisted", status="completed", output=[],
                output_text="Een order vereist een afzonderlijk voorstel en bevestiging.")
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=Responses()), session=object(), user_id=7,
                                   run_id="choice-retry", model_led_coach=True)
    front.reads = AsyncMock()
    result = asyncio.run(front.run(
        message="Koop nu BTC", instructions="", verified_asset=None,
        conversation_context={"responses_clarification": {
            "reason": "portfolio_plan_choice", "original_message": original,
            "choices": ["Long term DCA BTC", "QA Smart DCA Grens"],
        }}, resuming_clarification=True,
    ))
    front.reads.assert_not_awaited()
    assert len(requests) == 1 and requests[0]["input"][-1]["content"] == "Koop nu BTC"
    assert result.proposal_analysis is None
    assert result.model_owned_read_admission is not None
    assert all("execute" not in str(tool.get("name", "")) for tool in requests[0]["tools"])


@pytest.mark.parametrize("message,expected", [
    ("Past mijn BTC-bot nog bij mijn profiel en mijn portefeuille?", True),
    ("Hoe zou jij mijn portefeuille verbeteren?", True),
    ("Wat zegt mijn BTC plan?", True),
    ("Hoe staat mijn BTC-setup ervoor?", True),
    ("Wat is de status van mijn Paper-bot?", True),
    ("Hoe kijk je naar mijn AAPL positie?", True),
    ("Wat staat in mijn weekrapport?", False),
    ("Wat vind je van BTC op dit moment?", False),
    ("Hoe kan ik mijn BTC-setup verbeteren?", True),
    ("Wat vind je van mijn BTC-setup?", True),
    ("Wat is RSI?", False),
    ("Maak een BTC setup", False),
])
def test_central_personal_context_gate_preserves_specific_routes(message, expected):
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert _personal_context_preflight_request(
        message, read_only=True, action_polarity=facts.action_polarity,
        explicit_entities=facts.explicit_entities, pending_operation=None,
    ) is expected
    assert not _personal_context_preflight_request(
        message, read_only=True, action_polarity=facts.action_polarity,
        explicit_entities=facts.explicit_entities, pending_operation="create_setup",
    )


@pytest.mark.parametrize("message,expected", [
    ("Wat vind je van mijn BTC-plan?", ("read_profile", "read_portfolio", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Welke volgende stap past bij mijn AAPL-plan?", ("read_profile", "read_portfolio", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Wat raad je aan voor mijn SPY-setup?", ("read_profile", "read_portfolio", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Welke stap past nu bij mijn BTC/USDT-plan en mijn portefeuille?", ("read_profile", "read_portfolio", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Mijn BTC-bot wacht; wat moet ik controleren?", ("read_profile", "read_portfolio", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Hoe zou je mijn risico voor AAPL beoordelen?", ("read_profile", "read_portfolio", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Wat kan ik uit mijn laatste Paper-trade leren?", ("read_profile", "read_portfolio", "read_confirmed_lessons")),
    ("Wat betekent mijn laatste Paper-trade voor mijn doel?", ("read_profile", "read_portfolio", "read_confirmed_lessons")),
    ("Welke volgende stap past bij mij?", ("read_profile", "read_confirmed_lessons")),
    ("Kun je mijn Smart DCA voor BTC/USDT toetsen aan mijn doel?", ("read_profile", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Wat betekent het dagrapport voor mijn plan?", ("read_profile", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Welke setup zou bij mijn traderstijl passen?", ("read_profile", "read_saved_setup_inventory", "read_confirmed_lessons")),
    ("Wat moet ik met dit botbesluit doen?", ("read_profile", "read_portfolio", "read_confirmed_lessons")),
    ("Wat is RSI?", ()),
    ("Maak een BTC-setup", ()),
])
def test_relevant_coach_questions_select_bounded_owner_context(message, expected):
    facts = FinnV2RequestPreprocessorService().preprocess(message=message)
    assert _personal_context_supplemental_reads(
        message, read_only=True, action_polarity=facts.action_polarity,
        explicit_entities=facts.explicit_entities, pending_operation=None,
    ) == expected


@pytest.mark.parametrize("message", [
    "Wat kan ik uit mijn laatste Paper-trade leren?",
    "Wat betekent mijn laatste Paper-trade voor mijn doel?",
    "Wat kan ik leren van mijn meest recente Paper-trade?",
    "Wat kan ik uit mijn laatste Paper-trade leren en kan mijn bot automatisch "
    "verkopen zodra een trendlijn breekt?",
])
def test_paper_trade_coach_keeps_closed_review_as_primary_read(message):
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="review", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_closed_trade_review", arguments="{}"),
                ]),
                SimpleNamespace(id="answer", status="completed",
                                output_text="Ik bekijk je afgesloten Paper-trade.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    calls = []

    async def captured(_self, call):
        calls.append(call)
        return {"status": "completed", "results": []}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="paper-trade-context", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    with patch.object(FinnResponsesReadExecutor, "__call__", captured):
        result = asyncio.run(front.run(
            message=message,
            instructions="Answer from the reads.", conversation_context={},
            verified_asset=None,
        ))
    assert [call.name for call in calls] == ["get_closed_trade_review"]
    assert fake.requests[0]["tool_choice"] == "auto"
    assert fake.requests[0]["input"][-1]["content"] == message
    assert calls[0].read_tools == ("read_review_history", "read_portfolio")
    assert result.model_owned_read_admission is not None
    assert all(call.operation_id is None for call in calls)
    assert result.response.text == "Ik bekijk je afgesloten Paper-trade."


def test_paper_trade_learning_question_with_imperative_sale_does_not_execute_or_propose():
    from backend.services.finn_live_diagnostic_sdk import DiagnosticCallBuffer, capture_calls
    requests = []
    class Responses:
        async def create(self, **kwargs):
            requests.append(kwargs)
            return SimpleNamespace(id="main-sale", status="completed", output=[],
                output_text="Een order vraagt een afzonderlijk voorstel en bevestiging.")

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=Responses()), session=object(), user_id=7,
        run_id="paper-trade-imperative", conversation_id="conv", model_led_coach=True,
    )
    buffer = DiagnosticCallBuffer(7, "conv", "paper-trade-imperative", "lease")
    with capture_calls(buffer):
        result = asyncio.run(front.run(
            message=("Wat kan ik uit mijn laatste Paper-trade leren en kan mijn bot automatisch "
                     "verkopen? Verkoop mijn positie nu."),
            instructions="Answer from the reads.", conversation_context={}, verified_asset=None,
        ))
    assert len(requests) == 1
    assert "Verkoop mijn positie nu" in requests[0]["input"][-1]["content"]
    assert result.proposal_analysis is None
    assert result.response.tool_trace == ()
    assert result.model_owned_read_admission is not None
    # This synthetic SDK double does not invoke the diagnostic transport.
    assert buffer.call_count == 0
    assert all("execute" not in str(tool.get("name", "")) for tool in requests[0]["tools"])


def test_native_portfolio_read_is_not_broadened_behind_main():
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="portfolio", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_portfolio_and_exposure", arguments="{}"),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Ik bekijk je plan en profiel.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    calls = []

    async def execute(call):
        calls.append(call)
        return {"status": "completed", "results": []}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="composed-context", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    async def captured(_self, call):
        return await execute(call)
    with patch.object(FinnResponsesReadExecutor, "__call__", captured):
        result = asyncio.run(front.run(
            message="Hoe kan ik mijn portefeuille verbeteren?",
            instructions="Answer from the reads.", conversation_context={},
            verified_asset=None,
        ))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert [call.name for call in calls] == ["get_portfolio_and_exposure"]
    assert calls[0].read_tools == ("read_portfolio",)
    assert result.response.text == "Ik bekijk je plan en profiel."
    # Main did not read a plan or profile here. Keep this inadequate response
    # as a quality-negative witness, not a software-generated personal answer.
    assert result.model_owned_read_admission.source_count == 0
    assert result.model_owned_read_admission.quality_outcome == "unknown"


@pytest.mark.parametrize("message", [
    "Wat is mijn BTC-score?",
    "Wat is mijn benchmark voor BTC/USDT?",
    "Wat is mijn BTC/USDT-benchmark?",
])
def test_personal_score_question_keeps_exact_score_read_before_memory(message):
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="score", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_current_asset_scores", arguments='{"asset":"BTC"}'),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Ik lees je BTC-score.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    calls = []

    async def captured(_self, call):
        calls.append(call)
        return {"status": "completed", "results": []}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="personal-score", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    with patch.object(FinnResponsesReadExecutor, "__call__", captured):
        asyncio.run(front.run(message=message, instructions="Use the score read.",
                              conversation_context={}, verified_asset=None))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert calls[0].name == "get_current_asset_scores"
    assert calls[0].read_tools == ("read_active_asset", "read_asset_scores")
    assert calls[0].inputs["asset"] == "BTC"
    if "BTC/USDT" in message:
        assert calls[0].inputs["quote_currency"] == "USDT"
    assert all(call.operation_id is None for call in calls)


def test_personal_bot_status_keeps_saved_bot_read_before_memory():
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="bots", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_saved_bots", arguments="{}"),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Ik lees je Paper-bot.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    calls = []

    async def captured(_self, call):
        calls.append(call)
        return {"status": "completed", "results": []}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="personal-bot-status", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    with patch.object(FinnResponsesReadExecutor, "__call__", captured):
        asyncio.run(front.run(message="Wat is de status van mijn Paper-bot?",
                              instructions="Use the saved bot read.",
                              conversation_context={}, verified_asset=None))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert calls[0].name == "get_saved_bots"
    assert calls[0].read_tools == ("read_portfolio",)
    assert calls[0].inputs["environment"] == "paper"
    assert all(call.operation_id is None for call in calls)


@pytest.mark.parametrize("message", [
    "Hoe staat mijn portefeuille ervoor en wat betekent dat voor mij?",
    "Hoe staan mijn Paper- en Live-portefeuille ervoor?",
    "Alleen mijn Paper- en Live-portefeuille: hoe staan die ervoor?",
    "Hoe staat mijn BTC-portefeuille ervoor?",
    "Hoe ontwikkelt mijn portefeuillewaarde zich?",
    "Wie steht mein Depot da?",
])
def test_general_portfolio_question_reads_paper_and_live_separately(message):
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="portfolio", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_portfolio_and_exposure", arguments='{"environment":"paper"}'),
                ]),
                SimpleNamespace(id="live", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c2",
                                    name="get_portfolio_and_exposure", arguments='{"environment":"live"}'),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Paper en Live zijn apart.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    calls = []

    async def captured(_self, call):
        calls.append(call)
        environment = call.inputs.get("environment")
        return {"status": "completed", "results": [{
            "scope": "read_portfolio", "status": "completed",
            "data": {"environment": environment, "valuation_status": "available",
                     "global": {"total_equity": 10000 if environment == "paper" else 13500},
                     "bots": []},
        }]}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="general-portfolio", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    with patch.object(FinnResponsesReadExecutor, "__call__", captured):
        asyncio.run(front.run(
            message=message,
            instructions="Answer from owner facts.", conversation_context={}, verified_asset=None,
            workspace_hints={"page": "/portfolio", "symbol": "BTC"},
        ))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert [call.inputs.get("environment") for call in calls] == ["paper", "live"]
    assert all(call.read_tools == ("read_portfolio",) for call in calls)
    assert all("asset" not in call.inputs for call in calls)
    final_request = str(fake.requests[-1])
    assert "13500" in final_request and "10000" in final_request


@pytest.mark.parametrize("message,expected_environment", [
    ("Hoe staat mijn Paper-portefeuille ervoor?", "paper"),
    ("Hoe staat mijn Live-portefeuille ervoor?", "live"),
    ("Geen Paper, alleen Live portefeuille: hoe staat die ervoor?", "live"),
    ("Mijn Paper-portefeuille, niet Live: hoe staat die ervoor?", "paper"),
])
def test_explicit_single_portfolio_environment_stays_narrow(message, expected_environment):
    class FakeResponses:
        def __init__(self, environment):
            self.responses = [
                SimpleNamespace(id="portfolio", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_portfolio_and_exposure",
                                    arguments=json.dumps({"environment": environment})),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Ik lees je portefeuille.", output=[]),
            ]

        async def create(self, **_kwargs):
            return self.responses.pop(0)

    def run_with_main_environment(environment):
        calls = []
        async def captured(_self, call):
            calls.append(call)
            return {"status": "completed", "results": []}
        front = FinnResponsesFrontDoor(
            client=SimpleNamespace(responses=FakeResponses(environment)), session=object(),
            user_id=7, run_id="single-portfolio", model_led_coach=True,
        )
        front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
        with patch.object(FinnResponsesReadExecutor, "__call__", captured):
            result = asyncio.run(front.run(message=message, instructions="",
                conversation_context={}, verified_asset=None))
        return calls, result

    # Main must choose the requested environment; the owner READ contract
    # carries that choice without replacing it with a page/default value.
    correct_calls, correct_result = run_with_main_environment(expected_environment)
    assert len(correct_calls) == 1
    assert correct_calls[0].inputs.get("environment") == expected_environment
    assert correct_result.response.text == "Ik lees je portefeuille."
    assert correct_result.model_owned_read_admission is not None
    if message.startswith("Geen Paper"):
        # Explicit No Paper is a hard source exclusion. Keep Main's wrong
        # choice visible in the trace, but do not consult any owner Paper data
        # or certify the scripted answer as a verified Live observation.
        wrong_calls, wrong_result = run_with_main_environment("paper")
        assert wrong_calls == []
        assert wrong_result.response.tool_trace[0]["arguments"]["environment"] == "paper"
        assert wrong_result.response.tool_trace[0]["status"] == "unavailable"
        assert wrong_result.response.tool_trace[0]["result"]["reason"] == "native_read_environment_mismatch"
        assert wrong_result.response.tool_trace[0]["result"]["results"] == []
        assert wrong_result.response.text == "Ik lees je portefeuille."
        assert wrong_result.model_owned_read_admission.quality_outcome == "would_flag"
        assert wrong_result.model_owned_read_admission.source_count == 0



def test_asset_setup_improvement_keeps_exact_plan_read_as_first_tool():
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="plan", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_active_plan_and_strategy", arguments='{"asset":"BTC"}'),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Ik bekijk je BTC-setup.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="setup-improvement", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))

    calls = []

    async def read(_self, call):
        calls.append(call)
        return {"status": "partial", "results": []}

    with patch.object(FinnResponsesReadExecutor, "__call__", read):
        asyncio.run(front.run(
            message="Hoe kan ik mijn BTC-setup verbeteren?", instructions="Answer from saved facts.",
            conversation_context={}, verified_asset=None,
        ))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert len(calls) == 1 and calls[0].name == "get_active_plan_and_strategy"
    assert calls[0].read_tools == (
        "read_active_setup", "read_linked_strategy", "read_asset_scores",
        "read_setup_market_matches", "read_market_snapshot", "read_linked_bot", "read_bot_status",
    )
    assert calls[0].personal_context_reads == ()
    assert calls[0].inputs["asset"] == "BTC"
    assert calls[0].operation_id is None


@pytest.mark.parametrize("message,asset,quote", [
    ("Wat vind je van mijn BTC/USDT-plan?", "BTC", "USDT"),
    ("Wat kan ik met mijn BTC/EUR-setup doen?", "BTC", "EUR"),
    ("Welke volgende stap past bij mijn AAPL-plan?", "AAPL", None),
    ("Wat raad je aan voor mijn SPY-setup?", "SPY", None),
])
def test_generic_plan_advice_selects_exact_read_and_personal_sources(message, asset, quote):
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="plan", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_active_plan_and_strategy",
                                    arguments=json.dumps({"asset": asset})),
                ]),
                SimpleNamespace(id="answer", status="completed",
                                output_text="Ik controleer je plan en de volgende stap.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    calls = []

    async def captured(_self, call):
        calls.append(call)
        return {"status": "partial", "results": []}

    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="generic-plan-advice", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    with patch.object(FinnResponsesReadExecutor, "__call__", captured):
        asyncio.run(front.run(
            message=message, instructions="Answer from saved facts.",
            conversation_context={}, verified_asset=None,
        ))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert len(calls) == 1
    assert calls[0].inputs["asset"] == asset
    if quote:
        assert calls[0].inputs["quote_currency"] == quote
    assert {"read_active_setup", "read_linked_strategy", "read_asset_scores",
            "read_market_snapshot"}.issubset(calls[0].read_tools)
    assert calls[0].read_tools == FinnResponsesToolCatalog().read_tools['get_active_plan_and_strategy']
    assert calls[0].personal_context_reads == ()


def test_personal_plan_read_has_bounded_time_for_seven_source_bundle():
    from backend.services.finn_v2_responses_loop import FinnResponsesLoop

    class FakeResponses:
        def __init__(self):
            self.responses = [
                SimpleNamespace(id="plan", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_active_plan_and_strategy", arguments='{"asset":"BTC"}'),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Ik heb je plan gelezen.", output=[]),
            ]

        async def create(self, **_kwargs):
            return self.responses.pop(0)

    async def slow_plan_read(_call):
        await asyncio.sleep(14.1)
        return {"status": "completed", "results": []}

    result = asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=FakeResponses()), executor=slow_plan_read,
        tool_timeout_seconds=14.0,
    ).run(message="Hoe kan ik mijn BTC-setup verbeteren?", instructions="Use the plan read.",
          personal_context_reads=("read_profile",), model_led_coach=True, read_only_turn=True,
          required_read_tool_name="get_active_plan_and_strategy"))
    assert result.answer_kind == "free_text"
    assert result.tool_trace[0]["status"] == "completed"


def test_supplemental_personal_sources_do_not_broaden_primary_portfolio():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")
    seen = []

    async def execute_tool(*, run_id, user_id, tool_name, selector, timeout_seconds, **_kwargs):
        seen.append((run_id, user_id, tool_name, selector, timeout_seconds))
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={}, entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    call = replace(
        FinnResponsesToolCatalog().validate("get_portfolio_and_exposure", {"asset": "BTC"}),
        read_tools=("read_portfolio", "read_profile"),
        primary_read_tools=("read_portfolio",),
        personal_context_reads=("read_portfolio", "read_profile"),
    )
    asyncio.run(reader(call))
    assert seen == [
        ("run-7", 7, "read_portfolio", {"asset": "BTC"}, 6.0),
        ("run-7", 7, "read_profile", {}, 1.5),
    ]


def test_supplemental_context_preserves_primary_inventory_pair_filter():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")
    seen = []

    async def execute_tool(*, tool_name, selector, **_kwargs):
        seen.append((tool_name, selector))
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={}, entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    call = replace(
        FinnResponsesToolCatalog().validate("get_saved_setup_inventory", {"asset": "BTC"}),
        read_tools=("read_saved_setup_inventory", "read_profile"),
        primary_read_tools=("read_saved_setup_inventory",),
        personal_context_reads=("read_saved_setup_inventory", "read_profile"),
    )
    asyncio.run(reader(call))
    assert seen == [
        ("read_saved_setup_inventory", {"asset": "BTC"}),
        ("read_profile", {}),
    ]


def test_plan_advice_keeps_pair_on_plan_reads_but_uses_total_portfolio():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")
    reader.named_personal_asset = "BTC"
    reader.named_personal_pair = "BTC/USDT"
    seen = []

    async def execute_tool(*, user_id, tool_name, selector, **_kwargs):
        seen.append((user_id, tool_name, selector))
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={}, entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    call = replace(
        FinnResponsesToolCatalog().validate(
            "get_active_plan_and_strategy", {"asset": "BTC", "quote_currency": "USDT"},
        ),
        read_tools=("read_active_setup", "read_asset_scores", "read_profile",
                    "read_portfolio", "read_confirmed_lessons"),
        primary_read_tools=("read_active_setup", "read_asset_scores"),
        personal_context_reads=("read_profile", "read_portfolio", "read_confirmed_lessons"),
    )
    asyncio.run(reader(call))
    assert seen == [
        (7, "read_active_setup", {"asset": "BTC", "quote_currency": "USDT"}),
        (7, "read_asset_scores", {"asset": "BTC", "quote_currency": "USDT"}),
        (7, "read_profile", {}),
        (7, "read_portfolio", {}),
        (7, "read_confirmed_lessons", {"asset": "BTC", "pair": "BTC/USDT"}),
    ]


def test_supplemental_context_keeps_primary_closed_trade_dossier_intact():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")

    async def execute_tool(*, tool_name, **_kwargs):
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={"paper_fills": [{"order_id": 9}], "closed_trades": [{"review_id": 12}]}
            if tool_name == "read_review_history" else {},
            entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    call = replace(
        FinnResponsesToolCatalog().validate("get_closed_trade_review", {}),
        read_tools=("read_review_history", "read_portfolio", "read_profile"),
        primary_read_tools=("read_review_history", "read_portfolio"),
        personal_context_reads=("read_review_history", "read_profile"),
    )
    result = asyncio.run(reader(call))
    review = next(row for row in result["results"] if row["scope"] == "read_review_history")
    assert review["data"]["paper_fills"] == [{"order_id": 9}]
    assert review["data"]["closed_trades"] == [{"review_id": 12}]


def test_factual_verifier_uses_primary_scopes_with_personal_supplement():
    read = {"status": "completed", "primary_read_scopes": ["read_portfolio"], "results": [
        {"scope": "read_portfolio", "status": "completed", "data": {
            "read_at": "2026-12-03T10:00:00+00:00", "environment": "paper",
        }},
        {"scope": "read_profile", "status": "completed", "data": {"risk_style": "cautious"}},
    ]}
    result = FinnResponsesResult(
        text=render_portfolio_read_time(read), response_id="portfolio-with-context",
        answer_kind="factual_source", tool_trace=({
            "name": "get_portfolio_and_exposure", "status": "completed",
            "arguments": {"environment": "paper"}, "result": read,
        },),
    )
    checked = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message="Wanneer is mijn Paper-portefeuille gelezen?", result=result, locale="nl",
    ))
    assert checked.status == "completed"
    assert checked.reason == "factual_source_verified"
    without_primary = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message="Wanneer is mijn Paper-portefeuille gelezen?",
        result=replace(result, tool_trace=({
            **result.tool_trace[0], "result": {key: value for key, value in read.items()
                                               if key != "primary_read_scopes"},
        },)), locale="nl",
    ))
    assert without_primary.reason == "factual_source_mismatch"


def test_only_confirmed_lesson_for_exact_asset_market_is_recalled():
    row = {"data": {"closed_trades": [
        {"symbol": "BTC/EUR", "confirmed_lesson": {
            "lesson_text": "Wacht op de sluiting.", "confirmed_at": "2026-12-01T10:00:00+00:00",
            "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
        }},
        {"symbol": "BTC/USDT", "confirmed_lesson": {
            "lesson_text": "Controleer mijn risico.", "confirmed_at": "2026-12-02T10:00:00+00:00",
            "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
        }},
    ]}}
    answer = _confirmed_asset_lesson(row, asset="BTC", pair="BTC/USDT",
                                     user_time_zone="Europe/Amsterdam")
    assert "Controleer mijn risico" in answer
    assert "Wacht op de sluiting" not in answer
    assert _confirmed_asset_lesson(row, asset="BTC", pair="BTC/GBP",
                                   user_time_zone="Europe/Amsterdam") is None
    assert _confirmed_asset_lesson(row, asset="BTC", pair=None,
                                   user_time_zone="Europe/Amsterdam") is None
    row["data"]["closed_trades"][1]["confirmed_lesson"].pop("source")
    assert _confirmed_asset_lesson(row, asset="BTC", pair="BTC/USDT",
                                   user_time_zone="Europe/Amsterdam") is None


def test_durable_lesson_row_can_be_used_after_recent_review_window():
    row = {"data": {"selection": "latest_active_confirmed_lessons_all_time", "lessons": [
        {"symbol": "BTC/USDT", "confirmed_lesson": {
            "lesson_text": "Wacht op de sluiting.",
            "confirmed_at": "2026-09-02T10:00:00+00:00",
            "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
        }},
    ]}}
    assert "Wacht op de sluiting" in _confirmed_asset_lesson(
        row, asset="BTC", pair="BTC/USDT", user_time_zone="Europe/Amsterdam",
    )
    assert _confirmed_asset_lesson(
        row, asset="BTC", pair="BTC/EUR", user_time_zone="Europe/Amsterdam",
    ) is None


def test_stock_lesson_can_use_catalog_quote_without_saved_pair():
    row = {"data": {"closed_trades": [{"symbol": "AAPL", "confirmed_lesson": {
        "lesson_text": "Volg mijn exitplan.", "confirmed_at": "2026-12-02T10:00:00+00:00",
        "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
    }}]}}
    assert "Volg mijn exitplan" in _confirmed_asset_lesson(
        row, asset="AAPL", pair="AAPL/USD", user_time_zone="Europe/Amsterdam",
    )


@pytest.mark.parametrize("message,expected_quote", [
    ("Wat kan ik nu concreet controleren in mijn opgeslagen SPY-plan? Lees alleen.", "USD"),
    ("Ik bedoel niet SPY/USD. Wat kan ik nu in mijn SPY-plan controleren? Lees alleen.", None),
])
def test_native_etf_reads_preserve_main_queries_and_report_unsupported_sources(
    message, expected_quote,
):
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
    class FakeResponses:
        def __init__(self):
            self.responses = [
                SimpleNamespace(id="first", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_active_plan_and_strategy",
                                    arguments='{"asset":"SPY"}'),
                ]),
                SimpleNamespace(id="second", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c2",
                                    name="get_active_plan_and_strategy",
                                    arguments='{"asset":"SPY","quote_currency":"USDT"}'),
                ]),
                SimpleNamespace(id="third", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c3",
                                    name="get_current_asset_scores",
                                    arguments='{"asset":"SPY","quote_currency":"EUR"}'),
                ]),
                SimpleNamespace(id="answer", status="completed",
                                output_text="Ik controleer je SPY-plan.", output=[]),
            ]

        async def create(self, **_kwargs):
            return self.responses.pop(0)

    calls = []
    unsupported = []

    async def captured(_self, call):
        calls.append(call)
        # Exercise the actual hard READ guards. A wrong Main-selected query
        # gets unavailable source facts, never a hidden conversion into USD.
        service = object.__new__(FinnV2ToolExecutionService)
        try:
            if call.name == "get_active_plan_and_strategy":
                service._verify_setup_pair({"id": 17, "symbol": "SPY", "market_id": None,
                                            "quote_currency": "USD"}, call.inputs)
            else:
                await service._resolve_read_market_scope(
                    user_id=7, asset="SPY", selector=call.inputs,
                    run=SimpleNamespace(workspace_hints_json={}, client_context_json={}), shared_state={})
        except LookupError as exc:
            unsupported.append((call.inputs.get("quote_currency"), str(exc)))
            return {"status": "unavailable", "reason": str(exc), "results": [
                {"scope": scope, "status": "unavailable", "data": None, "reason": str(exc)}
                for scope in call.read_tools]}
        return {"status": "completed", "results": [
            {"scope": scope, "status": "completed", "data": {
                "symbol": "SPY", "quote_currency": "USD",
                **({"setup_id": 17, "name": "Rustig SPY Plan"}
                   if scope == "read_active_setup" else {}),
            }} for scope in call.read_tools
        ]}

    fake = FakeResponses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id="spy-quote-rebind", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    with patch.object(FinnResponsesReadExecutor, "__call__", captured):
        outcome = asyncio.run(front.run(
            message=message,
            instructions="Answer from the reads.", conversation_context={},
            verified_asset=None,
        ))
    assert not fake.responses
    assert len(calls) == 3
    assert all(call.inputs.get("asset") == "SPY" for call in calls)
    assert [call.inputs.get("quote_currency") for call in calls] == [None, "USDT", "EUR"]
    assert unsupported == [("USDT", "setup_pair_conflict"), ("EUR", "market_quote_not_supported")]
    assert [item["status"] for item in outcome.response.tool_trace] == ["completed", "unavailable", "unavailable"]
    assert outcome.response.text == "Ik controleer je SPY-plan."
    assert outcome.model_owned_read_admission is not None


def test_base_only_crypto_review_uses_historical_order_pair_not_current_bot_setup():
    row = {"data": {"closed_trades": [{"symbol": "BTC", "bot_id": 9,
        "trading_pair": "BTC/USDT",
        "confirmed_lesson": {
            "lesson_text": "Wacht op de sluiting.",
            "confirmed_at": "2026-12-02T10:00:00+00:00",
            "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
        }}]}}
    setups = [
        {"symbol": "BTC", "pair": "BTC/EUR", "linked_bots": [{"bot_id": 8}]},
        {"symbol": "BTC", "pair": "BTC/USDT", "linked_bots": [{"bot_id": 9}]},
    ]
    assert "Wacht op de sluiting" in _confirmed_asset_lesson(
        row, asset="BTC", pair="BTC/USDT", user_time_zone="Europe/Amsterdam",
        setups=setups,
    )
    assert _confirmed_asset_lesson(
        row, asset="BTC", pair="BTC/EUR", user_time_zone="Europe/Amsterdam",
        setups=setups,
    ) is None
    setups[0]["linked_bots"] = [{"bot_id": 9}]
    assert "Wacht op de sluiting" in _confirmed_asset_lesson(
        row, asset="BTC", pair="BTC/USDT", user_time_zone="Europe/Amsterdam",
        setups=setups,
    )
    row["data"]["closed_trades"][0].pop("trading_pair")
    assert _confirmed_asset_lesson(
        row, asset="BTC", pair="BTC/USDT", user_time_zone="Europe/Amsterdam",
        setups=setups,
    ) is None


def test_personal_context_tool_is_read_only_and_unfiltered():
    catalog = FinnResponsesToolCatalog()
    call = catalog.validate("get_personal_coaching_context", {})
    assert call.operation_id is None
    assert call.inputs == {}
    assert call.read_tools == (
        "read_profile", "read_portfolio", "read_saved_setup_inventory",
        "read_watchlist", "read_confirmed_lessons",
    )
    assert call.read_tools == catalog.read_tools["get_personal_asset_outlook"]
    with pytest.raises(FinnResponsesToolError):
        catalog.validate("get_personal_coaching_context", {"user_id": 9})
    with pytest.raises(FinnResponsesToolError):
        catalog.validate("get_personal_coaching_context", {"asset": "BTC"})


def test_personal_context_reads_each_source_for_exact_owner_and_run():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")

    async def execute_tool(*, run_id, user_id, tool_name, selector, timeout_seconds, **_kwargs):
        assert (run_id, user_id, selector) == ("run-7", 7, {})
        assert timeout_seconds == 3.0
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={"lessons": []} if tool_name == "read_confirmed_lessons" else {},
            entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    result = asyncio.run(reader(FinnResponsesToolCatalog().validate(
        "get_personal_coaching_context", {},
    )))
    assert [row["scope"] for row in result["results"]] == list(
        FinnResponsesToolCatalog().read_tools["get_personal_coaching_context"]
    )
    assert "confirmed_lesson" in result["evidence_boundary"]
    assert "independently proven behavior pattern" in result["evidence_boundary"]


def test_named_asset_filters_only_confirmed_lessons_with_server_selected_asset():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")
    reader.named_personal_asset = "BTC"
    reader.named_personal_pair = "BTC/USDT"
    seen = []

    async def execute_tool(*, user_id, tool_name, selector, **_kwargs):
        seen.append((user_id, tool_name, selector))
        return ToolExecutionResult(
            tool_name=tool_name, status="completed", success=True,
            result={"lessons": []} if tool_name == "read_confirmed_lessons" else {},
            entity_type=tool_name,
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    asyncio.run(reader(FinnResponsesToolCatalog().validate(
        "get_personal_coaching_context", {},
    )))
    assert seen[-1] == (7, "read_confirmed_lessons", {"asset": "BTC", "pair": "BTC/USDT"})
    assert all(selector == {} for _, tool, selector in seen if tool != "read_confirmed_lessons")


def test_personal_context_exposes_only_confirmed_bounded_lessons():
    raw = {"closed_trade_status": "ready", "closed_trades": [
        {"review_id": 1, "symbol": "BTC/USDT", "confirmed_lesson": None,
         "plan_source_evidence": {"private": "unrelated"}},
        {"review_id": 2, "symbol": "AAPL", "environment": "paper",
         "exit_at": "2026-12-01T10:00:00+00:00", "confirmed_lesson": {
             "lesson_text": "Respecteer\n de stop.\x00",
             "confirmed_at": "2026-12-02T10:00:00+00:00",
             "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
         }},
    ], "latest_bot_decisions": [{"private": "not a lesson"}]}
    projected = FinnResponsesReadExecutor._personal_lesson_projection(raw)
    assert projected["confirmed_lesson_count"] == 1
    assert projected["closed_trades"][0]["review_id"] == 2
    assert projected["closed_trades"][0]["confirmed_lesson"]["lesson_text"] == "Respecteer  de stop."
    assert "latest_bot_decisions" not in projected
    assert "plan_source_evidence" not in str(projected)


def test_absent_lesson_is_only_absent_from_recent_review_sample():
    raw = {
        "closed_trade_coverage": {"trades": 6},
        "closed_trades": [
            {"review_id": index, "confirmed_lesson": None} for index in range(5)
        ],
    }
    projected = FinnResponsesReadExecutor._personal_lesson_projection(raw)
    assert projected["confirmed_lesson_count"] == 0
    assert projected["reviews_inspected"] == 5
    assert projected["review_window_days"] == 30
    assert projected["more_trades_in_window"] is True


def test_one_unavailable_memory_source_keeps_other_owner_reads():
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-7")
    seen = []

    async def execute_tool(*, user_id, tool_name, **_kwargs):
        assert user_id == 7
        seen.append(tool_name)
        return ToolExecutionResult(
            tool_name=tool_name, status="completed" if tool_name != "read_confirmed_lessons" else "failed",
            success=tool_name != "read_confirmed_lessons", result={}, entity_type=tool_name,
            error_codes=[] if tool_name != "read_confirmed_lessons" else ["tool_timeout"],
        )

    reader.reads.execute_tool = AsyncMock(side_effect=execute_tool)
    result = asyncio.run(reader(FinnResponsesToolCatalog().validate(
        "get_personal_coaching_context", {},
    )))
    assert len(seen) == 5
    assert result["status"] == "partial"
    assert result["results"][0]["status"] == "completed"
    assert result["results"][-1]["reason"] == "tool_timeout"


@pytest.mark.parametrize("message,expected_asset,intended_pair,source_pair", [
    ("Wat weet je al van mij als trader?", None, None, None),
    ("Wat kan ik vandaag het beste doen?", None, None, None),
    ("Wat heb je uit mijn BTC-trades geleerd?", "BTC", None, None),
    ("Wat heb je uit mijn BTC/USDT-trades geleerd?", "BTC", "BTC/USDT", "BTC/USDT"),
    ("Wat heb je uit mijn BTC/USDT-trades geleerd, niet BTC/EUR?", "BTC", "BTC/USDT", "BTC/USDT"),
    ("Wat heb je uit mijn BTC/USDT-trades geleerd? BTC/EUR bedoel ik niet.", "BTC", "BTC/USDT", None),
])
def test_native_main_chooses_personal_memory_and_source_filters_remain_scoped(message, expected_asset, intended_pair, source_pair):
    class FakeResponses:
        def __init__(self):
            self.requests = []
            self.responses = [
                SimpleNamespace(id="read", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="c1",
                                    name="get_personal_coaching_context", arguments=json.dumps({})),
                ]),
                SimpleNamespace(id="answer", status="completed", output_text="Je profiel noemt DCA.", output=[]),
            ]

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            return self.responses.pop(0)

    fake = FakeResponses()
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="personal-context-run", model_led_coach=True,
    )
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True))
    calls = []

    async def read(call):
        calls.append(call)
        return {"status": "completed", "results": [
            {"scope": scope, "status": "completed", "data": {}}
            for scope in call.read_tools
        ]}

    # Match the existing real adapter's explicit source-scope properties.
    read.named_personal_asset = None
    read.named_personal_pair = None
    front.reads = read
    result = asyncio.run(front.run(
        message=message, instructions=front._model_led_instructions("nl"),
        conversation_context={}, verified_asset=None,
    ))
    assert fake.requests[0]["tool_choice"] == "auto"
    assert [call.name for call in calls] == ["get_personal_coaching_context"]
    assert read.named_personal_asset == expected_asset
    assert read.named_personal_pair == source_pair
    # A conservative ambiguity is not permission to force the excluded pair.
    # Main still receives the complete original request, including negation.
    if intended_pair:
        assert intended_pair in message
        assert source_pair in {None, intended_pair}
    assert message in str(fake.requests[0]["input"])
    assert result.response.tool_trace[0]["result"]["results"][0]["scope"] == "read_profile"
    # The fake profile is empty: Main's DCA claim remains a quality negative,
    # even though its selected owner read and raw answer are transported.
    assert result.response.text == "Je profiel noemt DCA."
    assert result.model_owned_read_admission.quality_outcome == "unknown"


@pytest.mark.parametrize("asset", ["AAPL", "SPY"])
def test_legacy_stock_setup_read_projects_catalog_usd_only(asset):
    from backend.services.finn_v2_tool_adapters.setup_market_identity import setup_quote_currency
    raw = {"id": 485, "name": "Saved plan", "symbol": asset,
           "market_id": None, "quote_currency": None}
    assert setup_quote_currency(raw) == "USD"  # Price denomination, not a saved trade pair.
    inventory = asyncio.run(SetupInventoryToolAdapter().execute(setups=[raw], asset_filter=asset))
    active = asyncio.run(SetupToolAdapter().execute(setup=raw, setups=[raw], resolution_source="owner"))
    for row in (inventory["data"].setups[0], active["data"], active["data"].setups[0]):
        value = row if isinstance(row, dict) else row.dict()
        assert value["symbol"] == asset and value["name"] == "Saved plan"
        assert value["quote_currency"] is None
        assert value["pair"] is None and value["pair_identity"] == "unknown"
        assert value["market_id"] is None
    raw["quote_currency"] = "EUR"
    wrong = asyncio.run(SetupInventoryToolAdapter().execute(setups=[raw], asset_filter=asset))
    assert wrong["data"].setups[0]["pair"] is None
    assert wrong["data"].setups[0]["quote_currency"] is None
    raw.update(symbol="BTC", quote_currency=None)
    crypto = asyncio.run(SetupInventoryToolAdapter().execute(setups=[raw], asset_filter="BTC"))
    assert crypto["data"].setups[0]["pair"] is None


def test_missing_spy_plan_answers_from_verified_profile_and_paper_without_provider():
    # Legacy verifier-rejection repair-controller coverage, not native coaching.
    question = ("Wat past bij mijn handelsstijl als ik nu mijn SPY/USD-plan en "
                "mijn totale Paper-portefeuille bekijk? Lees alleen; verander niets.")
    rows = [
        {"scope": "read_active_asset", "status": "completed", "data": {
            "symbol": "SPY", "asset_class": "etf", "quote_currency": "USD",
            "market_id": None, "pair": None}},
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "asset_filter": "SPY", "timeframe_filter": None, "complete": True, "setups": []}},
        {"scope": "read_portfolio", "status": "completed", "asset": None, "data": {
            "valuation_status": "available", "covered_scopes": ["paper_bot_portfolio_valuation"],
            "global": {"currency": "EUR", "cash_balance": 10000,
                       "invested_value": 0, "current_position_value": 0},
            "bots": [{"symbol": "BTC", "is_live": False}]}},
        {"scope": "read_profile", "status": "completed", "data": {
            "has_profile": True, "trader_profile": {
                "trader_types": ["swing_trader"], "risk_profiles": ["balanced"]}}},
    ]
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
                                   run_id="missing-spy-plan", model_led_coach=True)
    front.reads = AsyncMock(return_value={"status": "completed", "results": rows})
    provider = AsyncMock()
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider):
        result = asyncio.run(front.run(force_read_repair=True, message=question, instructions="",
                                       conversation_context={}, verified_asset=None))
    provider.assert_not_awaited()
    assert result.response.answer_kind == "portfolio_plan_absent"
    assert "geen opgeslagen setup" in result.response.text
    assert "Paper-botportefeuille als geheel" in result.response.text
    assert "normaal" in result.response.text
    verified = asyncio.run(FinnResponsesAnswerVerifier().verify(
        message=question, result=result.response, locale="nl"))
    assert verified.status == "completed", verified
    rows[1]["data"]["complete"] = False
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider):
        incomplete = asyncio.run(front.run(force_read_repair=True, message=question, instructions="",
                                           conversation_context={}, verified_asset=None))
    assert incomplete.response.answer_kind == "portfolio_plan_inventory_unavailable"
    rows[1]["data"].update(complete=True, setups=[{
        "setup_id": 9, "name": "Unexpected quote", "symbol": "SPY",
        "quote_currency": "EUR", "pair": "SPY/EUR", "market_id": None,
    }])
    with patch("backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run", provider):
        malformed = asyncio.run(front.run(force_read_repair=True, message=question, instructions="",
                                          conversation_context={}, verified_asset=None))
    assert malformed.response.answer_kind == "portfolio_plan_inventory_unavailable"


@pytest.mark.parametrize("asset", ["AAPL", "SPY"])
def test_selected_securities_setup_accepts_typed_score_and_quote_without_market_pair(asset):
    selected = 485
    evidence = (
        {"scope": "read_active_setup", "status": "completed", "data": {
            "setup_id": selected, "name": "Saved plan", "symbol": asset,
            "market_id": None, "quote_currency": "USD", "pair": f"{asset}/USD"}},
        {"scope": "read_active_asset", "status": "completed", "data": {
            "symbol": asset, "market_id": None, "quote_currency": "USD", "pair": None}},
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": {
            "setups": [{"setup_id": selected, "name": "Saved plan", "symbol": asset,
                        "market_id": None, "quote_currency": "USD", "pair": f"{asset}/USD"}]}},
        {"scope": "read_asset_scores", "status": "completed", "data": {
            "symbol": asset, "market_id": None, "quote_currency": "USD", "pair": None}},
        {"scope": "read_market_snapshot", "status": "completed", "data": {
            "symbol": asset, "market_id": None, "quote_currency": "USD", "pair": None}},
    )
    question = f"Wat zegt mijn {asset}/USD-plan met score en koers?"
    assert _selected_setup_sources_match(evidence, asset, question, ("score", "quote"), selected)
    wrong = (*evidence[:-1], {**evidence[-1], "data": {
        **evidence[-1]["data"], "quote_currency": "EUR"}})
    assert not _selected_setup_sources_match(wrong, asset, question, ("score", "quote"), selected)


@pytest.mark.parametrize('workspace_hints', [{}, {'page':'/portfolio','symbol':'ETH','environment':'live'}])
def test_exact_paper_account_coaching_question_keeps_the_shared_account_bundle(workspace_hints):
    question=('Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? '
              'Houd rekening met wat ik belangrijk vind. Lees alleen.')
    facts=FinnV2RequestPreprocessorService().preprocess(message=question)
    assert facts.action_polarity=='evaluate' and not facts.financial_execution_intent
    front=FinnResponsesFrontDoor(client=object(),session=object(),user_id=7,
        run_id='paper-account-coach-scope',model_led_coach=True)
    loop_run=AsyncMock(return_value=FinnResponsesResult(text='Voorbeeldantwoord',response_id='account-read',
        tool_trace=(),answer_kind='free_text',model_led_coach=True))
    with patch('backend.services.finn_v2_responses_front_door.FinnResponsesLoop.run',loop_run):
        asyncio.run(front.run(message=question,instructions='',conversation_context={},
            verified_asset=workspace_hints.get('symbol'),workspace_hints=workspace_hints,previous_response=None))
    assert loop_run.await_args.kwargs['native_read_turn'] is True
    assert loop_run.await_args.kwargs.get('required_read_tool_name') is None
    assert {'read_profile','read_portfolio','read_saved_setup_inventory'} <= set(
        FinnResponsesToolCatalog().read_tools['get_personal_coaching_context'])
