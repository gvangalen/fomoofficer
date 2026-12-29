import asyncio
from datetime import datetime, timezone
import json
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch

import pytest

from backend.schemas.finn_v2_evidence_schema import InventoryReadCoverage, InventoryReadFilters
from backend.schemas.finn_v2_schema import VerifiedResponse
from backend.services.finn_v2_plan_choices import offered_plans, resolve_plan_choice
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter

QUESTION = "Hoe staat mijn SOL/EUR-plan ervoor?"
ASK = "Welk van je twee plannen bedoel je?"
INVENTORY = "get_saved_setup_inventory"


def setups():
    return [dict(id=i, name=name, symbol="SOL", timeframe="4H", market_id=99,
                 market_asset_symbol="SOL", quote_currency="EUR", venue="spot", market_active=True)
            for i, name in [(4, "Dagplan"), (12, "Swingplan")]]


async def inventory():
    coverage = InventoryReadCoverage(owner_user_id=7, run_id="first", read_at=datetime.now(timezone.utc),
        filters=InventoryReadFilters(asset="SOL", quote_currency="EUR"), query_limit=200,
        source_head_count=2, heads_complete=True, strategies_complete=True, bots_complete=True)
    data = (await SetupInventoryToolAdapter().execute(
        setups=setups(), strategies=[], bots=[], coverage=coverage))["data"].model_dump(mode="json")
    return {"status": "completed", "results": [
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": data}]}


def turn(name, args, answer, record, **kwargs):
    responses = [NS(id="tool", status="completed", output_text="", output=[
        NS(type="function_call", call_id="read", name=name, arguments=json.dumps(args))]),
        NS(id="answer", status="completed", output_text=answer, output=[])]
    async def create(**params):
        record.append(params)
        return responses.pop(0)
    door = FinnResponsesFrontDoor(client=NS(responses=NS(create=create)), session=object(),
                                  user_id=7, run_id="first", model_led_coach=True)
    async def read(call):
        if call.name == INVENTORY:
            return await inventory()
        record.append(call.inputs)
        return {"status": "completed", "results": []}
    door.reads = read
    return asyncio.run(door.run(instructions=door._model_led_instructions("nl"),
                                conversation_context={}, locale="nl", **kwargs))


def test_model_question_and_owner_buttons_then_read_only_resume():
    log = []
    first = turn(INVENTORY, {"asset": "SOL", "quote_currency": "EUR", "answer_mode": "choose"},
                 ASK, log, message=QUESTION)
    first_tools = log[0]["tools"]
    assert first.response.text == ASK and first.model_owned_read_admission
    trace = first.response.tool_trace
    assert trace[0]["result"]["plan_choice_count"] == 2
    assert "plan_choice_count" in str(log[1]["input"])
    assert log[1]["tools"] == [] and log[1]["tool_choice"] == "none"
    choices = offered_plans(trace, user_id=7, run_id="first")
    assert [c["label"] for c in choices] == ["Dagplan · SOL/EUR · 4H", "Swingplan · SOL/EUR · 4H"]
    assert not offered_plans(trace, user_id=8, run_id="first")
    assert not offered_plans(trace, user_id=7, run_id="another")
    response = VerifiedResponse(mode="READ", content=ASK, plan_choices=choices)
    assert response.content == ASK and response.plan_choices[1].key == choices[1]["key"]
    selected = resolve(choices)
    assert selected["original_question"] == QUESTION and selected["selected_plan"]["setup_id"] == 12
    log = []
    second = turn("get_active_plan_and_strategy", {"asset": "SOL", "quote_currency": "EUR",
                  "selection_scope": "single_subject"}, "Mijn uitleg.", log, message=choices[1]["label"],
                  verified_plan_choice=selected)
    assert second.response.text == "Mijn uitleg."
    assert QUESTION in str(log[0]["input"])
    assert log[1]["setup_id"] == 12
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
    catalog = FinnResponsesToolCatalog()
    assert all(not catalog.is_proposal_tool(t["name"]) for t in log[0]["tools"])
    assert log[1]["_clicked_setup_id"] == 12
    assert "choose" in next(t for t in first_tools if t["name"] == INVENTORY)[
        "parameters"]["properties"]["answer_mode"]["enum"]


def resolve(choices, *, rows=None, other=None, key=None):
    run = NS(id="now", user_id=7, conversation_id="a", message=choices[1]["label"])
    prior = NS(id="first", user_id=7, conversation_id="a", message=QUESTION, status="completed",
               response_json={"mode": "READ", "plan_choices": choices})
    preceding = NS(run_id="first", user_id=7, conversation_id="a")
    if other:
        setattr(preceding, *other)
    runs = NS(get_by_id_for_user=AsyncMock(return_value=prior))
    with patch("backend.infrastructure.repositories.setup_repository.SetupRepository.get_user_setups",
               new=AsyncMock(return_value=rows if rows is not None else setups())) as read:
        result = asyncio.run(resolve_plan_choice(None, run=run, preceding=preceding, runs=runs,
                              selection={"run_id": "first", "key": key or choices[1]["key"]}))
        if read.called:
            read.assert_awaited_once_with(7)
        return result


def test_reject_stale_foreign_or_relabelled_selection():
    result = asyncio.run(inventory())
    trace = [{"name": INVENTORY, "status": "completed", "result": result,
              "arguments": {"answer_mode": "choose"}}]
    options = offered_plans(trace, user_id=7, run_id="first")
    for field in [("run_id", "older"), ("conversation_id", "foreign"), ("user_id", 9)]:
        assert resolve(options, other=field) is None
    assert resolve(options, rows=[]) is None
    assert resolve(options, rows=[{**setups()[1], "name": "Ander"}]) is None
    assert resolve(options, key=options[0]["key"]) is None
    trace[0]["arguments"]["answer_mode"] = "list"
    assert offered_plans(trace, user_id=7, run_id="first") == options
    for mode in ("compare", "explain", None):
        trace[0]["arguments"]["answer_mode"] = mode
        assert not offered_plans(trace, user_id=7, run_id="first")


@pytest.mark.parametrize("change", [{"complete": False}, {"setup_count": 1}, {"coverage": None}])
def test_no_guess_on_incomplete_inventory(change):
    result = asyncio.run(inventory())
    data = result["results"][0]["data"]
    data.update(change)
    assert not offered_plans([{"name": INVENTORY, "status": "completed", "result": result,
                               "arguments": {"answer_mode": "choose"}}], user_id=7, run_id="first")

def test_click_never_substitutes_a_different_plan_or_grants_an_action():
    from backend.services.finn_v2_plan_choices import bind_plan_read
    plan = {"name": "Kern", "setup_id": 8, "pair": "ETH/USD", "timeframe": "1D"}
    for conflicting in ({"asset": "BTC"}, {"setup_id": 9}, {"setup_name": "Swing"},
                        {"reference": "previous_response"}, {"quote_currency": "EUR"},
                        {"timeframe": "4H"}, {"strategy_id": 12}):
        assert bind_plan_read(conflicting, plan) is None
    assert bind_plan_read({"setup_name": "Kern", "asset": "ETH"}, plan)["setup_id"] == 8


def test_reject_duplicate_and_unverified_targets_and_intervening_reads():
    result = asyncio.run(inventory())
    trace = [{"name": INVENTORY, "status": "completed", "result": result,
              "arguments": {"answer_mode": "choose"}}]
    assert not offered_plans(trace + [{"name": "another_read"}], user_id=7, run_id="first")
    rows = result["results"][0]["data"]["setups"]
    for change in ({"pair_identity": "unknown"}, {"market_id": None}, {"setup_id": rows[1]["setup_id"]},
                   {"name": rows[1]["name"]}, {"name": "x\nunsafe"}, {"name": " "}, {"pair": "?"}):
        original = dict(rows[0])
        rows[0].update(change)
        assert not offered_plans(trace, user_id=7, run_id="first")
        rows[0] = original


def test_ordinary_turn_does_not_forward_a_null_selection_to_other_contracts():
    # Reject unexpected keywords just like the real legacy/action handler.
    async def ordinary(*, message, conversation_context):
        return message
    door = FinnResponsesFrontDoor(client=NS(), session=object(), user_id=7, run_id="normal",
                                  model_led_coach=False)
    door._run = ordinary
    assert asyncio.run(door.run(message="Hallo", conversation_context={},
                                verified_plan_choice=None)) == "Hallo"


def test_clicked_pair_binds_independent_market_reads_before_dispatch():
    choice = {"original_question": "Hoe is de score?", "selected_plan": {
        "name": "Kern", "setup_id": 12, "pair": "SOL/EUR", "timeframe": "4H", "market_id": 99}}
    for quote in ("USDT", None):
        log = []
        turn("get_current_asset_scores", {"asset": "SOL", "quote_currency": quote,
             "selection_scope": "single_subject"}, "Mijn uitleg.", log,
             message="Kern · SOL/EUR · 4H", verified_plan_choice=choice)
        reads = [item for item in log if "asset" in item]
        if quote:
            assert not reads
            assert "selected_plan_conflict" in str(log[-1]["input"])
        else:
            assert len(reads) == 1
            assert reads[0]["quote_currency"] == "EUR" and "setup_id" not in reads[0]


@pytest.mark.parametrize("tool", ["get_saved_bots", "get_decision_history",
                                  "get_portfolio_and_exposure", "get_setup_market_matches"])
def test_choice_cannot_expand_to_sibling_records(tool):
    calls = []
    choice = {"original_question": "Wat is mijn botstatus?", "selected_plan": {
        "name": "Kern", "setup_id": 12, "pair": "SOL/EUR", "timeframe": "4H", "market_id": 99}}
    from backend.services.finn_v2_responses_loop import FinnResponsesError
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        turn(tool, {"asset": None}, "Ik kan dit hier niet vaststellen.", calls,
             message="Kern · SOL/EUR · 4H", verified_plan_choice=choice)
    assert tool not in {item["name"] for item in calls[0]["tools"]}
    assert len(calls) == 1  # neither a broad read nor a provider follow-up


@pytest.mark.parametrize(("visible", "lab"), [(False, False), (True, True)])
def test_click_never_enters_shadow_or_experimental_chat(monkeypatch, visible, lab):
    from contextlib import asynccontextmanager
    from backend.services import finn_v2_run_service as worker
    from backend.infrastructure.repositories.finn_v2_run_repository import FinnV2RunRepository

    row = NS(message="Start een bot", conversation_id="owner-chat", status="planned",
             client_context_json={"plan_choice": {"key": "x", "run_id": "first"}})

    @asynccontextmanager
    async def session():
        yield NS(commit=AsyncMock())

    if lab:
        monkeypatch.setenv("APP_ENV", "local_finn")
        monkeypatch.setenv("FINN_DATA_ONLY_READ_EXPERIMENT", "1")
        monkeypatch.setenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "7")
    monkeypatch.setattr(worker, "async_session_factory", session)
    monkeypatch.setattr(FinnV2RunRepository, "get_by_id_for_user", AsyncMock(return_value=row))
    service = worker.FinnV2RunService
    monkeypatch.setattr(service, "_is_visible_run", staticmethod(lambda _: visible))
    monkeypatch.setattr(service, "persist_transition", AsyncMock())
    failed = AsyncMock()
    monkeypatch.setattr(service, "terminalize_unavailable", failed)
    for name in ("prepare_data_only_read_turn", "prepare_responses_turn", "prepare_canonical_model_turn"):
        monkeypatch.setattr(service, name, AsyncMock(side_effect=AssertionError(name)))
    asyncio.run(service.run_foundation_lifecycle_owned(run_id="clicked", user_id=7))
    failed.assert_awaited_once_with(run_id="clicked", user_id=7, error_code="plan_choice_unavailable")


@pytest.mark.parametrize("arguments", [
    {"answer_mode": "list"}, {"selection_scope": "single_subject"},
])
def test_discovery_does_not_promise_buttons_before_model_finishes(arguments):
    log = []
    result = turn(INVENTORY, {"asset": "SOL", "quote_currency": "EUR", **arguments},
                  ASK, log, message=QUESTION)
    trace = result.response.tool_trace
    assert "plan_choice_count" not in trace[0]["result"]
    assert "plan_choice_count" not in str(log[1]["input"])
    assert offered_plans(trace, user_id=7, run_id="first")
    assert not offered_plans([*trace, {"name": "get_saved_setup"}], user_id=7, run_id="first")
