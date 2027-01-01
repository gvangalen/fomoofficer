"""Typed saved-plan reads as seen by Main. No utterance or provider answer routing."""
import asyncio
import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from backend.services.finn_v2_tool_adapters.bot_tool_adapter import BotToolAdapter
from backend.services.finn_v2_direct_plan import requested_dimensions, fresh_setup_for_period
from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_read_time_projection import project_read_time_provenance
from backend.tests.test_finn_plan_source_observation import _bot, _status, _reading
from backend.tests.test_finn_plan_observation_context import _prior, _prior_projection

from backend.services.finn_v2_responses_tool_catalog import (
    FinnResponsesToolCatalog, FinnResponsesToolError,
)

DETAIL = "get_active_plan_and_strategy"


def focused(**inputs):
    return FinnResponsesToolCatalog().validate(DETAIL, {
        "asset": "BTC/EUR", "quote_currency": "EUR", "timeframe": None,
        "selection_scope": "single_subject", **inputs,
    })


@pytest.mark.parametrize("asset,quote", [("ADA/USDT", None), ("BTC/EUR", "EUR"),
                                        ("ETH/EUR", "eur"), ("XRP/USDT", "USDT")])
def test_instrument_has_one_canonical_shape_for_the_whole_graph(asset, quote):
    base, counter = asset.split("/")
    supplied = focused(asset=asset, quote_currency=quote)
    assert supplied.inputs == focused(asset=base, quote_currency=counter).inputs
    assert supplied.inputs == {"asset": base, "quote_currency": counter}


@pytest.mark.parametrize("bad", ["BTC/USD", "BTC//EUR", "/EUR", "BTC/EUR/EUR", "BTC/"])
def test_conflicting_or_invalid_pair_cannot_pick_a_parent(bad):
    with pytest.raises(FinnResponsesToolError):
        focused(asset=bad)


def graph():
    setup = dict(setup_id=102, market_id=72, symbol="BTC", pair="BTC/EUR", quote_currency="EUR",
                 timeframe="1D", setup_type="dca", dca_trigger_mode="calendar",
                 pair_identity="verified", dca_frequency="daily")
    strategy = dict(**setup, strategy_id=202, base_amount=105, currency="EUR", saved_amount_mode="fixed")
    bot = asyncio.run(BotToolAdapter().execute_linked_bot(
        bot=_bot(), resolution_source="owner_status"))["data"].model_dump(mode="json")
    _, status = _status(_reading())
    return {"read_active_setup": setup, "read_linked_strategy": strategy, "read_linked_bot": bot,
            "read_bot_status": status.model_dump(mode="json")}


def multi_turn():
    prior, _, _ = _prior()
    exchange = prior.state_json["responses_exchange"]
    exchange["model_owned_read_measurement"]["source_count"] = 10
    inventory = exchange["tool_trace"][0]
    inventory["arguments"].update(asset="BTC", quote_currency="EUR", timeframe="1D",
                                  selection_scope="single_subject", answer_mode="list")
    detail = dict(name=DETAIL, arguments=dict(asset="BTC", quote_currency="EUR",
                                             timeframe="1D", selection_scope="single_subject"),
                  status="completed", result={"status": "completed", "results": [
                      dict(scope=scope, status="completed", data=data,
                           source="bot_configs" if scope == "read_bot_status" else "plans")
                      for scope, data in graph().items()]})
    from backend.schemas.finn_v2_evidence_schema import LatestReportData, ReviewHistoryData
    decisions = ReviewHistoryData(latest_bot_decisions=[dict(
        bot_id=28, decision_setup_id=102, decision_strategy_id=202, decision_market_id=72,
        pair="BTC/EUR", bot_pair_bound=True, is_live=False, action="hold"
    )]).model_dump(mode="json")
    args = dict(asset="BTC/EUR", timeframe=None)
    read = FinnResponsesToolCatalog().validate("get_decision_history", args)
    assert set(read.read_tools) == {"read_review_history", "read_latest_report"}
    report = LatestReportData(report_type="daily", symbol="BTC").model_dump(mode="json")
    payloads = {"read_review_history": decisions, "read_latest_report": report}
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run-1")

    async def execute(tool_name, selector, **kwargs):
        return SimpleNamespace(result=deepcopy(payloads[tool_name]),
            success=True, source="reports", availability="available", freshness_status="fresh",
            error_codes=[], asset=None, selector=selector)

    reader.reads.execute_tool = AsyncMock(side_effect=execute)
    result = asyncio.run(reader(read))
    assert {row["scope"] for row in result["results"]} == set(read.read_tools)
    assert result["results"][0]["scope"] == "read_review_history"
    history = dict(name=read.name, status=result["status"], arguments=args, result=result)
    exchange["tool_trace"] = [inventory, history, detail]
    return prior, inventory, history, detail


