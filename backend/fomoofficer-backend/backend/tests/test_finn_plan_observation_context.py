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
           cursor="run-1", environment=False, current=None, owner=7, select=True, proposal=False, missing=False, lag=False, context=None):
    prior, _, _ = _prior()
    async def consume(**request):
        if len(provider.await_args_list) == 1 and not select and (context or cursor != "run-1" or owner != 7 or "ETH" in message):
            assert all(row["name"] != "get_preceding_plan_observation" for row in request["tools"])
        if len(provider.await_args_list) == 1 and select:
            assert any(row["name"] == "get_preceding_plan_observation" for row in request["tools"])
            return SimpleNamespace(id="read-1", status="completed", output_text="",
                                output=[SimpleNamespace(type="function_call", call_id="call-1",
                                                        name="get_preceding_plan_observation", arguments="{}")])
        return SimpleNamespace(id="response-2", status="completed", output_text="Exact origineel.", output=[])

    provider = AsyncMock(side_effect=consume)
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=SimpleNamespace(create=provider)),
                                   session=object(), user_id=7, run_id="run-2",
                                   conversation_id="one", model_led_coach=True)
    fetch = AsyncMock(side_effect=asyncio.TimeoutError if lag else None,
                      return_value=[current or _reading(is_active=True, fill_state=None)])
    repository = SimpleNamespace(get_bot_config=AsyncMock(return_value=dict(_bot(), is_live=environment)),
                                 get_plan_execution_observations=fetch)

    async def lookup(fn, *, deadline):
        try:
            return None if missing else await fn(repository)
        except asyncio.TimeoutError:
            return None

    front.reads._optional_observation = lookup
    from backend.services import cfo_turn_signals as signals
    token = signals.begin("run-2", 7)
    try:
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
        assert not names.intersection({"get_preceding_plan_observation", "begin_existing_proposal", "begin_available_proposal"})
    initial = provider.await_args_list[0].kwargs
    assert "previous_observation" not in repr(initial["input"])
    assert "base_amount" not in repr(initial["input"])
    frames = [row["output"] for row in provider.await_args.kwargs["input"]
              if row.get("type") == "function_call_output" and "previous_observation" in row["output"]]
    if frames and '"same_binding_new_read": null' not in frames[0]:
        assert state.clocks == {True}
        if current and current.get("fill_state") == "filled":
            assert state.fills == {True} and state.zones == {True}
        assert state.delivered and state.refreshed
    return frames, fetch


def test_followup_frames_the_two_typed_observations_before_main_via_model_selected_read():
    frames, fetch = _frame()
    assert len(frames) == 1
    fetch.assert_awaited_once_with(user_id=7, bot_ids=[28])
    frame = frames[0]
    assert '"operational_status": "paused"' in frame and '"operational_status": "active"' in frame
    assert "105" in frame and "daily" in frame
    assert "bot_id" not in frame and "setup_id" not in frame and "not a source" not in frame
    assert "booking_at" in frame and "not_attested" in frame


@pytest.mark.parametrize("changes", [
    {"select": False, "cursor": "old"}, {"select": False, "owner": 9}, {"select": False, "message": "En hoe staat ETH/USDT ervoor?"},
    {"environment": True}, {"current": _reading(strategy_id=99)},
    {"missing": True},
])
def test_no_projection_on_asset_switch_or_context_drift(changes):
    frames, _ = _frame(**changes)
    assert not frames


def test_a_topic_switch_does_not_read_or_expose_owner_values_to_main():
    frames, fetch = _frame("Wat betekent volatiliteit?", select=False)
    fetch.assert_not_awaited()
    assert not frames


def test_comparison_clock_and_fill_survive_accepted_provider_frame():
    frames, fetch = _frame(current=_reading(fill_state="filled", recorded_at=datetime(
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
def test_matching_graph_with_unmeasured_configuration_preserves_the_previous_date_only(changes):
    frames, fetch = _frame(**changes)
    assert len(frames) == 1
    assert "09:10:00 CET" in frames[0]
    assert '"same_binding_new_read": null' in frames[0]
    assert '"operational_status": "active"' not in frames[0]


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
    assert _prior_projection(prior) is None


def test_an_inventory_without_a_new_measurement_does_not_inflate_status_coverage():
    frames, fetch = _frame(current=_reading(observed_at=None))
    data = json.loads(frames[0])["results"][0]["data"]
    assert data["same_binding_new_read"] is None
    assert data.get("read_clock", {}).get("zone_verified") is not True
    assert "last_execution" not in data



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
