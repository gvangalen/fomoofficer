"""Model-visible identity facts retain owner-read roles and scope."""

import asyncio
from types import SimpleNamespace

import pytest

from backend.services.finn_v2_read_time_projection import project_read_time_provenance
from backend.services.finn_v2_verified_turn_context import completed_read_asset_subject


def test_complete_inventory_shows_multiple_same_pair_setups_without_selecting_one():
    result = {"results": [{"scope": "read_saved_setup_inventory", "status": "completed",
                           "data": {"complete": True, "setup_count": 3,
                                    "coverage": {"owner_user_id": 7, "run_id": "current",
                                                 "source_head_count": 3, "query_limit": 200,
                                                 "heads_complete": True,
                                                 "strategies_complete": True,
                                                 "bots_complete": True,
                                                 "filters": {"asset": None, "quote_currency": None,
                                                             "timeframe": None, "setup_ids": None}},
                                    "setups": [
                                        {"setup_id": 1, "symbol": "AAPL", "pair": None},
                                        {"setup_id": 2, "symbol": "BTC", "pair": "BTC/EUR", "pair_identity": "verified"},
                                        {"setup_id": 3, "symbol": "BTC", "pair": "BTC/EUR", "pair_identity": "verified"}]}}]}
    view = project_read_time_provenance(result)
    data = view["results"][0]["data"]
    assert data["inventory_count_scope"] == "complete_owner_inventory"
    assert data["returned_setup_memberships"]["BTC/EUR"] == {
        "setup_ids": [2, 3], "returned_count": 2}
    assert "returned_setup_memberships" not in result["results"][0]["data"]
    result["results"][0]["data"].update(complete=False, asset_filter="BTC")
    assert project_read_time_provenance(result)["results"][0]["data"]["inventory_count_scope"] == "returned_filtered_or_incomplete_rows"
    result["results"][0]["data"].update(complete=True, asset_filter=None)
    result["results"][0]["data"]["coverage"]["filters"]["asset"] = "BTC"
    assert project_read_time_provenance(result)["results"][0]["data"]["inventory_count_scope"] == "returned_filtered_or_incomplete_rows"
    result["results"][0]["data"]["coverage"]["filters"]["asset"] = None
    result["results"][0]["data"]["setups"][2]["setup_id"] = 2
    assert project_read_time_provenance(result)["results"][0]["data"]["inventory_count_scope"] == "returned_filtered_or_incomplete_rows"
    result["results"][0]["status"] = "unavailable"
    assert "inventory_count_scope" not in project_read_time_provenance(result)["results"][0]["data"]


def test_bot_projection_keeps_bot_setup_and_strategy_names_distinct():
    result = {"results": [{"scope": "read_portfolio", "status": "completed",
                           "data": {"bots": [{"bot_id": 11, "name": "Paused bot",
                                             "setup_id": 21, "setup_name": "Saved plan",
                                             "strategy_id": 31, "strategy_name": "Execution rule",
                                             "saved_pair": "ETH/EUR", "is_live": False,
                                             "operational_status": "paused"}]}}]}
    view = project_read_time_provenance(result)
    identity = view["results"][0]["data"]["returned_bot_identity_roles"][0]
    assert (identity["bot_name"], identity["setup_name"], identity["strategy_name"]) == (
        "Paused bot", "Saved plan", "Execution rule")
    assert (identity["bot_id"], identity["setup_id"], identity["strategy_id"]) == (11, 21, 31)
    assert "returned_bot_identity_roles" not in result["results"][0]["data"]
    result["results"][0]["status"] = "unavailable"
    assert "returned_bot_identity_roles" not in project_read_time_provenance(result)["results"][0]["data"]