def test_corroboration_requires_all_sources_to_bind_one_subject():
    prior, inventory, history, detail = multi_turn()
    subject = _prior_projection(prior)
    assert subject
    rows = history["result"]["results"]
    report = rows[1]
    report["data"]["best_setup"] = {"setup_id": 108, "name": "unrelated"}
    assert _prior_projection(prior) == subject
    rows.reverse()
    assert _prior_projection(prior) == subject
    rows.reverse()
    assert requested_dimensions(focused()) == ("BTC/EUR", None)
    assert requested_dimensions(focused(reference="previous_response")) == ("BTC/EUR", None)
    assert requested_dimensions(focused(reference="current_request")) == ("BTC/EUR", None)
    assert requested_dimensions(focused(timeframe="4H")) == ("BTC/EUR", "4H")
    assert requested_dimensions(focused(timeframe="1D", asset="BTC", quote_currency=None)) is None
    assert requested_dimensions(focused(timeframe="1D", setup_name="Alternate")) is None
    for target, key, wrong in (
        (inventory["arguments"], "selection_scope", "collection"),
        (history["arguments"], "asset", "ETH/EUR"),
        (history["arguments"], "asset", "BTC"),
        (history["result"]["results"][0], "status", "unavailable"),
        (history["result"]["results"][0], "availability", "partial"),
        (history["result"]["results"][0], "freshness", "stale"),
        (history["result"]["results"][1], "scope", "read_review_history"),
        (history["result"]["results"][1], "status", "unavailable"),
        (history["result"]["results"][1], "availability", "partial"),
        (history["result"]["results"][0], "data", {}),
        (history["result"]["results"][0]["data"], "latest_bot_decisions", []),
        (history["result"]["results"][0]["data"]["latest_bot_decisions"][0], "bot_id", 99),
        (history["result"]["results"][0]["data"]["latest_bot_decisions"][0], "decision_setup_id", None),
        (history["result"]["results"][0]["data"]["latest_bot_decisions"][0], "decision_strategy_id", 206),
        (history["result"]["results"][0]["data"]["latest_bot_decisions"][0], "decision_market_id", 100),
        (detail["result"]["results"][0]["data"], "timeframe", "4H"),
        (detail["result"]["results"][3]["data"], "is_live", True),
        (detail["result"]["results"][2]["data"], "strategy_id", 222),
        (detail, "name", inventory["name"]),
    ):
        old = target[key]
        target[key] = wrong
        assert _prior_projection(prior) is None, key
        target[key] = old


def owner_setup(**attrs):
    return {**dict(id=102, user_id=7, symbol="BTC", timeframe="1D", quote_currency="EUR",
                   market_asset_symbol="BTC", market_id=72, market_active=True, venue="fixture"), **attrs}


@pytest.mark.parametrize("sibling", [dict(id=205), dict(market_id=None), dict(market_active=False),
                                     dict(user_id=8), dict(venue=None)])
