"""Exercise the server facts boundary and the actual native provider input, not a recap renderer."""

import asyncio
import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_plan_observation import preceding_plan
from backend.services.finn_v2_run_service import _native_read_reference
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_tool_adapters.bot_tool_adapter import BotToolAdapter
from backend.tests.test_finn_plan_source_observation import _collection_member, _enrich, _reading, _bot, _status


def _prior():
    data, member = _collection_member()
    data["coverage"]["run_id"] = "run-1"
    data["coverage"].update(heads_complete=True, strategies_complete=True, bots_complete=True, source_head_count=1)
    data.update(complete=True)
    setup = data["setups"][0]
    setup.update(pair="BTC/EUR", symbol="BTC", quote_currency="EUR", timeframe="1D",
                 setup_type="dca", dca_frequency="daily", dca_trigger_mode="calendar")
    strategy = setup["linked_strategies"][0]
    strategy.update(saved_amount_mode="fixed", base_amount=105, currency="EUR", own_market_pair="BTC/EUR")
    member.update(own_market_pair="BTC/EUR")
    _enrich(data, [_reading()])
    rows = [{"scope": "read_saved_setup_inventory", "source": "setups", "status": "completed", "data": data}]
    call = {"name": "get_saved_setup_inventory", "arguments": {"answer_mode": "explain"},
            "status": "completed", "result": {"status": "completed", "results": rows}}
    state = {"terminal_status": "completed", "terminal_response": {
        "mode": "READ", "content": "not a source", "confirmation_required": False,
        "reasoning_provenance": {"answer_boundary": "model_owned_read_unverified",
                                 "provider_response_id": "result-1"}},
        "responses_exchange": {"response_id": "result-1", "run_id": "run-1", "conversation_id": "one",
                               "answer": "not a source", "tool_trace": [call],
                               "model_owned_read_measurement": {"measurement_only": True, "source_count": 1,
                                                                "outcome": "unknown"}}}
    return SimpleNamespace(user_id=7, conversation_id="one", run_id="run-1", state_json=state), data, member


def _prior_projection(prior):
    return preceding_plan(prior, owner=7, conversation="one", preceding_id="run-1")


def test_typed_observation_is_separate_from_unverified_chat_and_trace():
    prior, data, bot = _prior()
    before = json.dumps(prior.state_json)
    projected = _prior_projection(prior)
    assert projected
    facts = projected["facts"]
    assert facts["saved_setup"]["dca_frequency"] == "daily"
    assert facts["linked_strategy"]["base_amount"] == 105
    earlier = facts["previous_observation"]
    assert earlier["configuration_read_at"] == "2026-12-31 09:10:00 CET"
    assert earlier["operational_status"] == "paused"
    assert earlier["ledger"]["booking_at"] is None
    assert "not a source" not in repr(facts)
    assert "bot_id" not in repr(facts)
    assert json.dumps(prior.state_json) == before
    assert _native_read_reference(prior)["tool_trace"] == []


@pytest.mark.parametrize("conflict", [
    "owner", "conversation", "run", "cursor", "proposal", "proof", "terminal", "ambiguous",
    "sibling", "other_market", "missing_parent", "stale_prose", "clock", "environment", "partial",
])
def test_no_plan_evidence_for_conflicting_or_unbound_reads(conflict):
    prior, data, bot = _prior()
    state = prior.state_json
    exchange = state["responses_exchange"]
    setup = data["setups"][0]
    {
        "owner": lambda: setattr(prior, "user_id", 9),
        "conversation": lambda: setattr(prior, "conversation_id", "other"),
        "run": lambda: exchange.update(run_id="ancestor"),
        "cursor": lambda: exchange.update(response_id="foreign"),
        "proposal": lambda: state["terminal_response"].update(proposal_id="operation"),
        "proof": lambda: exchange.pop("model_owned_read_measurement"),
        "terminal": lambda: state.update(terminal_status="failed"),
        "ambiguous": lambda: data["setups"].append(dict(setup, setup_id=198)),
        "sibling": lambda: setup["linked_bots"].append(dict(bot, bot_id=29)),
        "other_market": lambda: bot.update(market_id=99),
        "missing_parent": lambda: bot.update(strategy_id=99),
        "stale_prose": lambda: exchange.update(answer="replacement"),
        "clock": lambda: bot["bot_snapshot"]["read_clock"].update(zone_verified=False),
        "environment": lambda: bot.update(is_live=True),
        "partial": lambda: data.update(complete=False),
    }[conflict]()
    assert _prior_projection(prior) is None


