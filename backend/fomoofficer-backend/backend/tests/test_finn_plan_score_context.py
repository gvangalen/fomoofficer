"""One owner READ can compare a saved score band without inventing a trade pair."""

from copy import deepcopy
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_plan_score_context import project_plan_score_context
from backend.services.finn_v2_tool_execution_service import FinnV2ToolExecutionService
from backend.services.finn_v2_read_time_projection import project_read_time_provenance


def _view(symbol="AAPL", market_id=None, pair=None):
    setup = {"setup_id": 17, "symbol": symbol, "market_id": market_id,
             "pair": pair, "pair_identity": "verified" if pair else "unknown",
             "min_benchmark_score": 50, "max_benchmark_score": 70}
    support = {
        "score_binding": {"symbol": symbol, "pair": pair or f"{symbol}/USD",
                          "market_id": market_id, "report_date": "2026-12-28",
                          "benchmark_score": 42.5},
        "oldest_date": "2026-12-24", "newest_date": "2026-12-28",
        "basis": "verified_scored_indicator_stored_registration_dates",
        "precision": "calendar_date_only", "source_zone": "unknown",
        "zone_verified": False, "instant": None,
        "coverage": {"status": "complete_returned_scored_rows", "configured_total_known": False},
    }
    score = {"symbol": symbol, "market_id": market_id, "pair": pair or f"{symbol}/USD",
             "as_of": "2026-12-28",
             "source_status": "available", "benchmark_score": 42.5,
             "reported_scores": {"market_score": 40, "macro_score": 45,
                                 "technical_score": 42.5},
             "component_source_status": {"market_score": "fresh", "macro_score": "fresh",
                                         "technical_score": "fresh"},
             "indicator_support_registration": support}
    match = {**score, "pair": pair,
             "indicator_support_registration": deepcopy(support),
             "matches": [{"setup_id": 17, "symbol": symbol, "market_id": market_id,
                          "status": "outside_conditions",
                          "conditions": {"benchmark": {"minimum": 50, "maximum": 70}},
                          "components": {"benchmark": {"score": 43, "minimum": 50,
                                                       "maximum": 70, "within_range": False}}}]}
    match["indicator_support_registration"]["score_binding"]["pair"] = pair
    return {"tool": "get_active_plan_and_strategy", "status": "completed", "results": [
        {"scope": "read_active_setup", "status": "completed", "data": setup},
        {"scope": "read_asset_scores", "status": "completed", "data": score},
        {"scope": "read_setup_market_matches", "status": "completed", "data": match},
        {"scope": "read_linked_strategy", "status": "completed",
         "data": {"setup_id": 17, "strategy_id": "23", "market_id": market_id}},
        {"scope": "read_linked_bot", "status": "completed",
         "data": {"bot_id": 31, "strategy_id": 23, "setup_id": 17, "is_live": False,
                  "market_id": market_id, "mode": "fixed",
                  "linked_plan_pair_status": "verified" if market_id else "unknown"}},
        {"scope": "read_bot_status", "status": "completed", "data": {
            "bot_id": 31, "is_live": False, "mode": "fixed", "latest_decision": {
                "decision_id": 41, "decision_setup_id": 17,
                "decision_strategy_id": 23, "decision_market_id": market_id, "action": "hold",
                "decision_reason": "setupvoorwaarden passen niet",
                "decision_clock": {"recorded_date": "2026-12-27", "source_zone": "unknown"},
            }}},
    ]}


def test_legacy_owner_asset_score_is_comparable_but_not_a_saved_trade_pair_or_hold_cause():
    result = project_plan_score_context(_view())
    context = result["plan_score_context"]
    assert context["scope"] == "legacy_owner_asset_market_null"
    assert context["comparison_status"] == "outside_conditions"
    assert context["evaluated_display_score"] == 43
    assert context["saved_trade_pair"] is None
    assert context["trade_pair_identity"] == "unknown"
    assert context["supporting_registration"]["oldest_date"] == "2026-12-24"
    assert context["supporting_registration"]["instant"] is None
    assert context["action_authority"] == "none"
    assert result["saved_decision_context"]["saved_decision_reason"] == "setupvoorwaarden passen niet"
    assert result["saved_decision_context"]["score_causality"] == "not_attested"
    assert context["historical_score_causality"] == "not_attested"


def test_exact_saved_market_uses_same_scope_without_granting_action():
    result = project_plan_score_context(_view("BTC", 51, "BTC/EUR"))
    assert result["plan_score_context"]["scope"] == "exact_stored_market"
    assert result["plan_score_context"]["saved_trade_pair"] == "BTC/EUR"
    assert result["plan_score_context"]["action_authority"] == "none"