def test_no_default_parent_for_partial_or_duplicate_market(sibling):
    repo = SimpleNamespace(get_user_setups=AsyncMock(return_value=[owner_setup(), owner_setup(**sibling)]))
    assert asyncio.run(fresh_setup_for_period(repo, owner=7, pair="BTC/EUR", period="1D")) is None
    repo.get_user_setups.assert_awaited_once_with(7)


@pytest.mark.parametrize("drift", ["none", "stale", "bot", "strategy", "environment", "measurement", "other_parent"])
def test_real_executor_selects_only_the_fresh_graph_or_withholds_it(drift):
    prior, _, _, _ = multi_turn()
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run")
    assert _prior_projection(prior)
    data = graph()
    _, state = _status(_reading(
        observed_at=datetime(2026, 12, 31, 8, 11, tzinfo=timezone.utc),
        unbound_paper_at=datetime(2026, 12, 28, 8), unbound_paper_side="sell",
        fill_state="unverified", preceding_verified_state="filled", preceding_verified_side="buy",
        preceding_verified_at=datetime(2026, 12, 27, 8, tzinfo=timezone.utc)))
    data["read_bot_status"] = state.model_dump(mode="json")
    if drift == "bot":
        data["read_bot_status"]["bot_id"] += 1
    if drift == "strategy":
        data["read_linked_strategy"]["strategy_id"] += 1
    if drift == "environment":
        data["read_bot_status"]["is_live"] = True
    if drift == "measurement":
        data["read_bot_status"].update(read_at=None, read_basis="adapter_only")

    async def execute(tool_name, selector, **kwargs):
        assert selector["setup_id"] == cohort[1]["id"]
        return SimpleNamespace(result=deepcopy(data.get(tool_name, {})),
            success=True, source="bot_configs" if tool_name == "read_bot_status" else "plans",
            availability="available", freshness_status="stale" if drift == "stale" else "fresh",
            error_codes=[], asset=None, selector=selector)

    reader.reads.execute_tool = AsyncMock(side_effect=execute)
    cohort = [owner_setup(id=107, timeframe="4H"), owner_setup(id=108 if drift == "other_parent" else 102)]
    with patch("backend.infrastructure.repositories.setup_repository.SetupRepository.get_user_setups",
               new=AsyncMock(return_value=cohort)) as query:
        bundle = asyncio.run(reader(focused(timeframe="1D")))
    query.assert_awaited_once_with(7)
    if drift != "none":
        assert bundle["status"] == "unavailable" and not bundle["results"]
        assert reader.reads.execute_tool.await_count >= 4
        return
    projected = project_read_time_provenance(bundle)
    row = next(item for item in projected["results"] if item["scope"] == "read_bot_status")
    assert row["data"]["read_clock"]["amsterdam"] == "2026-12-31 09:11:00 CET"
    assert row["data"]["last_execution"]["coverage"] == "unavailable"
    assert row["data"]["latest_attested_booking"]["booking_clock"]["zone_verified"]
    assert row["data"]["latest_attested_booking"]["side"] == "buy"
    assert row["data"]["latest_attested_booking"]["booking_clock"]["amsterdam"] == "2026-12-27 09:00:00 CET"
    posting = row["data"]["paper_bot_booking"]
    assert posting["environment"] == "paper" and posting["attribution"] == "bot_market_only_no_decision"
    assert posting["booking_clock"]["zone_verified"] is False
    assert posting["booking_clock"]["recorded_date"] == "2026-12-28"
    assert posting["booking_clock"].get("utc") is None
    assert "latest_attested_booking" in projected["bot_observation_scope"]


