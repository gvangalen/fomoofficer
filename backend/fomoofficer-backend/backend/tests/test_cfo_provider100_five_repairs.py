"""Public local producer and finalizer controls for five provider findings."""

import asyncio
import json
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest

from backend.services.finn_v2_coach_evidence_plan import coach_evidence_plan
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


CASES = json.loads((Path(__file__).parent / "fixtures" /
                    "cfo_provider100_five_public_reads.json").read_text())


def _checked_answer(question, trace, draft, *, topics=None):
    plan = coach_evidence_plan(question, named_asset_count=1, read_only=True)
    coach = dict(plan.__dict__) if plan is not None else None
    if coach is not None and topics is not None:
        coach["topics"] = topics
    contract = {"targets": [], "attempted_scopes": [row["scope"] for call in trace
                                               for row in call["result"]["results"]]}
    if coach is not None:
        contract["coach_evidence_plan"] = coach
    prepared = SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
        response=SimpleNamespace(text=draft, tool_trace=trace, turn_contract=contract,
                                 answer_kind="free_text", uses_previous_response=False))
    return _minimal_read_answer(message=question, prepared=prepared, owner_user_id=7,
                                conversation_id="public-five-repairs", user_time_zone="Europe/Amsterdam")


def _owner_executor(question, case, *, asset, quote, explicit, paper_mode=True):
    original = case["tool_trace"][0]["result"]["results"]
    projections = {row["scope"]: deepcopy(row["data"]) for row in original
                   if row["status"] == "completed"}
    # The archived mixed portfolio omits its aggregate environment although
    # these positive owner rows are Paper. Give the adapter a truthful typed
    # producer field; the missing-field negative below remains unresolved.
    if paper_mode:
        assert all(bot.get("is_live") is False for bot in projections["read_portfolio"]["bots"])
        projections["read_portfolio"]["environment"] = "paper"
    inventory = projections["read_saved_setup_inventory"]
    inventory["setups"] = [row for row in inventory["setups"]
                           if row.get("symbol") == asset and (not explicit or row.get("pair") == f"{asset}/{quote}")]
    inventory.update(asset_filter=asset, quote_currency_filter=quote if explicit else None,
                     timeframe_filter=None, setup_count=len(inventory["setups"]))
    calls = []

    async def execute_tool(**kwargs):
        calls.append(kwargs)
        scope = kwargs["tool_name"]
        return SimpleNamespace(result=deepcopy(projections.get(scope, {})),
            success=scope in projections, as_of=None, selector=kwargs["selector"],
            availability="available", freshness_status="fresh", source="public_owner_reads",
            asset=None if scope in {"read_portfolio", "read_saved_setup_inventory", "read_profile"} else asset,
            error_codes=[])

    executor = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="public-five-repairs")
    executor.reads = SimpleNamespace(execute_tool=execute_tool)
    executor.named_personal_asset = asset
    executor.named_personal_pair = f"{asset}/{quote}" if explicit else None
    executor.position_plan_request = {"asset": asset, "quote": quote if explicit else None,
                                      "message": question}
    return executor, calls


def test_current_btc_risk_with_incidental_fill_preserves_fresh_parent_and_current_advice():
    case = CASES["shared_owner_current_risk_incidental_fill"]
    answer = _checked_answer(case["question"], case["tool_trace"], case["answer"])
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "BTC/EUR" in answer.text and "90–100" in answer.text and "50" in answer.text
    assert "€8,00" in answer.text and "€10,00" in answer.text
    assert "Welke" not in answer.text
    assert "status: gepland voorstel" in answer.text
    assert "ontbreekt een stopniveau" in answer.text
    assert "externe stoporder actief" in answer.text
    assert "voorstel is uitgevoerd" not in answer.text