def _frame(message="Welke feiten heb je destijds gemeten, wat is er sindsdien veranderd?", *,
           cursor="run-1", environment=False, current=None, owner=7, select=True, proposal=False, missing=False, lag=False, context=None,
           force_history=False, drift=None, forged_draft=False):
    prior, _, _ = _prior()
    async def consume(**request):
        assert all(row["name"] != "get_preceding_plan_observation" for row in request["tools"])
        if len(provider.await_args_list) == 1 and select:
            assert any(row["name"] == "get_saved_setup_inventory" for row in request["tools"])
            tool = "get_preceding_plan_observation" if force_history else "get_saved_setup_inventory"
            args = {} if force_history else {"answer_mode": "explain"}
            return SimpleNamespace(id="read-1", status="completed", output_text="",
                                   output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                           name=tool, arguments=json.dumps(args))])
        if forged_draft:
            return SimpleNamespace(id="draft-1", status="completed", output_text="",
                                   output=[SimpleNamespace(type="function_call", call_id="call-2",
                                                           name="begin_available_proposal", arguments="{}")])
        return SimpleNamespace(id="response-2", status="completed", output_text="Exact origineel.", output=[])

    provider = AsyncMock(side_effect=consume)
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=SimpleNamespace(create=provider)),
                                   session=object(), user_id=7, run_id="run-2",
                                   conversation_id="one", model_led_coach=True)
    _, data, bot = _prior()
    data["coverage"]["run_id"] = "run-2"
    if drift:
        drift(data)
    # Reuse the production owner snapshot projector inside the current
    # model-selected read; no historical graph may initiate another query.
    bot.pop("bot_snapshot", None)
    bot.pop("observation_coverage", None)
    if environment:
        bot.update(is_live=True)
    measured = current or _reading(is_active=True, fill_state=None, observed_at=datetime(
        2026, 12, 31, 8, 24, tzinfo=timezone.utc))
    if not (missing or lag):
        _enrich(data, [measured])

    async def inventory(call):
        assert call.name == "get_saved_setup_inventory"
        return {"tool": call.name, "status": "completed", "results": [{
            "scope": "read_saved_setup_inventory", "source": "setups", "status": "completed", "data": data}]}

    fetch = AsyncMock(side_effect=inventory)
    # Keep the actual front-door and catalog, replace only the domain query.
    from unittest.mock import patch
    from backend.services import cfo_turn_signals as signals
    token = signals.begin("run-2", 7)
    try:
        with patch.object(type(front.reads), "__call__", new=fetch):
            result = asyncio.run(front.run(
                message=message, instructions=front._model_led_instructions("nl"),
                conversation_context=context or {}, verified_asset=None, locale="nl", proposal_capability=proposal,
                previous_response=_native_read_reference(prior), preceding_observation=_prior_projection(prior),
                native_entry_snapshot=dict(owner_user_id=owner, conversation_id="one", run_id="run-2",
                                           immediate_preceding_run_id=cursor, message=message),
            ))
        state = signals._current.get()
    finally:
        signals.end(token)
    assert result.response.text == "Exact origineel."
    assert result.model_owned_read_admission is not None
    if len(provider.await_args_list) > 1:
        names = {item["name"] for item in provider.await_args.kwargs["tools"]}
        if "previous_observation" in repr(provider.await_args.kwargs["input"]):
            assert not names.intersection({"get_preceding_plan_observation", "begin_existing_proposal", "begin_available_proposal"})
    frames = [json.loads(row["output"])["same_plan_history"] for row in provider.await_args.kwargs["input"]
              if row.get("type") == "function_call_output" and "same_plan_history" in row["output"]]
    if frames:
        assert "same_plan_history" not in repr(result.response.tool_trace)
        assert state.clocks == {True}
        if current and current.get("fill_state") == "filled":
            assert state.fills == {True} and state.zones == {True}
        assert state.delivered
    return [json.dumps(row) for row in frames], fetch