def test_exact_market_score_read_with_another_quote_cannot_join_selected_plan():
    view = _view("BTC", 51, "BTC/EUR")
    view["results"][1]["data"]["pair"] = "BTC/USDT"
    view["results"][1]["data"]["indicator_support_registration"]["score_binding"]["pair"] = "BTC/USDT"
    assert project_plan_score_context(view)["plan_score_context"]["status"] == "score_applicability_unavailable"


@pytest.mark.parametrize("status,within", [("matches", False), ("outside_conditions", True)])
def test_current_match_status_must_agree_with_producer_band_result(status, within):
    view = _view()
    match = view["results"][2]["data"]["matches"][0]
    if within:
        view["results"][0]["data"]["min_benchmark_score"] = 40
        match["conditions"]["benchmark"]["minimum"] = 40
        match["components"]["benchmark"]["minimum"] = 40
    match["status"] = status
    match["components"]["benchmark"]["within_range"] = within
    assert project_plan_score_context(view)["plan_score_context"]["status"] == "score_applicability_unavailable"


def test_historical_market_or_mode_conflict_retains_saved_reason_without_current_binding():
    for field, value in (("decision_market_id", 52),):
        view = _view("BTC", 51, "BTC/EUR")
        view["results"][5]["data"]["latest_decision"][field] = value
        saved = project_plan_score_context(view)["saved_decision_context"]
        assert saved["status"] == "historical_decision_only"
        assert saved["current_market_binding"] == "unverified_or_different_historical_market"
        assert saved["saved_decision_reason"] == "setupvoorwaarden passen niet"
        assert saved["score_causality"] == "not_attested"
    view = _view()
    view["results"][4]["data"]["mode"] = "manual"
    saved = project_plan_score_context(view)["saved_decision_context"]
    assert saved["status"] == "historical_decision_only"
    assert saved["mode_binding"] == "mode_unverified_or_different"


def test_linked_bot_parent_graph_conflict_cannot_be_a_current_decision_binding():
    view = _view("BTC", 51, "BTC/EUR")
    # Real BotToolAdapter can mark this even where all stored market IDs agree,
    # because the saved strategy symbol disagrees with the linked setup.
    view["results"][4]["data"]["linked_plan_pair_status"] = "conflict"
    saved = project_plan_score_context(view)["saved_decision_context"]
    assert saved["status"] == "historical_decision_only"
    assert saved["linked_plan_pair_status"] == "conflict"
    assert saved["saved_decision_reason"] == "setupvoorwaarden passen niet"
    assert saved["score_causality"] == "not_attested"


def test_existing_domain_rounds_displayed_threshold_before_certifying_band():
    from backend.domain.setup_market_match import match_setup
    view = _view()
    setup = view["results"][0]["data"]
    setup.update(min_benchmark_score=61, max_benchmark_score=75)
    score = view["results"][1]["data"]
    score["benchmark_score"] = 60.5
    score["indicator_support_registration"]["score_binding"]["benchmark_score"] = 60.5
    match_data = view["results"][2]["data"]
    match_data["benchmark_score"] = 60.5
    match_data["indicator_support_registration"]["score_binding"]["benchmark_score"] = 60.5
    match = match_setup(setup, {"macro": 60.5, "market": 60.5, "technical": 60.5},
                        {"macro_score": 1 / 3, "market_score": 1 / 3,
                         "technical_score": 1 / 3})
    assert match["components"]["benchmark"]["score"] == 61
    match_data["matches"] = [match]
    context = project_plan_score_context(view)["plan_score_context"]
    assert context["status"] == "verified_score_evaluation"
    assert context["current_score"] == 60.5
    assert context["evaluated_display_score"] == 61
    assert context["score_within_saved_band"] is True


@pytest.mark.parametrize("mutate", [
    lambda v: v["results"][0].update(status="unavailable", data=None, reason="tool_internal_error"),
    lambda v: v["results"][0]["data"].update(setup_id=18),
    lambda v: v["results"][0]["data"].update(min_benchmark_score=51),
    lambda v: v["results"][0]["data"].update(symbol="MSFT"),
    lambda v: v["results"][1]["data"].update(benchmark_score=41),
    lambda v: v["results"][2]["data"].update(source_status="stale_sources"),
    lambda v: v["results"][2]["data"].update(market_id=52),
    lambda v: v["results"][2]["data"]["matches"].append(deepcopy(v["results"][2]["data"]["matches"][0])),
    lambda v: v["results"][2]["data"]["indicator_support_registration"]["coverage"].update(status="partial_or_unknown"),
    lambda v: v["results"][2]["data"]["indicator_support_registration"].update(instant="2026-12-24T00:00:00Z"),
])
def test_unavailable_conflicting_or_ambiguous_evidence_cannot_certify_comparison(mutate):
    view = _view()
    mutate(view)
    result = project_plan_score_context(view)["plan_score_context"]
    assert result["status"] != "verified_score_evaluation"


