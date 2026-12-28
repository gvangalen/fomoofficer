"""A zero-position sibling cannot hide the one currently held Paper parent."""

import asyncio
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target
from backend.tests.test_cfo_plan_source_resolution import sibling, sources
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


QUESTION = ("Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. "
            "Wat zou jij in mijn situatie doen?")


def owner_reads(*, asset="BTC", quote="EUR", market=2, change=None):
    rows = sources(asset, quote, market)
    sibling(rows, "USDT" if quote == "EUR" else "EUR", 3 if quote == "EUR" else 2)
    inventory = next(row["data"] for row in rows if row["scope"] == "read_saved_setup_inventory")
    inventory.update(asset_filter=asset, quote_currency_filter=None)
    portfolio = next(row["data"] for row in rows if row["scope"] == "read_portfolio")
    held, zero = portfolio["bots"]
    if change == "two_held":
        zero["position_qty"] = 0.1
    elif change == "unknown_zero":
        zero["position_qty"] = None
    elif change == "incomplete":
        inventory["complete"] = False
    elif change == "duplicate_actor":
        zero["bot_id"] = held["bot_id"]
    elif change == "other_asset_duplicate":
        portfolio["bots"].append(dict(held, symbol="ETH", bot_id=held["bot_id"],
                                      position_qty=0))
    elif change == "duplicate_child":
        inventory["setups"][1]["linked_bots"][0]["bot_id"] = held["bot_id"]
    elif change == "wrong_parent":
        held["setup_id"] = 999
    elif change == "wrong_quote":
        held["price_quote_currency"] = "USDT"
    elif change == "wrong_market":
        held["market_id"] = 3
    elif change == "live_held":
        held["is_live"] = True
    elif change == "unknown_mode":
        zero["is_live"] = None
    elif change == "unknown_held_mode":
        held["is_live"] = None
    elif change == "nonfinite_zero":
        zero["position_qty"] = float("nan")
    elif change == "negative_zero":
        zero["position_qty"] = -0.1
    elif change == "missing_qty":
        held.pop("position_qty")
    elif change == "incomplete_portfolio":
        portfolio["covered_scopes"] = ["cash"]
    elif change == "missing_child":
        inventory["setups"][0]["linked_bots"] = []
    setup = next(row["data"] for row in rows if row["scope"] == "read_active_setup"
                 and row["data"]["setup_id"] == 9)
    projections = {row["scope"]: row["data"] for row in rows
                   if row["scope"] not in {"read_active_setup", "read_linked_strategy", "read_linked_bot"}}
    projections["read_active_asset"] = {key: setup[key] for key in
                                         ("symbol", "pair", "quote_currency", "market_id")}
    projections["read_market_snapshot"] = {**projections["read_active_asset"], "price": 80}
    for scope in ("read_active_setup", "read_linked_strategy", "read_linked_bot"):
        projections[scope] = next(row["data"] for row in rows if row["scope"] == scope
                                  and row["data"]["setup_id"] == 9)
    projections["read_bot_status"] = {"bot_id": 7, "setup_id": 9, "strategy_id": 11,
                                      "is_live": False, "mode": "manual", "operational_status": "paused"}
    projections["read_review_history"] = {"latest_bot_decisions": [
        {"bot_id": 7, "setup_id": 9, "strategy_id": 11, "action": "hold",
         "decision_at": "2026-12-20T19:00:00+00:00", "reason": "score below band"}]}
    return projections


def read_executor(projections, question):
    calls = []

    async def execute_tool(**kwargs):
        calls.append(kwargs)
        scope = kwargs["tool_name"]
        return SimpleNamespace(
            result=deepcopy(projections.get(scope, {})), success=True, as_of=None,
            selector=kwargs["selector"], availability="available", freshness_status="fresh",
            source="public_owner_fixture", asset=None if scope in {
                "read_portfolio", "read_saved_setup_inventory", "read_profile"} else "BTC",
            error_codes=[])

    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="unique-held-public")
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset = "BTC"
    executor.named_personal_pair = None
    executor.position_plan_request = {"asset": "BTC", "quote": None, "message": question}
    return executor, calls


NATIVE_PARENT_ANSWER = "De gekoppelde BTC/EUR-positie hoort bij setup 9; ik wijzig niets."
NATIVE_PARENT_QUESTION = "De koppeling is niet eenduidig. Welk opgeslagen plan bedoel je?"


def inventory_evidence(projections):
    return {"results": [
        {"scope": scope, "status": "completed", "data": deepcopy(projections[scope])}
        for scope in ("read_active_asset", "read_saved_setup_inventory", "read_portfolio")
    ]}


def frontdoor_result(projections, question=QUESTION, *, monkeypatch, select_parent=True):
    import backend.services.finn_v2_responses_front_door as front_module

    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    executor, calls = read_executor(projections, question)
    # Main, rather than a question-pattern prelude, chooses the owner inventory,
    # portfolio, and (only when selected) the explicit linked parent.
    replies = [
        response("inventory", calls=(tool_call("inventory", "get_saved_setup_inventory",
            {"asset": "BTC", "selection_scope": "collection"}),)),
        response("portfolio", calls=(tool_call("portfolio", "get_portfolio_and_exposure",
            {"asset": "BTC", "environment": "paper"}),)),
    ]
    if select_parent:
        replies.append(response("parent", calls=(tool_call("parent", "get_active_plan_and_strategy",
            {"asset": "BTC", "quote_currency": "EUR",
             "setup_name": projections["read_active_setup"]["name"],
             "strategy_name": projections["read_linked_strategy"]["name"]}),)))
    replies.append(response("answer", text=NATIVE_PARENT_ANSWER if select_parent else NATIVE_PARENT_QUESTION))
    fake = FakeResponses(*replies)
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
                                   user_id=7, run_id="unique-held-public", model_led_coach=True)
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
                                            requested_action_contract=AsyncMock(return_value=None))
    result = asyncio.run(front.run(message=question, instructions=front._model_led_instructions("nl"),
                                   conversation_context={}, verified_asset="BTC",
                                   workspace_hints={"page": "/bot", "symbol": "BTC",
                                                    "quote_currency": "USDT", "bot_id": 8}))
    return result, calls