@pytest.mark.parametrize("period,two,reference", [
    ("1D", True, "current_request"), (None, False, "current_request"),
    (None, True, "current_request"), (None, True, "previous_response"),
])
def test_followup_direct_provider_frame_is_fresh_and_never_uses_history_to_target(period, two, reference, monkeypatch):
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.services.finn_v2_run_service import _native_read_reference

    prior, _, _, _ = multi_turn()
    subject = _prior_projection(prior)
    assert subject
    previous = _native_read_reference(prior)
    previous.update(read_focus_is_immediate=True, verified_setup_subject={
        "subject_origin": "owner_graph_current", "owner_id": 7, "conversation_id": "one",
        "source_run_id": "run-1", "symbol": "BTC", "quote_currency": "EUR", "pair": "BTC/EUR",
        "setup_id": 102, "bot_id": 28, "strategy_id": 202, "is_live": False})
    typed = dict(asset="BTC/EUR", quote_currency="EUR", selection_scope="single_subject",
                 timeframe=period, reference=reference)
    provider = AsyncMock(side_effect=[
        SimpleNamespace(id="r1", status="completed", output_text="", output=[
            SimpleNamespace(type="function_call", call_id="read-1", name=DETAIL, arguments=json.dumps(typed))]),
        SimpleNamespace(id="r2", status="completed", output_text="Exact origineel.", output=[]),
    ])
    front = FinnResponsesFrontDoor(client=SimpleNamespace(responses=SimpleNamespace(create=provider)),
                                   session=object(), user_id=7, run_id="run-2",
                                   conversation_id="one", model_led_coach=True)
    data = graph()
    from backend.services import finn_v2_freshness_service as clocks
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return observed.astimezone(tz)

    observed = Clock(2026, 12, 31, 8, 41, tzinfo=timezone.utc)
    monkeypatch.setattr(clocks, "datetime", Clock)
    service = FinnV2ToolExecutionService(object())
    service.flags = SimpleNamespace(
        is_tool_registry_enabled=lambda: True, is_tool_registry_readonly=lambda: True,
        is_tool_call_logging_enabled=lambda: False, should_run_block3_shadow=lambda _: False,
    )
    service.runs.get_by_id_for_user = AsyncMock(return_value=SimpleNamespace(
        id="run-2", trace_id="run-trace", message="", status="collecting"))
    service.resolver.enrich_tool_selector_from_message = AsyncMock(side_effect=lambda selector, **kw: selector)
    service._ensure_bot = AsyncMock(return_value={"bot": dict(_bot(), is_active=True)})
    service.bot_adapter.repository = SimpleNamespace(
        get_latest_bot_decision=AsyncMock(return_value=None),
        get_plan_execution_observation=AsyncMock(return_value=_reading(
            observed_at=observed, is_active=True, last_run=observed - timedelta(days=3),
            fill_state="unverified")))
    data["read_linked_bot"]["is_active"] = True

    async def execute(tool_name, selector, **kwargs):
        assert selector["setup_id"] == 102
        if tool_name == "read_bot_status":
            result = await service.execute_tool(tool_name=tool_name, selector=selector, **kwargs)
            assert result.success and result.availability == "available" and result.freshness_status == "fresh"
            return result
        return SimpleNamespace(result=deepcopy(data.get(tool_name, {})),
            success=True, source="bot_configs" if tool_name == "read_bot_status" else "plans",
            availability="available", freshness_status="fresh", error_codes=[], asset=None, selector=selector)

    front.reads.reads.execute_tool = AsyncMock(side_effect=execute)
    message = "Hoe actueel zijn de opgeslagen gegevens op BTC/EUR?"
    with patch("backend.infrastructure.repositories.setup_repository.SetupRepository.get_user_setups",
               new=AsyncMock(return_value=([owner_setup(id=107, timeframe="4H")] if two else [])
                                    + [owner_setup()])) as lookup:
        result = asyncio.run(front.run(
            message=message, instructions=front._model_led_instructions("nl"),
            conversation_context={}, verified_asset=None, locale="nl", proposal_capability=False,
            previous_response=previous, preceding_observation=subject,
            native_entry_snapshot=dict(owner_user_id=7, conversation_id="one", run_id="run-2",
                                       immediate_preceding_run_id="run-1", message=message),
        ))
    lookup.assert_awaited_once_with(7)
    assert result.response.text == "Exact origineel." and provider.await_count == 2
    assert "same_plan_history" not in repr(provider.await_args_list[0].kwargs["input"])
    offered, = [item for item in provider.await_args_list[0].kwargs["tools"] if item.get("name") == DETAIL]
    assert "timeframe" in offered["parameters"]["properties"]
    frame, = [item for item in provider.await_args.kwargs["input"] if item.get("type") == "function_call_output"]
    evidence = json.loads(frame["output"])
    if two and not period:
        # No default chosen, no expired decision context. Give Main current
        # chart coordinates before any choice about a subsequent detail READ.
        front.reads.reads.execute_tool.assert_not_awaited()
        assert evidence["reason"] == "ambiguous_saved_plan"
        assert {it["timeframe"] for it in evidence["current_owner_chart_options"]} == {"4H", "1D"}
        assert "same_plan_history" not in evidence
        return
    scopes = {row["scope"]: row["data"] for row in evidence["results"]}
    status = scopes["read_bot_status"]
    assert status["operational_status"] == "active"
    assert status["read_clock"]["amsterdam"] == "2026-12-31 09:41:00 CET"
    assert not status.get("latest_attested_booking") and not status.get("paper_bot_booking")
    assert status["last_run_clock"]["amsterdam"] == "2026-12-28 09:41:00 CET"
    assert status["last_execution"]["coverage"] == "unavailable"
    assert evidence["same_plan_history"]["previous_observation"]["operational_status"] == "paused"