@pytest.mark.parametrize("drift", [
    lambda d: d["coverage"].update(owner_user_id=98),
    lambda d: d["coverage"].update(run_id="run-1"),
    lambda d: d.update(complete=False),
    lambda d: d["setups"].append(dict(d["setups"][0], setup_id=103)),
    lambda d: d["setups"][0].update(setup_id=103),
    lambda d: d["setups"][0]["linked_bots"][0].update(bot_id=52),
    lambda d: d["setups"][0]["linked_strategies"][0].update(strategy_id=99),
    lambda d: d["setups"][0]["linked_strategies"][0].update(own_market_pair="BTC/USDT"),
])
def test_main_must_independently_read_the_identical_current_plan_before_any_historical_join(drift):
    frames, fetch = _frame(drift=drift)
    fetch.assert_awaited_once()
    assert not frames


def test_a_forced_removed_history_call_is_rejected_before_it_can_reach_any_read():
    from backend.services.finn_v2_responses_loop import FinnResponsesError
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        _frame("En het andere plan?", force_history=True)


def test_a_comparison_cannot_seed_a_later_draft_or_proposal():
    from backend.services.finn_v2_responses_loop import FinnResponsesError
    with pytest.raises(FinnResponsesError, match="responses_invalid_tool_frame"):
        _frame(proposal=True, forged_draft=True)


def test_followup_frames_the_two_typed_observations_before_main_via_model_selected_read():
    frames, fetch = _frame()
    assert len(frames) == 1
    fetch.assert_awaited_once()
    assert fetch.await_args.args[0].name == "get_saved_setup_inventory"
    frame = frames[0]
    assert '"operational_status": "paused"' in frame and '"operational_status": "active"' in frame
    assert "105" in frame and "daily" in frame
    assert "bot_id" not in frame and "setup_id" not in frame and "not a source" not in frame
    assert "booking_at" in frame and "not_attested" in frame


@pytest.mark.parametrize("changes", [
    {"select": False, "cursor": "old"}, {"select": False, "owner": 9}, {"select": False, "message": "En hoe staat ETH/USDT ervoor?"},
    {"environment": True}, {"current": _reading(strategy_id=99)},
    {"missing": True}, {"current": _reading()},
    {"current": _reading(observed_at=datetime(2026, 12, 20, 10, tzinfo=timezone.utc))},
])
def test_no_projection_on_asset_switch_or_context_drift(changes):
    frames, _ = _frame(**changes)
    assert not frames


def test_a_topic_switch_does_not_read_or_expose_owner_values_to_main():
    frames, fetch = _frame("Wat betekent volatiliteit?", select=False)
    fetch.assert_not_awaited()
    assert not frames

@pytest.mark.parametrize("names", [["Unknown"], ["One", "Other"], [], None])
def test_named_inventory_cannot_borrow_the_only_row_for_an_unresolved_selector(names):
    prior, data, _ = _prior()
    data["setups"][0]["name"] = "One"
    call = prior.state_json["responses_exchange"]["tool_trace"][0]
    call["arguments"]["setup_names"] = names
    if names:
        assert _prior_projection(prior) is None
    else:
        assert _prior_projection(prior)
    call["arguments"]["setup_names"] = ["One"]
    assert _prior_projection(prior) is None  # Coverage must include its filter record.
    data["coverage"]["filters"] = {}
    assert _prior_projection(prior)
    for filters in ({"asset": "BTC"}, {"setup_ids": []}, {"timeframe": "1D"},
                    {"quote_currency": "EUR"}, [], None, {"unknown_filter": "x"}):
        data["coverage"]["filters"] = filters
        assert _prior_projection(prior) is None
    data["coverage"]["filters"] = {"asset": None}
    assert _prior_projection(prior)
    data["coverage"]["source_head_count"] = 2
    assert _prior_projection(prior) is None



