"""A position parent fills missing READ identity; it cannot replace Main's target."""

import asyncio
import pytest
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor
from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog
from backend.tests.test_cfo_provider100_five_repairs import CASES, _owner_executor
from backend.tests.test_finn_v2_responses_tool_runtime import FakeResponses, response, tool_call


def test_explicit_sibling_setup_name_survives_position_parent_context():
    first = CASES["shared_owner_compound_asset_page_mismatch"]["0"]
    last = CASES["shared_owner_compound_asset_page_mismatch"]["2"]
    executor, calls = _owner_executor(last["question"], first,
                                      asset="BTC", quote="EUR", explicit=True)
    selected_name = "Andere BTC/EUR setup zonder deze bot"
    call = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {
        "asset": "BTC", "quote_currency": "EUR", "setup_name": selected_name,
    })
    output = asyncio.run(executor(call))
    assert any(row["tool_name"] == "read_active_setup"
               and row["selector"].get("setup_name") == selected_name for row in calls)
    assert not any(row["selector"].get("setup_id") == 24617 for row in calls
                   if row["tool_name"] in {"read_active_setup", "read_linked_strategy"})
    assert "position_plan_resolution" not in output


def test_native_frontdoor_submits_main_setup_name_without_page_or_parent_override(monkeypatch):
    import backend.services.finn_v2_responses_front_door as front_module

    first = CASES["shared_owner_compound_asset_page_mismatch"]["0"]
    last = CASES["shared_owner_compound_asset_page_mismatch"]["2"]
    executor, calls = _owner_executor(last["question"], first,
                                      asset="BTC", quote="EUR", explicit=True)
    selected_name = "Andere BTC/EUR setup zonder deze bot"
    fake = FakeResponses(
        response("read", calls=(tool_call("read", "get_active_plan_and_strategy", {
            "asset": "BTC", "quote_currency": "EUR", "setup_name": selected_name,
        }),)),
        response("answer", text="Ik lees de gekozen setup."),
    )
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="current-sibling", model_led_coach=True,
    )
    front.reads = executor
    result = asyncio.run(front.run(
        message=last["question"], conversation_context={}, verified_asset="BTC",
        workspace_hints={"page": "/bot", "symbol": "ETH", "quote_currency": "EUR",
                         "bot_id": 11511},
    ))
    assert result.response.text == "Ik lees de gekozen setup."
    assert any(row["tool_name"] == "read_active_setup"
               and row["selector"].get("setup_name") == selected_name for row in calls)
    assert not any(row["selector"].get("bot_id") == 11511 for row in calls)


def test_native_secondary_asset_read_is_not_relabelled_as_position_parent(monkeypatch):
    import backend.services.finn_v2_responses_front_door as front_module

    case = CASES["shared_owner_same_bot_fill_current_choice"]
    executor, calls = _owner_executor(case["question"], case,
                                      asset="ETH", quote="EUR", explicit=False)
    fake = FakeResponses(
        response("read", calls=(tool_call("read", "get_active_plan_and_strategy", {
            "asset": "AAPL", "selection_scope": "collection_member",
        }),)),
        response("answer", text="Ik vergelijk de afzonderlijke eigenaarbronnen."),
    )
    monkeypatch.setattr(front_module.FinnV2RuntimeContractRepository,
                        "record_responses_progress", AsyncMock())
    front = FinnResponsesFrontDoor(
        client=SimpleNamespace(responses=fake), session=object(), user_id=7,
        run_id="secondary-asset", model_led_coach=True,
    )
    front.reads = executor
    result = asyncio.run(front.run(
        message=case["question"], conversation_context={}, verified_asset="ETH",
        workspace_hints={"page": "/bot", "symbol": "BTC", "quote_currency": "EUR",
                         "bot_id": 11511},
    ))
    assert result.response.text == "Ik vergelijk de afzonderlijke eigenaarbronnen."
    assert any(row["tool_name"] == "read_active_setup"
               and row["selector"].get("asset") == "AAPL" for row in calls)
    assert not any(row["selector"].get("bot_id") == 11511 for row in calls)


def test_generic_position_question_still_resolves_one_owner_parent():
    case = CASES["shared_owner_same_bot_fill_current_choice"]
    executor, calls = _owner_executor(case["question"], case,
                                      asset="ETH", quote="EUR", explicit=False)
    call = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {"asset": "ETH"})
    output = asyncio.run(executor(call))
    assert output["position_plan_resolution"]["status"] == "resolved_current_parent"
    assert output["position_plan_resolution"]["setup_id"] == 24624
    assert any(row["selector"].get("setup_id") == 24624 for row in calls
               if row["tool_name"] == "read_active_setup")


@pytest.mark.parametrize("selected,expected", [
    ({"asset": "AAPL"}, ("asset", "AAPL")),
    ({"asset": "ETH", "quote_currency": "USDT"}, ("quote_currency", "USDT")),
    ({"asset": "ETH", "_server_bound_environment": "live"}, ("environment", "live")),
])
def test_position_parent_cannot_replace_explicit_main_source_selector(selected, expected):
    case = CASES["shared_owner_same_bot_fill_current_choice"]
    executor, calls = _owner_executor(case["question"], case,
                                      asset="ETH", quote="EUR", explicit=False)
    model_inputs = {key: value for key, value in selected.items()
                    if key != "_server_bound_environment"}
    call = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", model_inputs)
    if selected.get("_server_bound_environment"):
        # This plan tool does not expose environment to Main; a server-bound
        # current-request mode can still enter the executor as a private input.
        call = replace(call, inputs={**call.inputs,
                                     "environment": selected["_server_bound_environment"]})
    output = asyncio.run(executor(call))
    key, value = expected
    assert "position_plan_resolution" not in output
    assert any(row["tool_name"] == "read_active_setup"
               and row["selector"].get(key) == value for row in calls)
    assert not any(row["selector"].get("setup_id") == 24624 for row in calls
                   if row["tool_name"] == "read_active_setup")


@pytest.mark.parametrize("extra", [
    {"reference": "previous_response"},
    {"selection_scope": "collection_member"},
    {"user_reference": [{"kind": "saved_setup_name", "span": "mijn andere setup"}]},
])
def test_selected_reference_is_not_rebound_to_position_parent(extra):
    case = CASES["shared_owner_same_bot_fill_current_choice"]
    executor, calls = _owner_executor(case["question"], case,
                                      asset="ETH", quote="EUR", explicit=False)
    call = FinnResponsesToolCatalog().validate("get_active_plan_and_strategy", {
        "asset": "ETH", **extra,
    })
    output = asyncio.run(executor(call))
    assert "position_plan_resolution" not in output
    assert any(row["tool_name"] == "read_active_setup" for row in calls)
    if extra.get("reference"):
        assert any(row["selector"].get("reference") == "previous_response" for row in calls)
    assert not any(row["selector"].get("setup_id") == 24624 for row in calls
                   if row["tool_name"] == "read_active_setup")