@pytest.mark.parametrize("reference", ["current_request", "previous_response", None])
def test_no_period_call_never_inherits_a_parent_or_loses_owner_feedback(reference):
    # Same ordinary Main input with no period. Even a confirmed previous owner
    # read cannot break a tie between two current charts on this market.
    reader = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run")
    reader.reads.execute_tool = AsyncMock(side_effect=AssertionError("no first-row selection"))
    siblings = [owner_setup(id=107, timeframe="4H", setup_type="swing"),
                owner_setup(setup_type="dca")]
    with patch("backend.infrastructure.repositories.setup_repository.SetupRepository.get_user_setups",
               new=AsyncMock(return_value=siblings)):
        result = asyncio.run(reader(focused(reference=reference)))
    assert result["status"] == "unavailable" and not result["results"]
    assert result["current_owner_chart_options"] == [
        {"timeframe": "4H", "setup_type": "swing"}, {"timeframe": "1D", "setup_type": "dca"}]
    assert "setup_id" not in repr(result)
    reader.reads.execute_tool.assert_not_awaited()


def test_single_market_needs_no_chart_guess_and_unverified_sibling_defeats_it():
    query = AsyncMock(return_value=[owner_setup(), owner_setup(id=139, quote_currency="USD")])
    store = SimpleNamespace(get_user_setups=query)
    async def lookup():
        options = []
        current = await fresh_setup_for_period(store, owner=7, pair="BTC/EUR", period=None, options=options)
        assert current["id"] == 102 and not options
        query.return_value.append(owner_setup(id=183, market_id=None, timeframe="2H"))
        assert await fresh_setup_for_period(store, owner=7, pair="BTC/EUR", period=None, options=options) is None
        assert not options
    asyncio.run(lookup())


@pytest.mark.parametrize("changes", [dict(_clicked_setup_id=103), dict(_selected_feed_setup_id=108),
                                      dict(strategy_id=552), dict(bot_id=721), dict(setup_id=101),
                                      dict(reference="previous_confirmed_action"), dict(setup_name="Another")])
def test_explicit_parent_has_its_own_selector_and_cannot_use_the_period_reader(changes):
    from dataclasses import replace
    target = focused(timeframe="1D")
    assert requested_dimensions(replace(target, inputs={**target.inputs, **changes})) is None