def test_current_risk_cannot_complete_on_incomplete_parent_or_historical_fill_request():
    case = CASES["shared_owner_current_risk_incidental_fill"]
    incomplete = deepcopy(case["tool_trace"])
    for call in incomplete:
        for row in call["result"]["results"]:
            if row["scope"] == "read_saved_setup_inventory" and row["status"] == "completed":
                row["data"]["complete"] = False
    result = _checked_answer(case["question"], incomplete, case["answer"])
    assert result.status != "completed" or "Wacht met bijkopen volgens dit plan" not in result.text
    historical = ("Wat gebeurde met de Paper-uitvoering van mijn BTC-bot gisteren, "
                  "en wat betekent dat voor mijn plan? Lees alleen.")
    result = _checked_answer(historical, case["tool_trace"],
        "De bot heeft gisteren precies volgens het huidige plan gekocht.")
    assert result.status != "completed" or "volgens het huidige plan gekocht" not in result.text


def test_current_eth_risk_binds_actual_owner_parent_before_typed_answer():
    case = CASES["shared_owner_same_bot_fill_current_choice"]
    executor, calls = _owner_executor(case["question"], case, asset="ETH", quote="EUR", explicit=False)
    selected = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {"asset": "ETH"})
    source = asyncio.run(executor(selected))
    assert source["position_plan_resolution"]["status"] == "resolved_current_parent"
    assert source["turn_request"]["target_ids"] == [24624]
    assert [call["tool_name"] for call in calls[:3]] == [
        "read_saved_setup_inventory", "read_portfolio", "read_active_asset"]
    assert all(call["selector"]["setup_id"] == 24624 for call in calls
               if call["tool_name"] in {"read_active_setup", "read_linked_strategy", "read_linked_bot"})
    trace = [{"name": "get_active_plan_and_strategy", "result": source}, case["tool_trace"][1]]
    answer = _checked_answer(case["question"], trace, case["answer"])
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "ETH/EUR" in answer.text and "90–100" in answer.text and "50" in answer.text
    assert "€8,00" in answer.text and "€10,00" in answer.text
    assert "Welke" not in answer.text
    assert "status: gepland voorstel" in answer.text
    assert "ontbreekt een stopniveau" in answer.text
    assert "externe stoporder actief" in answer.text
    assert "voorstel is uitgevoerd" not in answer.text


def test_current_risk_only_calls_saved_stop_missing_when_matching_strategy_says_none():
    case = CASES["shared_owner_current_risk_incidental_fill"]
    explicit_stop = deepcopy(case["tool_trace"])
    for call in explicit_stop:
        for row in call["result"]["results"]:
            if row["scope"] == "read_linked_strategy" and row["status"] == "completed":
                row["data"]["stop_loss"] = 7
    answer = _checked_answer(case["question"], explicit_stop, case["answer"])
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "ontbreekt een stopniveau" not in answer.text
    assert "geen automatische stopbescherming" in answer.text


def test_eth_risk_does_not_choose_parent_from_incomplete_owner_inventory():
    case = deepcopy(CASES["shared_owner_same_bot_fill_current_choice"])
    executor, calls = _owner_executor(case["question"], case, asset="ETH", quote="EUR", explicit=False)
    original = executor.reads.execute_tool

    async def incomplete(**kwargs):
        result = await original(**kwargs)
        if kwargs["tool_name"] == "read_saved_setup_inventory":
            result.result["complete"] = False
        return result

    executor.reads = SimpleNamespace(execute_tool=incomplete)
    source = asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_active_plan_and_strategy", {"asset": "ETH"})))
    assert source["position_plan_resolution"]["status"] == "unresolved"
    assert not [call for call in calls if call["tool_name"] in {
        "read_active_setup", "read_linked_strategy", "read_linked_bot"}]


def test_eth_risk_missing_portfolio_mode_cannot_certify_current_parent():
    case = CASES["shared_owner_same_bot_fill_current_choice"]
    executor, calls = _owner_executor(case["question"], case, asset="ETH", quote="EUR",
                                      explicit=False, paper_mode=False)
    source = asyncio.run(executor(FinnResponsesToolCatalog().validate(
        "get_active_plan_and_strategy", {"asset": "ETH"})))
    assert source["position_plan_resolution"]["status"] == "unresolved"
    assert not [call for call in calls if call["tool_name"] in {
        "read_active_setup", "read_linked_strategy", "read_linked_bot"}]


