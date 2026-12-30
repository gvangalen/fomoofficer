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


async def inventory(*, verified=None, legacy=None, strategies=(), strategy_coverage=True, truncated=False):
    verified = setups() if verified is None else verified
    coverage = InventoryReadCoverage(owner_user_id=7, run_id="first", read_at=datetime.now(timezone.utc),
        filters=InventoryReadFilters(asset="SOL", quote_currency="EUR"), query_limit=200,
        source_head_count=200 if truncated else len(verified) + len(legacy or []),
        heads_complete=not truncated, strategies_complete=strategy_coverage, bots_complete=True)
    data = (await SetupInventoryToolAdapter().execute(
        setups=verified, pair_unverified_setups=legacy,
        strategies=list(strategies) if strategies is not None else None, bots=[], coverage=coverage))["data"].model_dump(mode="json")
    return {"status": "completed", "results": [
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": data}]}


def turn(name, args, answer, record, *, source=None, **kwargs):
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
            return source if source is not None else await inventory()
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
    run = NS(id="now", user_id=7, conversation_id="a", message=choices[-1]["label"])
    prior = NS(id="first", user_id=7, conversation_id="a", message=QUESTION, status="completed",
               response_json={"mode": "READ", "plan_choices": choices})
    preceding = NS(run_id="first", user_id=7, conversation_id="a")
    if other:
        setattr(preceding, *other)
    runs = NS(get_by_id_for_user=AsyncMock(return_value=prior))
    with patch("backend.infrastructure.repositories.setup_repository.SetupRepository.get_user_setups",
               new=AsyncMock(return_value=rows if rows is not None else setups())) as read:
        result = asyncio.run(resolve_plan_choice(None, run=run, preceding=preceding, runs=runs,
                              selection={"run_id": "first", "key": key or choices[-1]["key"]}))
        if read.called:
            read.assert_awaited_once_with(7)
        return result


def test_click_rechecks_repository_mapping_rows_for_an_open_pair():
    from types import MappingProxyType
    data = asyncio.run(inventory(legacy=[dict(id=13, name="Legacy", symbol="SOL")]))
    trace = [{"name": INVENTORY, "status": "completed", "result": data,
              "arguments": {"answer_mode": "choose"}}]
    options = offered_plans(trace, user_id=7, run_id="first")
    # SetupRepository returns SQLAlchemy RowMapping objects, not mutable dicts.
    rows = [MappingProxyType({**row, "user_id": 7}) for row in setups()]
    assert len(options) == 2
    assert resolve(options, rows=rows)["selected_plan"]["setup_id"] == 12
    for changed in ({"user_id": 8}, {"market_active": False}, {"timeframe": "1D"}):
        assert resolve(options, rows=[MappingProxyType({**rows[1], **changed})]) is None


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


def mixed():
    plans = setups() + [dict(setups()[0], id=i, name=f"Plan {i}") for i in range(13, 17)]
    # More strategies than distinct parents; missing child market must not
    # erase a verified parent or be evidence that these strategies can trade.
    strategies = [dict(id=i, name=f"Rule {i}", setup_id=parent, user_id=7)
                  for i, parent in enumerate((4, 4, 12, 14), 20)]
    legacy = [{"id": 18, "name": "Onbekende quote", "symbol": "SOL", "timeframe": "4H"}]
    return asyncio.run(inventory(verified=plans, legacy=legacy, strategies=strategies))


def choices_for(result):
    return offered_plans([{"name": INVENTORY, "status": "completed", "result": result,
                           "arguments": {"answer_mode": "choose"}}], user_id=7, run_id="first")


def test_partial_inventory_is_navigable_without_claiming_completeness_or_rewriting_main():
    result = mixed()
    data = result["results"][0]["data"]
    assert data["complete"] is False
    assert data["pair_match_completeness"] == "unknown_marketless_owner_rows"
    assert data["setup_count"] == 6 and len(data["pair_unverified_setups"]) == 1
    counts = data["verified_plan_counts"]
    assert counts == {"returned": 6, "with_saved_strategy": 3, "without_saved_strategy": 3,
                      "unverified_pair_candidates": 1, "all_matches_known": False}
    log = []
    original = "Welke van de geverifieerde plannen bedoel je? Mogelijk is er nog een ander plan."
    result_turn = turn(INVENTORY, {"asset": "SOL", "quote_currency": "EUR", "answer_mode": "choose"},
                       original, log, message=QUESTION, source=result)
    assert result_turn.response.text == original
    trace = result_turn.response.tool_trace
    assert trace[0]["result"]["plan_choice_count"] == 6
    assert log[1]["tool_choice"] == "none"
    content = [item["output"] for item in log[1]["input"] if item.get("type") == "function_call_output"]
    assert len(content) == 1
    projected = json.loads(content[0])
    assert projected["results"][0]["data"]["verified_plan_counts"] == counts
    assert projected["plan_choice_count"] == 6
    choices = offered_plans(trace, user_id=7, run_id="first")
    assert len(choices) == 6 and all("Onbekende quote" not in o["label"] for o in choices)
    assert resolve([choices[0], choices[1]])["selected_plan"]["setup_id"] == 12
    assert resolve([choices[1], choices[0]])["selected_plan"]["setup_id"] == 4
    assert resolve(choices, rows=[{**setups()[1], "market_active": False}]) is None
    assert resolve(choices, rows=[{**setups()[1], "quote_currency": "USD"}]) is None


@pytest.mark.parametrize("kind", ["unfetched", "duplicate", "orphan", "truncated"])
def test_proven_parents_do_not_certify_the_completeness_of_a_list_or_absence_of_links(kind):
    links = {"unfetched": None, "duplicate": [{"id": 1, "setup_id": 4}]*2,
             "orphan": [{"id": 2, "setup_id": 404}], "truncated": []}[kind]
    result = asyncio.run(inventory(strategies=links, truncated=kind == "truncated"))
    data = result["results"][0]["data"]
    counts = data["verified_plan_counts"]
    assert not data["complete"] and not counts["all_matches_known"]
    assert counts["returned"] == 2 and len(choices_for(result)) == 2
    assert counts["with_saved_strategy"] == (0 if kind == "truncated" else None)
    assert counts["without_saved_strategy"] == (2 if kind == "truncated" else None)


def test_partial_evidence_never_grants_a_selection_beyond_scope():
    from copy import deepcopy
    one = asyncio.run(inventory(verified=setups()[:1], legacy=[dict(id=30, name="Legacy")]))
    options = choices_for(one)
    assert len(options) == 1
    assert resolve([options[0], options[0]]) is None  # duplicate presented key
    assert not choices_for(asyncio.run(inventory(verified=setups()[:1])))
    for change in ({"owner_user_id": 9}, {"run_id": "old"}, {"source_head_count": 6},
                   {"filters": {"asset": "SOL", "quote_currency": "EUR", "setup_ids": []}},
                   {"filters": {"asset": "SOL", "quote_currency": "USD"}}):
        result = mixed()
        result["results"][0]["data"]["coverage"].update(change)
        assert not choices_for(result)
    result = mixed()
    result["results"].append(deepcopy(result["results"][0]))
    result["results"][-1]["status"] = "unavailable"
    assert not choices_for(result)


def test_bad_row_and_all_label_collisions_are_excluded_together():
    result = mixed()
    data = result["results"][0]["data"]
    rows = data["setups"]
    rows[2]["name"] = rows[3]["name"].upper()
    rows[4]["pair"] = "SOL/USD"
    rows[5]["name"] = " "
    assert [c["label"] for c in choices_for(result)] == ["Dagplan · SOL/EUR · 4H", "Swingplan · SOL/EUR · 4H"]
    rows[0]["setup_id"] = data["pair_unverified_setups"][0]["setup_id"]
    assert len(choices_for(result)) == 1
    assert "Swingplan" in choices_for(result)[0]["label"]


def test_verified_returned_counts_are_separate_from_strategy_totals_and_navigable_labels():
    third = dict(setups()[0], name="Dagplan", id=45)
    source = asyncio.run(inventory(verified=[*setups(), third, dict(third, id=48, name="Kern")],
                                   strategies=[dict(id=i, setup_id=4) for i in (12, 14)]))
    data = source["results"][0]["data"]
    assert len(choices_for(source)) == 2  # indistinguishable labels excluded as a set
    assert data["verified_plan_counts"]["returned"] == 4
    assert data["verified_plan_counts"]["with_saved_strategy"] == 1
    assert data["verified_plan_counts"]["without_saved_strategy"] == 3
    assert not data["complete"]  # linked market identity missing


def test_counts_for_verified_empty_is_not_the_count_for_unknown_candidates():
    result = asyncio.run(inventory(verified=[], legacy=[dict(id=99, symbol="SOL")]))
    data = result["results"][0]["data"]
    assert data["verified_plan_counts"]["returned"] == 0
    assert data["verified_plan_counts"]["all_matches_known"] is False
    assert len(data["pair_unverified_setups"]) == 1
    assert choices_for(result) == []


@pytest.mark.parametrize("change", [{"owner_id": 8}, {"user_id": True}, {"timeframe": "1D"},
                                    {"symbol": "DOGE"}, {"quote_currency": "USD"}])
def test_untrusted_or_changed_rows_cannot_ride_on_valid_neighbours(change):
    source = mixed()
    data = source["results"][0]["data"]
    data["setups"][0].update(change)
    if "timeframe" in change:
        data["coverage"]["filters"]["timeframe"] = data["timeframe_filter"] = "4H"
    buttons = choices_for(source)
    assert len(buttons) == 5
    assert all(not row["label"].startswith("Dagplan") for row in buttons)
    assert resolve(buttons, rows=[{**setups()[1], "user_id": 99}]) is None


def test_partial_summary_is_not_a_credential_or_a_substitute_for_owner_contract():
    for field in ("all_matches_known", "returned", "unverified_pair_candidates"):
        result = mixed()
        result["results"][0]["data"]["verified_plan_counts"][field] = True
        assert not choices_for(result)
    data = mixed()
    data["results"][0]["data"]["coverage"]["filters"]["setup_ids"] = [4, 12]
    assert not choices_for(data)


def test_single_attested_parent_and_unresolved_sibling_still_require_a_real_click():
    source = asyncio.run(inventory(verified=setups()[:1], legacy=[dict(id=67, symbol="SOL")]))
    log = []
    text = "Bedoel je dit geverifieerde plan of een ander?"
    result = turn(INVENTORY, {"asset": "SOL", "quote_currency": "EUR", "answer_mode": "choose"},
                  text, log, message=QUESTION, source=source)
    assert result.response.text == text
    assert log[1]["tools"] == []
    trace = result.response.tool_trace
    assert trace[0]["result"]["plan_choice_count"] == 1
    buttons = offered_plans(trace, user_id=7, run_id="first")
    assert len(buttons) == 1
    assert resolve(buttons)["selected_plan"]["setup_id"] == 4


def test_unfiltered_results_and_market_verified_set_have_separate_denominators():
    source = asyncio.run(SetupInventoryToolAdapter().execute(
        setups=[*setups(), {"id": 67, "symbol": "SOL"}], strategies=[], bots=[],
        coverage=InventoryReadCoverage(owner_user_id=7, run_id="first", read_at=datetime.now(timezone.utc),
            filters=InventoryReadFilters(), query_limit=200, source_head_count=3,
            heads_complete=True, strategies_complete=True, bots_complete=True)))["data"]
    assert source.complete is True and source.setup_count == 3
    assert source.verified_plan_counts.returned == 2
    assert source.verified_plan_counts.unverified_pair_candidates == 1
    assert not source.verified_plan_counts.all_matches_known


def test_unfiltered_complete_fetch_can_still_leave_one_verified_option_and_one_unknown():
    source = asyncio.run(SetupInventoryToolAdapter().execute(
        setups=[setups()[0], {"id": 67, "symbol": "SOL", "name": "Legacy", "timeframe": "4H"}],
        strategies=[], bots=[],
        coverage=InventoryReadCoverage(owner_user_id=7, run_id="first", read_at=datetime.now(timezone.utc),
            filters=InventoryReadFilters(), query_limit=200, source_head_count=2,
            heads_complete=True, strategies_complete=True, bots_complete=True)))["data"].model_dump(mode="json")
    assert source["complete"] is True and source["setup_count"] == 2
    assert source["verified_plan_counts"]["returned"] == 1
    assert source["verified_plan_counts"]["all_matches_known"] is False
    result = {"status": "completed", "results": [
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": source}]}
    log = []
    got = turn(INVENTORY, {"answer_mode": "choose", "selection_scope": "single_subject"},
               ASK, log, message="Hoe staat mijn plan ervoor?", source=result)
    trace = got.response.tool_trace
    assert trace[0]["result"]["plan_choice_count"] == 1
    assert log[1]["tool_choice"] == "none"
    controls = offered_plans(trace, user_id=7, run_id="first")
    assert len(controls) == 1
    assert controls[0]["label"] == "Dagplan · SOL/EUR · 4H"
    assert resolve(controls)["selected_plan"]["setup_id"] == 4
    assert resolve(controls, rows=[{**setups()[0], "id": 67, "market_id": None}]) is None


def test_missing_market_proof_does_not_make_an_existing_link_a_pair_match():
    source = mixed()
    result = source["results"][0]["data"]
    result["pair_unverified_setups"][0]["name"] = result["setups"][0]["name"]
    assert len(choices_for(source)) == 6
    result["verified_plan_counts"]["unverified_pair_candidates"] = 0
    assert not choices_for(source)
