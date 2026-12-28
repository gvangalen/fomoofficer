"""A catalog stock alias can bind one owner plan without a model target."""

import asyncio
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_verified_setup_reference import verified_selected_setup
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


FIXTURE = Path(__file__).parent / "fixtures" / "cfo_stock_current_decision_read_context.json"


def stock_case():
    fixture = json.loads(FIXTURE.read_text())
    contract = deepcopy(fixture["turn_contract"])
    contract["targets"] = []  # The public provider turn supplied no model target.
    return fixture["question"], tuple(fixture["tool_trace"]), contract


def completed_first_answer(question, trace, contract):
    draft = SimpleNamespace(text="Welk plan bedoel je?", tool_trace=trace,
                            turn_contract=contract, uses_previous_response=False,
                            answer_kind="free_text", model_led_coach=True)
    answer = _minimal_read_answer(message=question,
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None,
                                 previous_response=None, response=draft), owner_user_id=7,
        conversation_id="stock-current-public", user_time_zone="Europe/Amsterdam")
    return answer, draft


def test_targetless_stock_answer_keeps_its_one_owner_plan_and_saved_subject():
    question, trace, contract = stock_case()
    answer, draft = completed_first_answer(question, trace, contract)
    assert answer.status == "completed", (answer.reason, answer.text)
    assert all(value in answer.text for value in ("AAPL/USD", "90–100", "score is 50"))
    view = {"owner_user_id": 7, "terminal_status": answer.status,
            "terminal_kind": draft.answer_kind, "user_message": question,
            "answer": answer.text, "tool_trace": trace, "turn_contract": contract}
    assert verified_selected_setup(view) == (16454, "Quality AAPL USD Rustig plan")


@pytest.mark.parametrize("change", ["second_same_asset", "incomplete_inventory", "wrong_parent_name"])
def test_targetless_stock_refuses_unproved_owner_uniqueness(change):
    question, trace, contract = stock_case()
    trace = deepcopy(trace)
    rows = [row for call in trace for row in call["result"]["results"]]
    inventories = [row["data"] for row in rows if row["scope"] == "read_saved_setup_inventory"
                   and row["status"] == "completed"]
    if change == "second_same_asset":
        for inventory in inventories:
            if inventory["asset_filter"] not in (None, "AAPL"):
                continue
            extra = dict(next(item for item in inventory["setups"] if item["symbol"] == "AAPL"),
                         setup_id=999, name="Andere AAPL setup", linked_bots=[], linked_strategies=[])
            inventory["setups"].append(extra)
            inventory["setup_count"] += 1
    elif change == "incomplete_inventory":
        for inventory in inventories:
            inventory["complete"] = False
    else:
        for inventory in inventories:
            for item in inventory["setups"]:
                if item["symbol"] == "AAPL":
                    item["name"] = "Ander plan"
    evidence = tuple(rows)
    assert ordinary_coach_recovery_subject(question, contract, evidence,
                                           tool_trace=trace) is None


@pytest.mark.parametrize("route", ["legacy", "native"])
@pytest.mark.parametrize("question,tool_name", [
    ("En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.",
     "get_current_asset_scores"),
    ("Waarom gebruikt deze bot juist die scoreband? Lees alleen.",
     "get_active_plan_and_strategy"),
])
def test_immediate_completed_stock_subject_rereads_aapl_despite_eth_page(
        question, tool_name, route, monkeypatch):
    import backend.services.finn_v2_responses_front_door as front_module

    first_question, first_trace, first_contract = stock_case()
    first, _ = completed_first_answer(first_question, first_trace, first_contract)
    assert first.status == "completed"
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    rows = [row for call in first_trace for row in call["result"]["results"]
            if row["status"] == "completed"]
    setup = next(row["data"] for row in rows if row["scope"] == "read_active_setup")
    projections = {row["scope"]: row["data"] for row in rows}
    projections["read_active_asset"] = {key: setup[key] for key in
                                         ("symbol", "pair", "quote_currency", "market_id")}
    calls = []

    async def execute_tool(**kwargs):
        calls.append(kwargs)
        scope = kwargs["tool_name"]
        return SimpleNamespace(result=deepcopy(projections.get(scope, {})), success=True,
            as_of=None, selector=kwargs["selector"], availability="available",
            freshness_status="fresh", source="public_owner_fixture",
            asset=None if scope in {"read_portfolio", "read_saved_setup_inventory", "read_profile"}
                  else "AAPL", error_codes=[])

    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="stock-follow")
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset = "AAPL"
    executor.named_personal_pair = "AAPL/USD"
    prior = {"owner_user_id": 7, "conversation_id": "stock-follow",
             "terminal_status": "completed", "terminal_kind": "factual_source",
             "read_focus_is_immediate": True,
             "verified_setup_subject": {"owner_id": 7, "setup_id": 16454,
                 "name": "Quality AAPL USD Rustig plan", "symbol": "AAPL", "pair": "AAPL/USD"},
             "turn_contract": first_contract, "answer": first.text,
             "tool_trace": first_trace}
    fake = FakeResponses(
        response("read", calls=(tool_call("read", tool_name,
                                          {"asset": "ETH", "quote_currency": "EUR"}),)),
        response("answer", text="Ik controleer de bron."))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="stock-follow", model_led_coach=True)
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
                                            requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=question, instructions=front._model_led_instructions("nl"),
                                   conversation_context={}, verified_asset=None, previous_response=prior,
                                   force_read_repair=route == "legacy",
                                   workspace_hints={"page": "/asset", "symbol": "ETH",
                                                    "quote_currency": "EUR"}))
    if route == "native":
        assert result.model_owned_read_admission is not None
        assert result.proposal_analysis is None
        assert result.response.text == "Ik controleer de bron."
        assert any(call["selector"].get("asset") == "ETH" for call in calls)
        assert not any(call["selector"].get("setup_id") == 16454 for call in calls)
        return  # Wrong Main subject is a Step 2 quality negative, not page authority.
    selected = [call for call in calls if call["tool_name"] in
                {"read_active_setup", "read_asset_scores", "read_linked_bot"}]
    assert selected and all(call["selector"].get("setup_id") == 16454
                            and call["selector"].get("asset") == "AAPL" for call in selected)
    answer = _minimal_read_answer(message=question,
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None,
                                 previous_response=prior, response=result.response),
        owner_user_id=7, conversation_id="stock-follow", user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "AAPL/USD" in answer.text and "ETH/EUR" not in answer.text
