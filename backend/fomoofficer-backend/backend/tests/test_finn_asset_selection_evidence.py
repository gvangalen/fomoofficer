"""An instrument is a query subject; persisted preference and execution require other proof."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_responses_read_executor import FinnResponsesReadExecutor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog


def _context(symbol, stored, *, source="explicit_selector", success=True, available="available"):
    log = []

    async def read(**kwargs):
        name = kwargs["tool_name"]
        log.append((kwargs["user_id"], kwargs["run_id"], name, dict(kwargs["selector"])))
        payload = {
            "read_active_asset": {"symbol": symbol, "selected_asset": "forged"},
            "read_watchlist": {"symbols": [{"symbol": symbol, "present": True}]},
            "read_user_preferences": stored,
        }[name]
        if name == "read_active_asset":
            kwargs["shared_state"].update(asset=symbol, resolution_source=source)
        prefs = name == "read_user_preferences"
        return SimpleNamespace(
            status="completed", success=success if prefs else True,
            availability=available if prefs else "available", freshness_status="unknown",
            source="users.ai_preferences" if prefs else "catalog",
            asset=None if prefs else symbol, result=payload,
            error_codes=[] if success or not prefs else ["tool_run_not_owned"],
        )

    reader = FinnResponsesReadExecutor(session=object(), user_id=73, run_id="synthetic")
    reader.reads = SimpleNamespace(execute_tool=AsyncMock(side_effect=read))
    call = FinnResponsesToolCatalog().validate("get_active_asset_context", {"asset": symbol})
    result = asyncio.run(reader(call))
    assert [row[2] for row in log] == ["read_active_asset", "read_watchlist", "read_user_preferences"]
    assert all(row[:2] == (73, "synthetic") for row in log)
    assert log[-1][-1] == {}
    assert result["asset_context"]["lookup_subject"] == {"symbol": symbol, "source": source}
    assert result["asset_context"]["state_change"] == "none"
    account = result["results"][-1]
    assert account["asset"] is None
    assert account["submitted_read_selector"] == {}
    assert account["data"] == result["asset_context"]["saved_selection"]
    assert "private" not in repr(result)
    return result


@pytest.mark.parametrize("source", ["explicit_selector", "conversation_state", "workspace_state",
                                      "explicit_setup_link", "explicit_strategy_link", "active_asset"])
def test_query_and_saved_preference_are_independent_even_with_matching_watchlist(source):
    view = _context("MSFT", {"selected_asset": " eth ", "active_asset": "MSFT",
                             "report_style": "private", "owner_id": 45}, source=source)
    assert view["asset_context"]["saved_selection"] == {"status": "saved", "symbol": "ETH"}
    assert view["status"] == "completed"


def test_identical_symbol_does_not_authorize_or_prove_an_update():
    view = _context("XRP", {"selected_asset": "XRP"})
    assert view["asset_context"]["saved_selection"] == {"status": "saved", "symbol": "XRP"}
    assert view["asset_context"]["state_change"] == "none"


@pytest.mark.parametrize("preferences,success,availability,expected", [
    ({"selected_asset": None, "active_asset": "ADA"}, True, "available", "unset"),
    ({"selected_asset": ""}, True, "available", "unset"),
    ({"active_asset": "ADA"}, True, "available", "unknown"),
    (None, True, "available", "unknown"),
    ({"selected_asset": ["LINK"]}, True, "available", "unknown"),
    ({"selected_asset": "private@example.org"}, True, "available", "unknown"),
    ({"selected_asset": "ETH"}, True, "stale", "unknown"),
    ({"selected_asset": "LINK"}, False, "unavailable", "unknown"),
])
def test_unavailable_preference_cannot_be_filled_from_a_selector_or_watchlist(
    preferences, success, availability, expected,
):
    view = _context("ADA", preferences, success=success, available=availability)
    assert view["asset_context"]["saved_selection"] == {"status": expected, "symbol": None}
    if not success:
        assert view["status"] == "partial"


def test_lookup_does_not_add_user_preferences_to_generic_market_reads_or_allow_owner_input():
    from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolError

    tools = FinnResponsesToolCatalog(individual_proposals=True, allow_handoff=True)
    for name in ("get_market_snapshot", "get_current_asset_scores"):
        assert "read_user_preferences" not in tools.read_tools[name]
    with pytest.raises(FinnResponsesToolError):
        tools.validate("get_active_asset_context", {"user_id": 88})
    with pytest.raises(FinnResponsesToolError):
        tools.validate("get_active_asset_context", {"selected_asset": "ETH"})
    selected = tools.validate("begin_existing_proposal", {
        "operation_id": "select_asset", "reference_source": "user_request",
    })
    assert selected.inputs == {} and selected.operation_id == "select_asset"
    assert not selected.read_tools
    assert tools.registry.require_supported("select_asset").confirmation_required is True
    assert "begin_existing_proposal" not in {
        item["name"] for item in tools.definitions(include_handoff=False)
    }


def test_unresolved_instrument_is_not_the_previous_symbol_and_partial_state_is_not_a_write():
    from backend.services.finn_v2_responses_read_executor import _asset_context

    lookup = {"scope": "read_active_asset", "status": "completed",
              "data": {"symbol": "ADA"}, "resolution_source": "explicit_selector"}
    prefs = {"scope": "read_user_preferences", "status": "completed",
             "data": {"status": "saved", "symbol": "MSFT"}}
    assert _asset_context([prefs])["lookup_subject"] == {"symbol": None, "source": None}
    assert _asset_context([lookup, lookup])["lookup_subject"]["symbol"] is None
    assert _asset_context([lookup, prefs, prefs])["saved_selection"]["status"] == "unknown"
    assert _asset_context([lookup])["saved_selection"]["symbol"] is None
    assert _asset_context([dict(lookup, status="unavailable"), prefs])["saved_selection"]["symbol"] == "MSFT"