@pytest.mark.parametrize("footer", ["", " Lees alleen."])
def test_native_main_selects_the_held_parent_without_a_server_prose_replacement(footer, monkeypatch):
    question = QUESTION + footer
    projections = owner_reads()
    parent = position_plan_inventory_target(question, inventory_evidence(projections), asset="BTC", quote="EUR")
    assert parent and parent["setup_id"] == 9
    result, calls = frontdoor_result(projections, question, monkeypatch=monkeypatch)
    assert result.model_owned_read_admission is not None
    assert [call["tool_name"] for call in calls[:2]] == [
        "read_saved_setup_inventory", "read_portfolio"]
    dependent = [call for call in calls if call["tool_name"] in {
        "read_active_setup", "read_linked_strategy", "read_asset_scores", "read_linked_bot"}]
    assert dependent and all(call["selector"].get("setup_name") == projections["read_active_setup"]["name"] and
                             call["selector"].get("quote_currency") == "EUR" for call in dependent)
    assert not any(call["selector"].get("setup_id") == 10 for call in dependent)
    assert all(call["user_id"] == 7 for call in calls)
    rows = [row for item in result.response.tool_trace for row in item["result"].get("results", [])]
    setup = next(row["data"] for row in rows if row["scope"] == "read_active_setup")
    score = next(row["data"] for row in rows if row["scope"] == "read_asset_scores")
    assert setup["setup_id"] == 9 and (setup["min_benchmark_score"], setup["max_benchmark_score"]) == (61, 75)
    assert score["benchmark_score"] == 50
    assert result.response.text == NATIVE_PARENT_ANSWER
    assert not any((item.get("result") or {}).get("position_plan_resolution")
                   for item in result.response.tool_trace)


def test_other_asset_paper_history_cannot_select_or_erase_the_held_parent(monkeypatch):
    projections = owner_reads()
    projections["read_review_history"]["paper_fills"] = [{
        "execution_id": 10303, "bot_id": 999, "symbol": "ETH",
        "executed_at": "2026-11-27T09:09:17+00:00", "filled_amount_eur": 10,
        "decision_id": None,
    }]
    result, calls = frontdoor_result(projections, monkeypatch=monkeypatch)
    parent = position_plan_inventory_target(QUESTION, inventory_evidence(projections), asset="BTC", quote="EUR")
    assert parent and parent["setup_id"] == 9
    assert not any(call["selector"].get("bot_id") == 999 for call in calls)
    assert result.response.text == NATIVE_PARENT_ANSWER
    assert "10303" not in result.response.text and "ETH" not in result.response.text


@pytest.mark.parametrize("change", ["two_held", "unknown_zero", "incomplete", "duplicate_actor",
                                     "other_asset_duplicate",
                                     "duplicate_child", "wrong_parent", "wrong_quote", "wrong_market",
                                     "live_held", "unknown_mode", "unknown_held_mode", "nonfinite_zero",
                                     "negative_zero", "missing_qty", "incomplete_portfolio", "missing_child"])
def test_ambiguous_or_incoherent_owner_graph_does_not_read_a_default_parent(change, monkeypatch):
    projections = owner_reads(change=change)
    # Keep every original bad graph as a relation-negative witness. Changing
    # publication does not turn an ambiguous actor/parent into verified facts.
    assert position_plan_inventory_target(QUESTION, inventory_evidence(projections),
                                          asset="BTC", quote="EUR") is None
    result, calls = frontdoor_result(projections, monkeypatch=monkeypatch, select_parent=False)
    assert not any(call["tool_name"] in {"read_active_setup", "read_linked_strategy",
                                               "read_asset_scores", "read_linked_bot"} for call in calls)
    assert result.response.text == NATIVE_PARENT_QUESTION
    assert result.model_owned_read_admission is not None
    assert not any((item.get("result") or {}).get("turn_request")
                   for item in result.response.tool_trace)


@pytest.mark.parametrize("suffix", [" Mijn bot heet Rustr.", " Gebruik mijn andere plan.",
                                    " Niet voor mijn BTC/USDT-bot.", " Koop nu 0,1 BTC."])
def test_unproven_named_excluded_or_action_subject_cannot_take_position_parent(suffix):
    from backend.services.finn_v2_bot_position_coach_answer import current_position_plan_request
    assert not current_position_plan_request(QUESTION + suffix)


def test_explicit_sibling_quote_cannot_borrow_the_other_quote_held_position():
    from backend.services.finn_v2_bot_position_coach_answer import position_plan_inventory_target

    projections = owner_reads()
    read = {"results": [{"scope": scope, "status": "completed", "data": projections[scope]}
                        for scope in ("read_active_asset", "read_saved_setup_inventory", "read_portfolio")]}
    question = "Hoe staat mijn BTC/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?"
    assert position_plan_inventory_target(question, read, asset="BTC", quote="USDT") is None