def test_crypto_legacy_null_and_pricing_unit_cannot_promote_a_saved_pair():
    view = _view("BTC")
    view["results"][1]["data"]["indicator_support_registration"]["score_binding"]["pair"] = "BTC/USDT"
    assert project_plan_score_context(view)["plan_score_context"]["status"] == "score_applicability_unavailable"


def test_current_outside_band_does_not_rewrite_historical_reason_even_if_it_mentions_score():
    view = _view()
    view["results"][5]["data"]["latest_decision"]["decision_reason"] = "score onder drempel"
    view["prior_assistant_text"] = "De score veroorzaakte deze hold."
    result = project_plan_score_context(view)
    assert result["saved_decision_context"]["saved_decision_reason"] == "score onder drempel"
    assert result["saved_decision_context"]["score_causality"] == "not_attested"
    assert result["prior_assistant_text"] == view["prior_assistant_text"]


def test_wrong_decision_parent_or_bot_mode_is_not_saved_cause_for_selected_plan():
    for field, value in (("decision_setup_id", 19), ("decision_strategy_id", 24)):
        view = _view()
        view["results"][5]["data"]["latest_decision"][field] = value
        assert project_plan_score_context(view)["saved_decision_context"]["status"] == "decision_parent_unverified"
    view = _view()
    view["results"][5]["data"]["is_live"] = True
    assert project_plan_score_context(view)["saved_decision_context"]["status"] == "parent_or_mode_unverified"


def test_personal_context_has_explicit_unread_cause_instead_of_prior_assistant_authority():
    view = {"tool": "get_personal_coaching_context", "results": [],
            "prior_assistant_text": "De score veroorzaakte de vorige hold."}
    result = project_plan_score_context(view)
    assert result["plan_score_context"]["status"] == "selected_setup_not_read_or_unavailable"
    assert result["plan_score_context"]["historical_score_causality"] == "not_attested"


def test_bot_focused_legacy_setup_resolves_owner_base_before_quote_validation():
    service = FinnV2ToolExecutionService(object())
    owner_setup = {"id": 17, "symbol": "AAPL", "market_id": None,
                   "name": "Saved plan", "min_benchmark_score": 50,
                   "max_benchmark_score": 70}
    called = []

    async def resolve_setup(*, user_id, selector, asset):
        called.append((user_id, selector.copy(), asset))
        assert user_id == 7 and selector["bot_id"] == 31 and asset is None
        return {"setup": owner_setup, "resolution_source": "explicit_bot_link"}

    async def execute(**kwargs):
        return kwargs

    service.resolver.resolve_setup = resolve_setup
    service.setup_adapter.execute = execute
    run = SimpleNamespace(workspace_hints_json={"symbol": "MSFT", "setup_id": 99})
    selector = service._with_workspace_setup_reference(
        selector={"bot_id": 31, "asset": "AAPL", "quote_currency": "USD", "timeframe": "4H",
                  "_native_read_selected_asset": "AAPL"},
        tool_name="read_active_setup", run=run)
    assert selector.get("asset") is None and selector["quote_currency"] == "USD"
    result = asyncio.run(service._dispatch_tool(
        tool_name="read_active_setup", user_id=7, selector=selector,
        run=run, shared_state={}))
    assert result["setup"] is owner_setup
    assert called[0][2] is None


def test_owner_relation_wrong_asset_or_foreign_parent_fails_before_setup_output():
    service = FinnV2ToolExecutionService(object())
    async def owned_setup(*, user_id, selector, asset):
        assert user_id == 7 and asset is None
        return {"setup": {"id": 17, "symbol": "AAPL", "market_id": None},
                "resolution_source": "explicit_bot_link"}
    async def foreign_setup(*, user_id, selector, asset):
        raise LookupError("setup_not_resolved")
    service.resolver.resolve_setup = owned_setup
    service.setup_adapter.execute = lambda **kwargs: kwargs
    run = SimpleNamespace(workspace_hints_json={"symbol": "AAPL", "setup_id": 17})
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        asyncio.run(service._dispatch_tool(
            tool_name="read_active_setup", user_id=7,
            selector={"bot_id": 31, "quote_currency": "USD",
                      "_native_read_selected_asset": "MSFT"},
            run=run, shared_state={}))
    service.resolver.resolve_setup = foreign_setup
    with pytest.raises(LookupError, match="setup_not_resolved"):
        asyncio.run(service._dispatch_tool(
            tool_name="read_active_setup", user_id=7,
            selector={"bot_id": 31, "quote_currency": "USD"},
            run=run, shared_state={}))