@pytest.mark.parametrize("route", ["legacy", "native_wrong_sibling"])
def test_eth_risk_frontdoor_binds_current_parent_despite_other_asset_page(monkeypatch, route):
    import backend.services.finn_v2_responses_front_door as front_module
    case = CASES["shared_owner_same_bot_fill_current_choice"]
    executor, calls = _owner_executor(case["question"], case, asset="ETH", quote="EUR", explicit=False)
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    fake = FakeResponses(response("read", calls=(tool_call("read", "get_active_plan_and_strategy", {
        "asset": "ETH", "setup_name": "Een andere eigen setup"}),)),
        response("answer", text=case["answer"]))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id="public-eth-risk", model_led_coach=True)
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    observed = asyncio.run(front.run(message=case["question"],
        instructions=front._model_led_instructions("nl"), conversation_context={},
        verified_asset="ETH", force_read_repair=route == "legacy",
        workspace_hints={"page": "/bot", "symbol": "BTC",
            "quote_currency": "EUR", "bot_id": 11500}))
    if route != "legacy":
        assert observed.model_owned_read_admission is not None
        assert observed.proposal_analysis is None
        assert observed.response.text == case["answer"]
        assert any(call["selector"].get("setup_name") == "Een andere eigen setup"
                   for call in calls)
        assert not any(call["selector"].get("bot_id") == 11500 for call in calls)
        # Main selected a sibling despite the question's ETH parent. This is
        # Step-2 quality evidence, not a server-certified current parent.
        return
    read = observed.response.tool_trace[0]["result"]
    assert read["position_plan_resolution"]["setup_id"] == 24624
    assert {target["setup_id"] for target in observed.response.turn_contract.get("targets") or []} <= {24624}
    assert not any(call["selector"].get("setup_name") == "Een andere eigen setup" for call in calls)
    assert all(call["selector"].get("setup_id") == 24624 for call in calls
               if call["tool_name"] in {"read_active_setup", "read_linked_strategy", "read_linked_bot"})
    answer = _minimal_read_answer(message=case["question"],
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
                                 response=observed.response), owner_user_id=7,
        conversation_id="public-eth-risk", user_time_zone="Europe/Amsterdam")
    assert answer.status == "completed", (answer.reason, answer.text)
    assert "ETH/EUR" in answer.text and "90–100" in answer.text and "50" in answer.text