def test_comparison_clock_and_fill_survive_accepted_provider_frame():
    frames, fetch = _frame(current=_reading(fill_state="filled", observed_at=datetime(
        2026, 12, 31, 8, 22, tzinfo=timezone.utc), recorded_at=datetime(
        2026, 12, 31, 7, tzinfo=timezone.utc)))
    assert frames and "2026-12-31 08:00:00 CET" in frames[0]


@pytest.mark.parametrize("context", [{"open_proposal_id": "pending"}, {"active_guided_operation": {"id": 1}},
                                     {"proposal_revision": {"operation_id": "create_setup"}}])
def test_unresolved_action_excludes_comparison(context):
    frames, fetch = _frame(select=False, context=context)
    fetch.assert_not_awaited()
    assert not frames


def test_read_stays_non_actionable_with_visible_proposals():
    frames, fetch = _frame(proposal=True)
    fetch.assert_awaited_once()
    assert len(frames) == 1


@pytest.mark.parametrize("changes", [{"lag": True}, {"current": _reading(observed_at=None)}])
def test_unmeasured_source_does_not_authorize_an_independent_historical_read(changes):
    frames, fetch = _frame(**changes)
    assert not frames  # Without a fresh independent clock there is no comparison.
    fetch.assert_awaited_once()


def test_runtime_inventory_and_child_graph_project_without_fabricated_projection_fields():
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter
    from backend.schemas.finn_v2_evidence_schema import InventoryReadCoverage
    from backend.tests.test_finn_plan_source_observation import _plan
    config = {**_bot(), "market_venue": "SYNTHETIC", "bot_saved_symbol": "BTC",
              "market_asset_symbol": "BTC", "market_quote_currency": "EUR"}
    parent = dict(config, id=102, venue="SYNTHETIC", name="not for context", timeframe="1D",
                  setup_type="dca", dca_frequency="daily", dca_trigger_mode="calendar")
    child = dict(_plan(), market_id=72, strategy_market_asset_symbol="BTC",
                 strategy_market_quote_currency="EUR", strategy_market_venue="SYNTHETIC",
                 strategy_market_active=True, execution_mode="fixed")
    coverage = InventoryReadCoverage(
        owner_user_id=7, run_id="run-1", read_at=_reading()["observed_at"], filters={},
        query_limit=20, source_head_count=4, heads_complete=True, strategies_complete=True, bots_complete=True)
    typed = asyncio.run(SetupInventoryToolAdapter().execute(
        setups=[parent], strategies=[child], bots=[config], coverage=coverage))
    data = typed["data"].model_dump(mode="json")
    _enrich(data, [_reading()])
    prior, server_data, _ = _prior()
    server_data.clear()
    server_data.update(data)
    outcome = _prior_projection(prior)
    assert outcome, data["setups"]
    assert outcome["facts"]["saved_setup"]["dca_frequency"] == "daily"
    assert outcome["facts"]["linked_strategy"]["base_amount"] == 200
    assert "not for context" not in repr(outcome["facts"])
    data["coverage"]["heads_complete"] = False
    assert _prior_projection(prior) is None