@pytest.mark.parametrize("stored_symbol", ["BTC", "BTC/USDT", "BTCUSDT"])
def test_owner_market_base_is_used_for_valid_saved_symbol_forms_and_wrong_quote_denied(stored_symbol):
    service = FinnV2ToolExecutionService(object())
    row = {"id": 17, "symbol": stored_symbol, "market_id": 51,
           "market_asset_symbol": "BTC", "quote_currency": "USDT",
           "venue": "BINANCE", "market_active": True}
    async def resolve_setup(*, user_id, selector, asset):
        assert user_id == 7 and asset is None
        return {"setup": row, "resolution_source": "explicit_bot_link"}
    async def execute(**kwargs):
        return kwargs
    service.resolver.resolve_setup = resolve_setup
    service.setup_adapter.execute = execute
    run = SimpleNamespace(workspace_hints_json={"symbol": "ETH"})
    output = asyncio.run(service._dispatch_tool(
        tool_name="read_active_setup", user_id=7,
        selector={"bot_id": 31, "quote_currency": "USDT",
                  "_native_read_selected_asset": "BTC"},
        run=run, shared_state={}))
    assert output["setup"] is row
    with pytest.raises(LookupError, match="setup_pair_conflict"):
        asyncio.run(service._dispatch_tool(
            tool_name="read_active_setup", user_id=7,
            selector={"bot_id": 31, "quote_currency": "EUR",
                      "_native_read_selected_asset": "BTC"},
            run=run, shared_state={}))


def test_score_adapter_domain_match_and_clock_projector_reach_one_model_view():
    from backend.domain.setup_market_match import match_setup
    from backend.services.finn_v2_tool_adapters.score_tool_adapter import ScoreToolAdapter
    assessment = {
        "symbol": "AAPL", "as_of": "2026-12-28", "source_status": "available",
        "benchmark_score": 60.5,
        "benchmark_weights": {"market_score": 1 / 3, "macro_score": 1 / 3,
                              "technical_score": 1 / 3},
        "reported_scores": {"market_score": 60.5, "macro_score": 60.5,
                            "technical_score": 60.5},
        "component_source_status": {"market_score": "fresh", "macro_score": "fresh",
                                    "technical_score": "fresh"},
        "component_status_explanation": {},
        "component_indicator_source_status": {},
        "component_source_observed_at": {
            "market": {"price": "2026-12-24T11:00:00"},
            "macro": {"dxy": "2026-12-25T10:00:00"},
            "technical": {"rsi": "2026-12-28T09:00:00"},
        },
        "verified_indicator_names": {"market": ["price"], "macro": ["dxy"],
                                     "technical": ["rsi"]},
    }
    saved = {"indicator_evidence": {
        category: {name: {"score": 60.5, "source_observed_at": moment}
                   for name, moment in indicators.items()}
        for category, indicators in assessment["component_source_observed_at"].items()
    }}
    adapter = ScoreToolAdapter(object())
    adapter.context = SimpleNamespace(
        benchmark_for_asset=AsyncMock(return_value=assessment),
        matches=SimpleNamespace(last_source_row=saved), market_data=None)
    produced = asyncio.run(adapter.execute(user_id=7, asset="AAPL", quote_currency="USD"))
    raw_score = produced["data"].model_dump(mode="json")
    raw_match = deepcopy(raw_score)
    raw_match["pair"] = None  # The legacy owner setup has no saved trading pair.
    raw_match["quote_currency"] = "USD"  # Source price unit, not owner pair.
    setup = {"setup_id": 17, "symbol": "AAPL", "market_id": None,
             "pair": None, "pair_identity": "unknown",
             "min_benchmark_score": 61, "max_benchmark_score": 75}
    raw_match["matches"] = [match_setup(
        setup, {"market": 60.5, "macro": 60.5, "technical": 60.5},
        assessment["benchmark_weights"])]
    raw = {"tool": "get_active_plan_and_strategy", "results": [
        {"scope": "read_active_setup", "status": "completed", "data": setup},
        {"scope": "read_asset_scores", "status": "completed", "data": raw_score,
         "checked_at": "2026-12-28T12:00:00+00:00"},
        {"scope": "read_setup_market_matches", "status": "completed", "data": raw_match,
         "checked_at": "2026-12-28T12:00:00+00:00"},
    ]}
    before = deepcopy(raw)
    model_view = project_read_time_provenance(raw)
    assert raw == before
    context = model_view["plan_score_context"]
    assert context["scope"] == "legacy_owner_asset_market_null"
    assert context["evaluated_display_score"] == 61
    assert context["score_within_saved_band"] is True
    assert context["saved_trade_pair"] is None
    assert context["supporting_registration"]["oldest_date"] == "2026-12-24"
    assert context["supporting_registration"]["newest_date"] == "2026-12-28"
    assert context["supporting_registration"]["source_zone"] == "unknown"
