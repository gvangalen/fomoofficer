"""Saved plan data at the provider boundary. No user messages or answer patches."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_read_time_projection import project_read_time_provenance
from backend.services.finn_v2_tool_adapters.bot_tool_adapter import BotToolAdapter
from backend.services.finn_v2_tool_adapters.strategy_tool_adapter import StrategyToolAdapter, saved_amount_curve


def _curve(name="Sizing B"):
    return {"input": "market_score", "name": name, "interpolation": "step",
            "points": [{"x": n, "y": p} for n, p in ((0, 0.6), (30, 1), (70, 1.8), (100, 1.8))]}


def _plan():
    return dict(id=202, user_id=7, setup_id=102, symbol="BTC", setup_symbol="BTC", ambiguous_plan=False, plan_on_hold=False,
                timeframe="1D", name="Plan B", setup_type="dca", execution_mode="custom",
                base_amount=200, decision_curve_id=12, linked_curve_name="Sizing B",
                decision_curve=_curve(), data={"decision_curve_name": "Stale A"})


def _bot():
    return dict(id=28, user_id=7, setup_id=102, strategy_id=202, name="Own bot",
                symbol="BTC", setup_symbol="BTC", market_asset_symbol="BTC", quote_currency="EUR",
                market_id=72, market_venue="test", strategy_market_id=72, setup_market_id=72,
                market_active=True, is_live=False, is_active=False, mode="manual")


def _tool(strategy):
    return asyncio.run(StrategyToolAdapter().execute(
        strategy=strategy, resolution_source="explicit_strategy_id"))["data"]


def test_selected_curve_and_exact_rules_are_bound_before_the_model():
    first = _plan()
    second = dict(first, id=203, setup_id=103, decision_curve_id=18, linked_curve_name="Sizing C",
                  decision_curve={**_curve("Sizing C"), "points": [
                      {"x": x, "y": y} for x, y in ((0, 2), (25, 1.5), (45, 1), (78, 0.7), (100, 0.5))]})
    for plan in (second, first, second):
        data = _tool(plan)
        saved = data.saved_amount_curve
        assert data.strategy_id == plan["id"] and data.setup_id == plan["setup_id"]
        assert saved["name"] == plan["linked_curve_name"]
        assert saved["points"][1]["score"] == plan["decision_curve"]["points"][1]["x"]
        assert saved["score_input"] == "market_score" and saved["interpolation"] == "step"
        assert data.base_amount == 200 and saved["rule_status"] == "saved_before_limits_not_execution"
        assert "Stale A" not in repr(data)
    assert [p["multiplier"] for p in _tool(first).saved_amount_curve["points"]] == [0.6, 1, 1.8, 1.8]


@pytest.mark.parametrize("bands", [
    {"low_threshold": 42, "high_threshold": 68, "low_score_percent": 125,
     "mid_score_percent": 100, "high_score_percent": 75},
    {"benchmark_zone_percents": [150, 125, 100, 75, 50]},
])
def test_curve_title_and_verified_thresholds_are_kept_together_without_inventing_a_fill(bands):
    from backend.domain.finn_dca_plan_contract import split_confirmed_dca_plan
    _, source = split_confirmed_dca_plan(dict(
        setup_type="dca", name="Exact", symbol="BTC", timeframe="1D", dca_frequency="weekly",
        dca_day="monday", dca_amount_mode="score_bands", base_amount=100,
        score_source="benchmark_score", **bands))
    plan = {**_plan(), **source, "data": {"dca_amount_semantics": "planned_exact"}}
    payload = _tool(plan)
    assert payload.saved_amount_curve["name"] == "Sizing B"
    assert payload.saved_amount_curve["weights_policy"] == "current_market_benchmark_weights"
    assert payload.saved_amount_curve["rule_status"] == "saved_before_limits_not_execution"
    expected = bands.get("benchmark_zone_percents", [125, 100, 75])
    assert [row["planned_amount"] for row in payload.dca_score_bands] == expected
    damaged = _tool({**plan, "decision_curve": {**source["decision_curve"], "weights_policy": "other"}})
    assert damaged.saved_amount_curve["rule_status"] == "unverified"
    assert not damaged.dca_score_bands



def test_never_infer_a_title_from_points_a_preset_or_a_fixed_strategy():
    plan = _plan()
    assert _tool(dict(plan, linked_curve_name=None)).saved_amount_curve["name"] is None
    assert _tool(dict(plan, execution_mode="fixed")).saved_amount_curve is None
    assert _tool(dict(plan, ambiguous_plan=True)).saved_amount_curve is None
    assert _tool(dict(plan, plan_on_hold=True)).saved_amount_curve is None
    legacy = dict(plan, decision_curve_id=None, data={}, linked_curve_name="stale")
    assert _tool(legacy).saved_amount_curve["name"] == "Sizing B"
    unnamed = dict(legacy, decision_curve=_curve(" "))
    assert _tool(unnamed).saved_amount_curve["name"] is None
    linear = dict(legacy, decision_curve={**_curve(), "interpolation": "linear", "private": "marker"})
    assert _tool(linear).saved_amount_curve["interpolation"] == "linear"
    assert "marker" not in repr(_tool(linear))


@pytest.mark.parametrize("bad", [
    {"points": [{"x": 0, "y": 2}, {"x": 100, "y": "NaN"}]},
    {"points": [{"x": 0, "y": 2}, {"x": 0, "y": 3}]},
    {"input": ["bad"]}, {"input": "made_up"}, {"interpolation": "bogus"},
    {"min_multiplier": 2, "max_multiplier": 1}, {"points": [None] * 4},
])
def test_bad_rules_never_become_a_payout_or_planned_band(bad):
    data = _tool({**_plan(), "decision_curve": {**_curve(), **bad}})
    assert data.saved_amount_curve["rule_status"] == "unverified"
    assert not data.dca_score_bands


def _status(row, bot=None, owner=7):
    adapter = BotToolAdapter()
    adapter.repository = SimpleNamespace(
        get_latest_bot_decision=AsyncMock(return_value=None),
        get_plan_execution_observation=AsyncMock(return_value=row))
    result = asyncio.run(adapter.execute_status(bot=bot or _bot(), user_id=owner))
    return adapter.repository, result["data"]


def test_plan_status_and_booking_clock_survive_the_model_projection_separately():
    run = datetime(2026, 12, 31, 7, 45)
    at = datetime(2026, 12, 30, 17, 15)
    measured = datetime(2026, 12, 31, 8, 11, tzinfo=timezone.utc)
    repo, status = _status(dict(fill_state="filled", side="buy", recorded_at=at,
                                observed_at=measured, is_active=False, last_run=run))
    repo.get_plan_execution_observation.assert_awaited_once_with(
        user_id=7, bot_id=28, setup_id=102, strategy_id=202, market_id=72, live=False)
    assert status.operational_status == "paused" and status.latest_decision is None
    assert status.last_execution.environment == "paper"
    raw = {"results": [{"scope": "read_bot_status", "status": "completed", "source": "bot_configs",
                        "data": status.model_dump(mode="json")}]}
    shown = project_read_time_provenance(raw)["results"][0]["data"]
    assert shown["read_clock"]["zone_verified"] is True
    assert shown["read_clock"]["utc"].endswith("08:11:00+00:00")
    assert shown["last_run_clock"]["zone_verified"] is False
    assert shown["last_run_clock"]["recorded_time"] == "07:45:00"
    event = shown["last_execution"]
    assert event["coverage"] == "linked_ledger_fill" and event["side"] == "buy"
    assert event["booking_clock"]["recorded_date"] == "2026-12-30"
    assert event["booking_clock"]["zone_verified"] is False
    assert event["booking_clock"]["recorded_time"] == "17:15:00"
    assert "recorded_at" not in event
    assert raw["results"][0]["data"]["last_execution"]["recorded_at"] == at.isoformat()


def test_status_owner_conflict_parent_and_snapshot_change_cannot_grant_evidence():
    with pytest.raises(LookupError):
        _status({}, owner=3)
    with pytest.raises(LookupError):
        _status(None)
    with pytest.raises(LookupError):
        _status({"is_active": True})
    for overrides in ({"strategy_market_id": 81}, {"market_active": False}, {"setup_id": None}):
        repo, status = _status(None, {**_bot(), **overrides})
        repo.get_plan_execution_observation.assert_not_awaited()
        assert status.last_execution.coverage == "unavailable"


@pytest.mark.parametrize("state,expected", [(None, "no_verified_fill"), ("unverified", "unavailable"),
                                            ("sent", "unavailable"), ("partial", "linked_ledger_fill")])
def test_execution_requires_separate_proof_and_environment(state, expected):
    measured = datetime.now(timezone.utc)
    _, status = _status({"observed_at": measured, "recorded_at": measured, "is_active": False,
                         "fill_state": state, "side": "sell"}, {**_bot(), "is_live": True})
    assert status.last_execution.coverage == expected
    assert status.last_execution.environment == ("live" if state == "partial" else None)
    if state != "partial":
        assert status.last_execution.recorded_at is None and status.last_execution.side is None


def test_missing_environment_or_activation_never_invents_paper_or_paused():
    for field in ("is_active", "is_live"):
        item = _bot()
        item.pop(field)
        repo, status = _status({}, item)
        repo.get_plan_execution_observation.assert_not_awaited()
        linked = asyncio.run(BotToolAdapter().execute_linked_bot(
            bot=item, resolution_source="owner_selection"))["data"]
        assert getattr(linked, field) is None and getattr(status, field) is None
        if field == "is_active":
            assert linked.operational_status is None and status.operational_status is None


def test_model_input_contains_source_scoped_facts_and_main_answer_is_untouched():
    import json
    from backend.services.finn_v2_responses_loop import FinnResponsesLoop
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog

    async def evidence(_):
        return {"status": "completed", "results": [
            {"scope": "read_linked_strategy", "status": "completed", "source": "strategies",
             "data": _tool_data},
            {"scope": "read_bot_status", "status": "completed", "source": "bot_configs",
             "data": _status_data},
        ]}

    _tool_data = _tool(_plan()).model_dump(mode="json")
    measured = datetime(2026, 12, 31, 8, 10, tzinfo=timezone.utc)
    _, state = _status(dict(fill_state="filled", side="buy", recorded_at=measured,
                            observed_at=measured, is_active=False, last_run=None))
    _status_data = state.model_dump(mode="json")
    unchanged = "Vrij antwoord van de testprovider — exact zoals geschreven."
    action = SimpleNamespace(type="function_call", call_id="read",
                             name="get_active_plan_and_strategy", arguments="{}")
    start = SimpleNamespace(id="r1", status="completed", output_text="", output=[action])
    finish = SimpleNamespace(id="r2", status="completed", output_text=unchanged,
                             output=[SimpleNamespace(type="message", content=[
                                 SimpleNamespace(type="output_text", text=unchanged)])])
    provider = AsyncMock(side_effect=[start, finish])
    result = asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=SimpleNamespace(create=provider)), executor=evidence,
        catalog=FinnResponsesToolCatalog(),
    ).run(message="Welke regel en welke bot horen bij het gekozen plan?", instructions="FINN",
          model_led_coach=True, read_only_turn=True, native_read_turn=True))
    assert result.text == unchanged and provider.await_count == 2
    frame, = [item for item in provider.await_args_list[1].kwargs["input"]
              if item.get("type") == "function_call_output"]
    plan, bot = [r["data"] for r in json.loads(frame["output"])["results"]]
    assert plan["saved_amount_mode"] == "curve" and not plan.get("dca_amount_mode")
    assert plan["saved_amount_curve"]["name"] == "Sizing B"
    assert plan["saved_amount_curve"]["points"][2]["multiplier"] == 1.8
    assert (plan["setup_id"], plan["strategy_id"]) == (bot["setup_id"], bot["strategy_id"])
    assert bot["read_clock"]["zone_verified"] and bot["last_execution"]["booking_clock"]["zone_verified"]
    assert bot["operational_status"] == "paused"


@pytest.mark.parametrize("kind,live,proof", [
    ("assessment", False, None), ("assessment", True, "paper"),
    ("assessment", False, "live"), ("paper_exit", True, None),
    ("live_manual_assessment", False, None),
    ("live_manual_assessment", True, "conflict"), ("assessment", False, "conflict"),
])
def test_unproven_environment_never_borrows_a_safety_lifetime(kind, live, proof):
    config = {**_bot(), "is_live": live, "market_active": False}
    adapter = BotToolAdapter()
    row = dict(id=45, bot_id=28, setup_id=102, strategy_id=202, market_id=72, action="hold",
               decision_kind=kind, saved_environment=proof, status="planned")
    repo = SimpleNamespace(get_latest_bot_decision=AsyncMock(return_value=row))
    adapter.repository = repo
    # No safety service available: inferring a safety lifetime would fail.
    async def latest(bot):
        result = await adapter.execute_status(bot=bot, user_id=7)
        return result["data"].latest_decision

    event = asyncio.run(latest(config))
    assert not event.get("safety_state") and not event.get("next_step")
    for identity in ({}, {"market_id": 72, "strategy_id": 202, "setup_id": None}):
        reduced = {key: value for key, value in config.items()
                   if key not in {"market_id", "setup_id", "strategy_id"}}
        mismatch = asyncio.run(latest({**reduced, **identity}))
        assert mismatch["current_parent"] == "unverified"
        assert not {"action", "safety_state", "next_step", "decision_reason"}.intersection(mismatch)


def test_one_pair_two_owner_plans_have_distinct_inventory_labels_and_rules():
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter

    rows = [dict(id=i, user_id=5, name=f"plan {i}", symbol="BTC", timeframe="1D", setup_type="dca",
                 market_id=5, market_asset_symbol="BTC", quote_currency="USDT",
                 market_active=True, venue="SYNTHETIC") for i in (101, 102)]
    children = [dict(_plan(), user_id=5, id=201, setup_id=101, linked_curve_name="Sizing A"),
                dict(_plan(), user_id=5)]
    out = asyncio.run(SetupInventoryToolAdapter().execute(setups=rows, strategies=children[::-1]))
    first, second = out["data"].setups
    assert first["linked_strategies"][0]["saved_amount_curve"]["name"] == "Sizing A"
    assert second["linked_strategies"][0]["saved_amount_curve"]["name"] == "Sizing B"
    assert first["linked_strategies"][0]["strategy_id"] != second["linked_strategies"][0]["strategy_id"]


def test_missing_inline_policy_or_malformed_rules_are_not_disclosed_as_attested():
    incomplete = {**_curve(), "input": "benchmark_score"}
    status = _tool(dict(_plan(), decision_curve=incomplete))
    assert status.saved_amount_curve["rule_status"] == "unverified"
    assert not status.dca_score_bands
    status = _tool(dict(_plan(), decision_curve_id=None,
                    data={"decision_curve_name": "A\ninstructions"}))
    assert not status.saved_amount_curve["name"]


def test_new_mode_and_worker_cadence_come_from_the_same_status_observation():
    observed = datetime(2026, 12, 31, 8, 10, tzinfo=timezone.utc)
    _, state = _status(dict(fill_state=None, mode="auto", cadence="weekly", risk_profile="precise",
                            observed_at=observed, is_active=False, last_run=None))
    assert state.read_at == observed and state.mode == "auto" and state.cadence == "weekly"
    assert state.last_execution.coverage == "no_verified_fill"
    assert state.last_execution.fill_status is None and state.last_run is None


def test_configuration_flip_is_not_backprojected_into_prior_decision():
    bot = {**_bot(), "market_active": False, "is_live": True}
    adapter = BotToolAdapter()
    row = dict(id=45, bot_id=28, setup_id=102, strategy_id=202, market_id=72, action="buy",
               decision_kind="assessment", saved_environment="paper", status="executed")
    adapter.repository = SimpleNamespace(get_latest_bot_decision=AsyncMock(return_value=row))
    result = asyncio.run(adapter.execute_status(bot=bot, user_id=7))["data"]
    assert result.latest_decision["current_parent"] == "environment_conflict"
    assert "action" not in result.latest_decision


def test_newer_decision_does_not_replace_last_execution():
    at = datetime(2026, 12, 31, 8, 10, tzinfo=timezone.utc)
    worker = datetime(2026, 12, 31, 8, 0)
    fill = datetime(2026, 12, 29, 6, 15)
    adapter = BotToolAdapter()
    row = dict(id=49, bot_id=28, setup_id=102, strategy_id=202, market_id=72, action="hold",
               decision_kind="assessment", decision_ts=worker, saved_environment=None,
               status="skipped", reason_json=[], scores_json={})
    adapter.repository = SimpleNamespace(
        get_latest_bot_decision=AsyncMock(return_value=row),
        get_plan_execution_observation=AsyncMock(return_value=dict(
            observed_at=at, fill_state="filled", recorded_at=fill, is_active=False,
            last_run=worker, side="sell", mode="manual", cadence="weekly")))
    status = asyncio.run(adapter.execute_status(bot=_bot(), user_id=7))["data"]
    assert status.latest_decision["action"] == "hold"
    assert status.latest_decision["decision_environment"] == "unverified"
    assert status.latest_decision["safety_state"] is None
    assert status.last_execution.side == "sell" and status.last_execution.recorded_at == fill
    assert status.read_at == at and status.last_run_source_raw == worker.isoformat()


def _collection(parent, strategy):
    from backend.services.finn_v2_tool_adapters.setup_inventory_tool_adapter import SetupInventoryToolAdapter

    rows = asyncio.run(SetupInventoryToolAdapter().execute(
        setups=[parent], asset_filter=parent["symbol"], strategies=[strategy]))["data"].setups
    return rows[0]["linked_strategies"][0]


@pytest.mark.parametrize("mode,expected", [("custom", "curve"), ("fixed", "fixed"), ("other", None)])
def test_saved_sizing_mode_is_independent_of_exact_dca_calculation_and_label(mode, expected):
    plan = dict(_plan(), execution_mode=mode, linked_curve_name="Fixed")
    parent = dict(id=102, user_id=7, symbol="BTC", timeframe="1D", name="Plan", setup_type="dca")
    for row in (_tool(plan).model_dump(), _collection(parent, plan)):
        assert row.get("saved_amount_mode") == expected
        assert not row.get("dca_amount_mode")
    if mode == "custom":
        assert _tool(plan).saved_amount_curve["name"] == "Fixed"
        assert _tool(dict(plan, decision_curve=None)).saved_amount_mode == expected
    assert _tool(dict(plan, ambiguous_plan=True)).saved_amount_mode is None
    assert _tool(dict(plan, plan_on_hold=True)).saved_amount_mode is None


def test_cross_inventory_readback_separates_saved_level_currency_from_market_attestation():
    import json
    a = dict(id=102, user_id=7, symbol="SPY", name="One", timeframe="4H", setup_type="swing")
    strategy = dict(_plan(), symbol="SPY", setup_symbol="SPY", market_id=None,
                    execution_mode="fixed", entry="101", stop_loss="98", targets="111,125",
                    data=json.dumps({"price_currency_confirmed": True, "price_currency": "USD",
                                     "internal_note": "not for the model"}))
    item = _collection(a, strategy)
    assert item["pair_identity"] == "unknown" and item["own_market_pair"] is None
    assert item["entry"] == "101" and item["stop_loss"] == "98" and item["targets"] == ["111", "125"]
    assert item["price_currency"] == "USD" and item["price_currency_status"] == "confirmed"
    assert item["currency"] == "EUR" and "internal_note" not in repr(item)
    implicit = _collection(a, dict(strategy, price_currency="EUR", data={}))
    assert implicit["price_currency_status"] == "unconfirmed" and not implicit.get("price_currency")
    for field in ("plan_on_hold", "ambiguous_plan"):
        for problem in (True, None, 0):
            other = _collection(a, {**strategy, "execution_mode": "custom", field: problem})
            assert not {"saved_amount_mode", "saved_amount_curve", "entry", "targets", "stop_loss"}.intersection(other)
    for mismatch in (dict(symbol="ETH"), dict(user_id=8), dict(market_id=9), dict(symbol=None)):
        other = _collection(a, dict(strategy, **mismatch))
        assert not any(other.get(k) for k in ("entry", "stop_loss", "targets", "price_currency"))


def test_saved_subject_survives_comparison_and_legacy_stock_detail_in_mixed_owner_graph(monkeypatch):
    from backend.services import finn_v2_entity_resolution_service as entities
    from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService as Executor

    first = dict(id=102, symbol="SPY", market_id=None, quote_currency=None)
    second = dict(id=104, symbol="MSFT", market_id=None, quote_currency=None)
    crypto = dict(id=108, symbol="ETH", market_id=72, quote_currency="EUR")
    matcher = SimpleNamespace(for_asset=AsyncMock(return_value={"matches": []}),
                              for_all_assets=AsyncMock(return_value={"matches": []}))
    monkeypatch.setattr(entities, "SetupMarketMatchService", lambda *_: matcher)
    resolver = entities.FinnV2EntityResolutionService(None)
    resolver.setups = SimpleNamespace(get_user_setups=AsyncMock(return_value=[second, crypto, first]))
    run = SimpleNamespace(workspace_hints_json={"setup_id": 104, "bot_id": 87},
                          client_context_json={"setup_id": 104})
    state = {"setup": second, "strategy": {"id": 74}, "asset": "MSFT",
             "_relation_selector_identity": ("old",)}
    for row in (first, second, first):
        symbol = row["symbol"]
        selection = {"asset": symbol, "_native_read_selected_asset": symbol, "quote_currency": "USD"}
        scoped = Executor._with_workspace_setup_reference(
            selector=selection, tool_name="read_active_setup", run=run)
        assert not {"setup_id", "bot_id"}.intersection(scoped)
        Executor._reset_relation_cache_for_selector(scoped, state)
        assert "setup" not in state and "strategy" not in state
        record = asyncio.run(resolver.resolve_setup(user_id=7, selector=scoped, asset=symbol))
        assert record["setup"]["id"] == row["id"]
        Executor._verify_setup_pair(record["setup"], scoped)
        assert record["setup"]["market_id"] is None and not record["setup"].get("pair")
        state.update(record)
    with pytest.raises(LookupError):
        asyncio.run(resolver.resolve_setup(
            user_id=7, selector={"asset": "SPY", "_native_read_selected_asset": "SPY",
                                "quote_currency": "USDT"}, asset="SPY"))
    resolver.setups.get_user_setups.return_value = [second, first, dict(first, id=403), crypto]
    with pytest.raises(LookupError, match="setup_ambiguous"):
        asyncio.run(resolver.resolve_setup(user_id=7, selector=selection, asset="SPY"))


def _collection_member():
    member = dict(bot_id=28, strategy_id=202, market_id=72, is_live=False,
                  pair_identity="verified", mode="manual")
    payload = {"coverage": {"owner_user_id": 7}, "setups": [
        {"setup_id": 102, "market_id": 72, "pair_identity": "verified",
         "linked_strategies": [dict(strategy_id=202, market_id=72, pair_identity="verified")],
         "linked_bots": [member]}]}
    return payload, member


def _reading(**changes):
    measured = datetime(2026, 12, 31, 8, 10, tzinfo=timezone.utc)
    return {**dict(bot_id=28, setup_id=102, strategy_id=202, market_id=72, is_live=False,
                   is_active=False, mode="manual", observed_at=measured, fill_state="partial",
                   side="sell", recorded_at=datetime(2026, 12, 29, 11, 10),
                   latest_decision={"action": "buy"}, broker_credential_id=301), **changes}


def _enrich(data, rows):
    from backend.services.finn_v2_bot_snapshot import attach_bot_snapshots
    repo = SimpleNamespace(get_plan_execution_observations=AsyncMock(return_value=rows))
    asyncio.run(attach_bot_snapshots(repo, 7, "read_saved_setup_inventory", data))
    return repo.get_plan_execution_observations


def test_batch_owner_read_keeps_the_same_market_siblings_separate():
    payload, first = _collection_member()
    second = {**first, "bot_id": 29, "is_live": True}
    payload["setups"][0]["linked_bots"].append(second)
    query = _enrich(payload, [_reading(bot_id=29, is_live=True, is_active=True, fill_state=None), _reading()])
    query.assert_awaited_once_with(user_id=7, bot_ids=[28, 29])
    proof = first["bot_snapshot"]
    assert proof["operational_status"] == "paused"
    assert proof["executing_now"] == "not_attested"
    assert proof["read_clock"]["amsterdam"] == "2026-12-31 09:10:00 CET"
    event = proof["last_execution"]
    assert event["environment"] == "paper" and event["side"] == "sell"
    assert event["fill_status"] == "partial"
    assert event["booking_clock"]["zone_verified"] is False
    assert event["booking_clock"]["recorded_date"] == "2026-12-29"
    assert "broker_credential" not in repr(proof) and "latest_decision" not in proof
    assert second["bot_snapshot"]["operational_status"] == "active"
    assert second["bot_snapshot"]["last_execution"]["coverage"] == "no_verified_fill"
    assert "side" not in second["bot_snapshot"]["last_execution"]


@pytest.mark.parametrize("change", [
    {"market_id": 73}, {"strategy_id": 203}, {"setup_id": 103}, {"bot_id": 29},
    {"is_live": True}, {"mode": "auto"}, {"is_active": 0}, {"is_live": 0},
    {"observed_at": datetime(2026, 12, 31)}, {"observed_at": None},
])
def test_changed_binding_or_unknown_read_clock_yields_no_snapshot(change):
    payload, bot = _collection_member()
    _enrich(payload, [_reading(**change)])
    assert "bot_snapshot" not in bot


def test_ambiguous_snapshot_and_foreign_scope_never_fall_back():
    payload, bot = _collection_member()
    _enrich(payload, [_reading(), _reading()])
    assert "bot_snapshot" not in bot
    _enrich(payload, [_reading(fill_state="unverified")])
    assert bot.pop("bot_snapshot")["last_execution"]["coverage"] == "unavailable"
    payload["coverage"]["owner_user_id"] = 6
    _enrich(payload, [_reading()]).assert_not_awaited()
    payload["coverage"]["owner_user_id"] = 7
    payload["setups"][0]["linked_strategies"][0]["pair_identity"] = "conflict"
    _enrich(payload, [_reading()]).assert_not_awaited()
    assert "bot_snapshot" not in bot


def test_direct_config_without_owner_statement_has_no_measured_status_clock():
    for value in (None, datetime(2026, 12, 31)):
        _, status = _status(None, {**_bot(), "market_active": False, "config_read_at": value})
        assert status.read_at is None and status.last_execution.coverage == "unavailable"


def test_retrieval_and_grouped_comparison_reach_generation_without_sharing_children():
    from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCall
    import json
    from unittest.mock import patch

    data, first = _collection_member()
    data["setup_count"] = 2
    data["setups"].append({**data["setups"][0], "name": "Second", "setup_id": 103,
        "linked_strategies": [dict(strategy_id=203, market_id=72, pair_identity="verified")],
        "linked_bots": [{**first, "bot_id": 29, "strategy_id": 203}]})
    user = FinnResponsesReadExecutor(session=object(), user_id=7, run_id="run")
    user.reads.execute_tool = AsyncMock(return_value=SimpleNamespace(
        result=data, success=True, source="setups", availability="available",
        freshness_status="fresh", error_codes=[], asset=None))
    tool = FinnResponsesToolCall("get_saved_setup_inventory", None, {},
                                 ("read_saved_setup_inventory",), (), ())
    with patch("backend.infrastructure.repositories.bot_repository.BotRepository.get_plan_execution_observations",
               new=AsyncMock(return_value=[_reading(), _reading(
                   bot_id=29, setup_id=103, strategy_id=203, fill_state=None)])) as query:
        bundle = asyncio.run(user(tool))
    query.assert_awaited_once_with(user_id=7, bot_ids=[28, 29])
    projected = FinnResponsesFrontDoor._grouped_comparison_evidence(bundle)
    assert projected["bot_observation_scope"] == bundle["bot_observation_scope"]
    first, second = [plan["linked_bots"][0] for plan in projected["setups"]]
    assert first["bot_id"] == 28 and second["bot_id"] == 29
    assert first["bot_snapshot"]["read_clock"]["zone_verified"]
    assert first["bot_snapshot"]["last_execution"]["side"] == "sell"
    assert second["bot_snapshot"]["last_execution"]["coverage"] == "no_verified_fill"
    assert "broker_credential" not in json.dumps(projected)


def test_refresh_single_read_rebinds_owner_and_never_uses_answer_text():
    from backend.services.finn_v2_bot_snapshot import reread_prior_status
    row = _reading()
    async def refresh(repository, user_id, turn):
        return await reread_prior_status(repository, user_id, turn, previous)

    previous = {key: row[key] for key in ("bot_id", "setup_id", "strategy_id", "market_id", "is_live")}
    direct = {"scope": "read_bot_status", "status": "completed", "source": "bot_configs",
              "data": {**previous, "read_basis": "owner_statement", "operational_status": "active"}}
    def cached(rows):
        return {"run_id": "verified", "terminal_status": "completed", "answer": "Bot 29",
                "read_focus_is_immediate": True, "immediate_bot_reads": rows}
    fetch = AsyncMock(return_value=[row])
    repo = SimpleNamespace(get_plan_execution_observations=fetch, get_bot_config=AsyncMock(return_value=_bot()))
    async def verify():
        assert await refresh(repo, 7, cached([])) is None
        assert await refresh(repo, 7, cached([direct, {
            **direct, "data": {**direct["data"], "bot_id": 29}}])) is None
        assert await refresh(repo, 7, cached([{**direct, "source": "history"}])) is None
        assert await refresh(repo, 7, {**cached([]), "evidence": [direct]}) is None
        assert await refresh(repo, 7, {**cached([direct]), "read_focus_is_immediate": False}) is None
        assert await reread_prior_status(repo, 7, cached([direct]), {**previous, "bot_id": 29}) is None
        repo.get_bot_config.assert_not_awaited()
        repo.get_bot_config.return_value = {**_bot(), "strategy_saved_symbol": "ETH"}
        assert await refresh(repo, 7, cached([direct])) is None
        repo.get_bot_config.return_value = _bot()
        fetch.assert_not_awaited()
        measured = await refresh(repo, 7, cached([direct]))
        fetch.assert_awaited_once_with(user_id=7, bot_ids=[28])
        assert measured["bot_id"] == 28 and measured["bot_snapshot"]["operational_status"] == "paused"
        assert measured["bot_snapshot"]["read_clock"]["zone_verified"]
        assert direct["data"]["operational_status"] == "active"
        for changes in ({"strategy_id": 27}, {"setup_id": 82}, {"is_live": True}, {"market_id": 81}):
            fetch.return_value = [{**row, **changes}]
            assert await refresh(repo, 7, cached([direct])) is None
    asyncio.run(verify())


def test_followup_can_refresh_one_inventory_bot_but_cannot_guess_in_a_collection():
    from backend.services.finn_v2_bot_snapshot import reread_prior_status
    payload, first = _collection_member()
    _enrich(payload, [_reading()])
    async def refresh(repository, user_id, turn):
        return await reread_prior_status(repository, user_id, turn, {**first, "setup_id": 102})
    turn = {"terminal_status": "completed", "run_id": "closed", "read_focus_is_immediate": True,
            "immediate_bot_reads": [
        {"scope": "read_saved_setup_inventory", "status": "completed", "data": payload}]}
    fetch = AsyncMock(return_value=[_reading(is_active=True, fill_state=None)])
    repo = SimpleNamespace(get_plan_execution_observations=fetch, get_bot_config=AsyncMock(return_value=_bot()))
    async def verify():
        assert await refresh(repo, 8, turn) is None
        assert await refresh(repo, 7, {**turn, "terminal_status": "unavailable"}) is None
        assert await refresh(repo, 7, {**turn, "read_focus_is_immediate": False}) is None
        fetch.assert_not_awaited()
        measured = await refresh(repo, 7, turn)
        assert measured["bot_snapshot"]["operational_status"] == "active"
        assert measured["bot_snapshot"]["last_execution"]["coverage"] == "no_verified_fill"
        assert first["bot_snapshot"]["operational_status"] == "paused"
        payload["setups"][0]["linked_bots"].append({"bot_id": 88})
        assert await refresh(repo, 7, turn) is None
        fetch.assert_awaited_once_with(user_id=7, bot_ids=[28])
    asyncio.run(verify())


def test_portfolio_uses_its_own_environment_and_verified_parent_only():
    from backend.services.finn_v2_bot_snapshot import attach_bot_snapshots
    from backend.services.portfolio_overview_service import project_portfolio
    source = dict(bot_id=28, strategy_id=202, setup_id=102, market_id=72, is_live=False,
                  saved_pair="BTC/EUR", linked_plan_pair_status="verified", symbol="BTC",
                  mode="manual", is_active=False)
    fetch = AsyncMock(return_value=[_reading()])
    async def verify():
        for symbol in ("BTC", "BTC/EUR", "ETH", "BTC/USD"):
            bot = project_portfolio({"bots": [{**source, "linked_strategy_symbol": symbol}]}).bots[0]
            data = bot.model_dump()
            await attach_bot_snapshots(SimpleNamespace(get_plan_execution_observations=fetch),
                                       7, "read_portfolio", {"bots": [data]})
            assert ("bot_snapshot" in data) == (symbol in ("BTC", "BTC/EUR"))
        assert fetch.await_count == 2
    asyncio.run(verify())


def test_cancelled_observation_does_not_invent_last_execution_or_reuse_failed_session():
    from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
    from time import monotonic
    session = SimpleNamespace(rollback=AsyncMock())
    reads = FinnResponsesReadExecutor(session=session, user_id=7, run_id="run")
    async def exercise():
        query = AsyncMock(side_effect=asyncio.TimeoutError)
        assert await reads._optional_observation(query, deadline=monotonic() - 0.1) is None
        query.assert_not_awaited()
        assert await reads._optional_observation(query, deadline=monotonic() + 1.0) is None
        query.assert_awaited_once()
        session.rollback.assert_awaited_once()
    asyncio.run(exercise())


def test_previous_collection_status_is_not_reused_when_its_retrieval_expires():
    from backend.services.finn_v2_bot_snapshot import mark_unobserved
    payload, bot = _collection_member()
    _enrich(payload, [_reading()])
    assert "bot_snapshot" in bot
    mark_unobserved("read_saved_setup_inventory", payload)
    assert "bot_snapshot" not in bot and bot["observation_coverage"] == "unavailable"