def test_prior_completed_read_asset_is_informational_and_fails_closed_on_ambiguity():
    prior = {"terminal_status": "completed", "evidence": [
        {"scope": "read_review_history", "status": "completed", "asset": "AAPL",
         "data": {"latest_bot_decisions": [{"symbol": "AAPL"}]}},
        {"scope": "read_asset_scores", "status": "completed", "asset": "AAPL/USD",
         "data": {"source_status": "available", "symbol": "AAPL"}}]}
    assert completed_read_asset_subject(prior) == {
        "subject_kind": "prior_completed_owner_read_asset", "symbol": "AAPL",
        "authority": "informational_only_current_read_required"}
    assert completed_read_asset_subject({**prior, "terminal_status": "unavailable"}) is None
    assert completed_read_asset_subject({**prior, "evidence": [
        *prior["evidence"], {"scope": "read_asset_scores", "status": "completed", "asset": "BTC/EUR",
                             "data": {"source_status": "available", "symbol": "BTC"}}]}) is None
    assert completed_read_asset_subject({**prior, "evidence": [
        {"scope": "read_review_history", "status": "unavailable", "asset": "AAPL"}]}) is None
    assert completed_read_asset_subject({**prior, "evidence": [
        {"scope": "read_review_history", "status": "completed", "asset": "AAPL",
         "data": {"latest_bot_decisions": []}}]}) is None
    for row in (
        {"scope": "read_asset_scores", "status": "completed", "asset": "AAPL",
         "data": {"symbol": "BTC", "source_status": "available"}},
        {"scope": "read_active_setup", "status": "completed", "asset": "AAPL",
         "data": {"setup_id": 9, "symbol": "BTC"}},
        {"scope": "read_review_history", "status": "completed", "asset": "AAPL",
         "data": {"latest_bot_decisions": [{"decision_id": 4}]}},
    ):
        assert completed_read_asset_subject({**prior, "evidence": [row]}) is None


def test_canonical_main_gets_prior_owner_read_asset_beside_unverified_page_hint(monkeypatch):
    from backend.services import finn_v2_responses_front_door as front_module

    class Captured(Exception):
        pass

    observed = {}
    actual_loop = front_module.FinnResponsesLoop

    class Loop:
        def __init__(self, **_kwargs):
            pass

        async def run(self, **kwargs):
            observed.update(kwargs)
            raise Captured

    monkeypatch.setattr(front_module, "FinnResponsesLoop", Loop)
    front = front_module.FinnResponsesFrontDoor(
        client=SimpleNamespace(), session=object(), user_id=7,
        run_id="current", conversation_id="conversation", model_led_coach=True)
    monkeypatch.setattr(front, "_model_led_instructions", lambda *_args, **_kwargs: "")
    previous = {"owner_user_id": 7, "conversation_id": "conversation",
                "run_id": "preceding", "read_focus_is_immediate": True,
                "terminal_status": "completed", "tool_trace": [{"result": {"results": [
                    {"scope": "read_review_history", "status": "completed",
                     "asset": "AAPL", "data": {"latest_bot_decisions": [
                         {"symbol": "AAPL"}]}}]}}]}
    arguments = {"message": "Wat controleer je op basis hiervan?",
                 "previous_response": previous,
                 "native_entry_snapshot": {"immediate_preceding_run_id": "preceding",
                                           "owner_state": {}, "navigation": {}},
                 "workspace_context": {"symbol": "BTC", "quote_currency": "EUR"},
                 "workspace_hints": {"symbol": "BTC", "quote_currency": "EUR"}}
    with pytest.raises(Captured):
        asyncio.run(front._run_native_read(**arguments))
    assert observed["verified_subject_context"] == {
        "subject_kind": "prior_completed_owner_read_asset", "symbol": "AAPL",
        "authority": "informational_only_current_read_required"}
    assert observed["workspace_context"] == {"symbol": "BTC", "quote_currency": "EUR"}
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog

    class Responses:
        calls = []

        async def create(self, **kwargs):
            self.calls.append(kwargs)
            return SimpleNamespace(id="model-final", status="completed",
                                   output_text="Ik controleer de bron.", output=[])

    responses = Responses()
    loop = actual_loop(client=SimpleNamespace(responses=responses),
                       executor=lambda _call: None, catalog=FinnResponsesToolCatalog())
    asyncio.run(loop.run(**observed))
    first_input = responses.calls[0]["input"]
    assert any("prior_completed_owner_read_asset" in str(item)
               and "AAPL" in str(item) for item in first_input)
    assert any("unverified lookup hints" in str(item)
               and "BTC" in str(item) for item in first_input)
    observed.clear()
    previous["read_focus_is_immediate"] = False
    with pytest.raises(Captured):
        asyncio.run(front._run_native_read(**arguments))
    assert observed["verified_subject_context"] is None
    observed.clear()
    previous["read_focus_is_immediate"] = True
    arguments["message"] = "Wat controleer je bij ETH/EUR?"
    with pytest.raises(Captured):
        asyncio.run(front._run_native_read(**arguments))
    assert observed["verified_subject_context"] is None