def test_one_focused_plan_read_binds_status_to_both_parents_and_the_ledger():
    config = _bot()
    _, status = _status(_reading(recorded_at=datetime(2026, 12, 31, 7, tzinfo=timezone.utc)))
    setup = dict(setup_id=102, market_id=72, symbol="BTC", pair="BTC/EUR", quote_currency="EUR",
                 pair_identity="verified", dca_frequency="daily")
    strategy = dict(**setup, strategy_id=202, base_amount=90, currency="EUR", saved_amount_mode="fixed")
    bot = asyncio.run(BotToolAdapter().execute_linked_bot(
        bot=config, resolution_source="owner_status"))["data"].model_dump(mode="json")
    source = {"read_active_setup": setup, "read_linked_strategy": strategy, "read_linked_bot": bot,
              "read_bot_status": status.model_dump(mode="json")}
    prior, data, _ = _prior()
    call = prior.state_json["responses_exchange"]["tool_trace"][0]
    call.update(name="get_active_plan_and_strategy", arguments={"selection_scope": "single_subject"})
    call["result"]["results"] = [dict(scope=scope, status="completed", data=data,
                                      source="bot_configs" if scope == "read_bot_status" else "plans")
                                 for scope, data in source.items()]
    before = json.dumps(prior.state_json)
    projected = _prior_projection(prior)
    assert projected
    assert projected["facts"]["previous_observation"]["ledger"]["booking_at"] == "2026-12-31 08:00:00 CET"
    assert before == json.dumps(prior.state_json)
    other, owner_inventory, _ = _prior()
    setup["name"] = owner_inventory["setups"][0]["name"] = "One"
    owner_inventory["coverage"]["filters"] = {}
    call["arguments"]["setup_name"] = "One"
    extra = other.state_json["responses_exchange"]["tool_trace"][0]["result"]["results"][0]
    # The supplementary uniqueness scan is owner-wide and has no bot
    # measurement. A sibling may share the market but not the selected name.
    member = owner_inventory["setups"][0]["linked_bots"][0]
    member.pop("bot_snapshot")
    member.pop("observation_coverage")
    owner_inventory["setups"].insert(1, {"name": "Other", "setup_id": 404})
    owner_inventory["coverage"]["source_head_count"] = 2
    call["result"]["results"].append(extra)
    assert _prior_projection(prior)
    owner_inventory["setups"][1]["name"] = "one"
    assert _prior_projection(prior) is None
    owner_inventory["setups"][1]["name"] = "Other"
    extra["data"]["setups"][0]["name"] = "Sibling"
    assert _prior_projection(prior) is None
    call["result"]["results"].pop()
    assert _prior_projection(prior) is None  # Explicit name still requires coverage.
    call["arguments"]["setup_name"] = "Other"
    assert _prior_projection(prior) is None
    call["arguments"].pop("setup_name")
    assert _prior_projection(prior)
    strategy.update(setup_id=44)
    assert _prior_projection(prior) is None


def test_coverage_counts_parents_before_filtering_and_rejects_an_ambiguous_result():
    prior, data, bot = _prior()
    data["coverage"]["source_head_count"] = 17
    data["coverage"]["filters"] = {"asset": "BTC", "timeframe": "1D", "quote_currency": "EUR"}
    assert _prior_projection(prior)
    data["setups"].append(dict(data["setups"][0], setup_id=44))
    assert _prior_projection(prior) is None


def test_native_response_never_uses_an_old_trace_collection_or_unobserved_history():
    prior, data, member = _prior()
    exchange = prior.state_json["responses_exchange"]
    trace = exchange["tool_trace"]
    trace.append(dict(trace[0]))
    assert _prior_projection(prior) is None
    trace.pop()
    member.pop("bot_snapshot")
def test_an_inventory_without_a_new_measurement_does_not_inflate_status_coverage():
    frames, fetch = _frame(current=_reading(observed_at=None))
    assert not frames
    fetch.assert_awaited_once()



@pytest.mark.parametrize("with_observation", [True, False])
def test_action_front_door_never_receives_a_plan_reader_capability_or_even_its_null_argument(with_observation):
    """The canonical service submits this keyword even on the first turn."""
    from unittest.mock import patch
    front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7, run_id="action",
                                   conversation_id="one", model_led_coach=True)
    prior = _prior()[0]
    with patch.object(front, "_native_read_entry_allowed", return_value=False), \
            patch.object(front, "_run", new=AsyncMock(return_value="unchanged")) as operation:
        result = asyncio.run(front.run(
            message="Maak een strategie", conversation_context={},
            preceding_observation=_prior_projection(prior) if with_observation else None))
    assert result == "unchanged"
    assert operation.await_args.kwargs == {"message": "Maak een strategie", "conversation_context": {}}