def test_return_to_btc_pair_uses_position_owner_not_model_sibling_label():
    first = CASES["shared_owner_compound_asset_page_mismatch"]["0"]
    last = CASES["shared_owner_compound_asset_page_mismatch"]["2"]
    named_executor, named_calls = _owner_executor(
        last["question"], first, asset="BTC", quote="EUR", explicit=True)
    original_read = named_executor.reads.execute_tool

    async def honest_named_source(**kwargs):
        if (kwargs["tool_name"] == "read_active_setup"
                and kwargs["selector"].get("setup_name") == "Andere BTC/EUR setup zonder deze bot"):
            named_calls.append(kwargs)
            return SimpleNamespace(result={}, success=False, as_of=None,
                selector=kwargs["selector"], availability="unavailable",
                freshness_status="unknown", source="public_owner_reads",
                asset="BTC", error_codes=["setup_not_found"])
        return await original_read(**kwargs)

    named_executor.reads = SimpleNamespace(execute_tool=honest_named_source)
    selected = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {
        "asset": "BTC/EUR", "quote_currency": "EUR", "setup_name": "Andere BTC/EUR setup zonder deze bot"})
    named = asyncio.run(named_executor(selected))
    assert "position_plan_resolution" not in named
    assert any(call["tool_name"] == "read_active_setup"
               and call["selector"].get("setup_name") == "Andere BTC/EUR setup zonder deze bot"
               for call in named_calls)
    assert not any(call["selector"].get("setup_id") == 24617 for call in named_calls)
    assert not any(row["scope"] == "read_active_setup" and row["status"] == "completed"
                   for row in named["results"])

    # Main can leave the target unspecified. Only then may the complete
    # owner-position graph bind the single matching current parent.
    executor, calls = _owner_executor(last["question"], first, asset="BTC", quote="EUR", explicit=True)
    current = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {
        "asset": "BTC/EUR", "quote_currency": "EUR"})
    source = asyncio.run(executor(current))
    assert source["position_plan_resolution"]["status"] == "resolved_current_parent"
    assert source["turn_request"]["target_ids"] == [24617]
    assert all(call["selector"]["setup_id"] == 24617 for call in calls
               if call["tool_name"] in {"read_active_setup", "read_linked_strategy", "read_linked_bot"})
    assert all(call["selector"].get("setup_name") != "Andere BTC/EUR setup zonder deze bot"
               for call in calls)
    answer = _checked_answer(last["question"],
        [{"name": "get_active_plan_and_strategy", "result": source}],
        "Welke setup hoort bij je bot?")
    assert "Quality BTC EUR Dagkoop 27 nov" in answer.text
    assert "Andere BTC/EUR setup zonder deze bot" not in answer.text


@pytest.mark.parametrize("route", ["legacy", "native_wrong_sibling"])
def test_return_to_btc_pair_frontdoor_retains_current_owner_subject(monkeypatch, route):
    import backend.services.finn_v2_responses_front_door as front_module
    first = CASES["shared_owner_compound_asset_page_mismatch"]["0"]
    last = CASES["shared_owner_compound_asset_page_mismatch"]["2"]
    executor, calls = _owner_executor(last["question"], first, asset="BTC", quote="EUR", explicit=True)
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    fake = FakeResponses(response("read", calls=(tool_call("read", "get_active_plan_and_strategy", {
        "asset": "BTC/EUR", "quote_currency": "EUR",
        "setup_name": "Andere BTC/EUR setup zonder deze bot"}),)),
        response("answer", text="Welk plan hoort bij deze positie?"))
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=fake), session=object(),
        user_id=7, run_id="public-return-btc", model_led_coach=True)
    front.reads = executor
    front.relevance_guard = SimpleNamespace(is_relevant=AsyncMock(return_value=True),
        requested_action_contract=AsyncMock(return_value=None))
    observed = asyncio.run(front.run(message=last["question"],
        instructions=front._model_led_instructions("nl"), conversation_context={},
        verified_asset="BTC", force_read_repair=route == "legacy",
        workspace_hints={"page": "/bot", "symbol": "ETH",
            "quote_currency": "EUR", "bot_id": 11511}))
    if route != "legacy":
        assert observed.model_owned_read_admission is not None
        assert observed.proposal_analysis is None
        assert observed.response.text == "Welk plan hoort bij deze positie?"
        assert any(call["selector"].get("setup_name") ==
                   "Andere BTC/EUR setup zonder deze bot" for call in calls)
        assert not any(call["selector"].get("bot_id") == 11511 for call in calls)
        return
    read = observed.response.tool_trace[0]["result"]
    assert read["position_plan_resolution"]["setup_id"] == 24617
    assert {target["setup_id"] for target in observed.response.turn_contract.get("targets") or []} <= {24617}
    assert not any(call["selector"].get("setup_id") == 24618 for call in calls)
    answer = _minimal_read_answer(message=last["question"],
        prepared=SimpleNamespace(locale="nl", proposal_analysis=None, previous_response=None,
                                 response=observed.response), owner_user_id=7,
        conversation_id="public-return-btc", user_time_zone="Europe/Amsterdam")
    assert "Quality BTC EUR Dagkoop 27 nov" in answer.text
    assert "Andere BTC/EUR setup zonder deze bot" not in answer.text
