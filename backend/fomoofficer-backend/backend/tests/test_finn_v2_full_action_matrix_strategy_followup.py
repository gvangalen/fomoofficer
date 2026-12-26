"""Evidence gates for the confirmed strategy's owner-bound follow-up."""

from copy import deepcopy
from datetime import datetime

import pytest

from backend.scripts.run_finn_v2_full_action_matrix import (
    _confirmed_strategy_followup_source,
)


EXPECTED = {
    "owner_id": 7,
    "run_id": "own-follow-up-run",
    "strategy_id": 52,
    "amount": "120",
    "currency": "EUR",
    "execution_completed_at": datetime.fromisoformat("2026-12-26T14:42:00+00:00"),
    "followup_created_at": datetime.fromisoformat("2026-12-26T14:42:00.500000+00:00"),
}


def inventory_exchange():
    return {
        "run_id": EXPECTED["run_id"],
        "tool_trace": [{
            "name": "get_saved_setup_inventory",
            "status": "completed",
            "result": {"status": "completed", "results": [{
                "scope": "read_saved_setup_inventory",
                "status": "completed",
                "availability": "available",
                "data": {
                    "complete": True,
                    "coverage": {
                        "owner_user_id": EXPECTED["owner_id"],
                        "run_id": EXPECTED["run_id"],
                        "read_at": "2026-12-26T14:42:01+00:00",
                        "heads_complete": True,
                        "strategies_complete": True,
                    },
                    "setups": [{"name": "Owned parent", "linked_strategies": [{
                        "strategy_id": EXPECTED["strategy_id"],
                        "name": "Owned updated strategy",
                        "base_amount": "120",
                        "currency": "EUR",
                    }]}],
                },
            }]},
        }],
    }


def test_complete_fresh_owner_inventory_is_equivalent_to_linked_strategy_read():
    assert _confirmed_strategy_followup_source(inventory_exchange(), **EXPECTED)


def test_direct_typed_linked_strategy_read_is_valid():
    exchange = inventory_exchange()
    item = exchange["tool_trace"][0]["result"]["results"][0]
    item["scope"] = "read_linked_strategy"
    item["data"] = item["data"]["setups"][0]["linked_strategies"][0]
    assert _confirmed_strategy_followup_source(exchange, **EXPECTED)


def test_partial_plan_aggregate_preserves_completed_strategy_child():
    exchange = inventory_exchange()
    call = exchange["tool_trace"][0]
    item = call["result"]["results"][0]
    item["scope"] = "read_linked_strategy"
    item["data"] = item["data"]["setups"][0]["linked_strategies"][0]
    call["name"] = "get_active_plan_and_strategy"
    call["status"] = "partial"
    call["result"]["status"] = "partial"
    call["result"]["results"].append({
        "scope": "read_market_snapshot", "status": "unavailable",
        "availability": "unavailable", "data": None,
    })
    assert _confirmed_strategy_followup_source(exchange, **EXPECTED)


def test_partial_aggregate_with_complete_inventory_child_is_valid():
    exchange = inventory_exchange()
    call = exchange["tool_trace"][0]
    call["status"] = "partial"
    call["result"]["status"] = "partial"
    call["result"]["results"].append({
        "scope": "read_market_snapshot", "status": "unavailable",
        "availability": "unavailable", "data": None,
    })
    assert _confirmed_strategy_followup_source(exchange, **EXPECTED)


@pytest.mark.parametrize("container,child_status,child_availability", [
    ("unavailable", "completed", "available"),
    ("error", "completed", "available"),
    ("partial", "unavailable", "unavailable"),
    ("partial", "completed", "unavailable"),
])
def test_partial_aggregate_never_promotes_unavailable_container_or_child(
    container, child_status, child_availability,
):
    exchange = inventory_exchange()
    call = exchange["tool_trace"][0]
    item = call["result"]["results"][0]
    item["scope"] = "read_linked_strategy"
    item["data"] = item["data"]["setups"][0]["linked_strategies"][0]
    call["name"] = "get_active_plan_and_strategy"
    call["status"] = container
    call["result"]["status"] = container
    item["status"] = child_status
    item["availability"] = child_availability
    assert not _confirmed_strategy_followup_source(exchange, **EXPECTED)


def test_complete_linked_strategy_collection_is_valid():
    exchange = inventory_exchange()
    item = exchange["tool_trace"][0]["result"]["results"][0]
    strategy = item["data"]["setups"][0]["linked_strategies"][0]
    item["scope"] = "read_linked_strategies"
    item["data"] = {"setup_id": 42, "strategies": [strategy],
                    "strategy_count": 1, "complete": True}
    assert _confirmed_strategy_followup_source(exchange, **EXPECTED)


@pytest.mark.parametrize("field,value", [
    ("complete", False),
    ("strategy_count", 2),
])
def test_linked_collection_requires_complete_count(field, value):
    exchange = inventory_exchange()
    item = exchange["tool_trace"][0]["result"]["results"][0]
    strategy = item["data"]["setups"][0]["linked_strategies"][0]
    item["scope"] = "read_linked_strategies"
    item["data"] = {"setup_id": 42, "strategies": [strategy],
                    "strategy_count": 1, "complete": True}
    item["data"][field] = value
    assert not _confirmed_strategy_followup_source(exchange, **EXPECTED)


@pytest.mark.parametrize("change", [
    {"execution_completed_at": None},
    {"execution_completed_at": datetime.fromisoformat("2026-12-26T14:42:00")},
    {"followup_created_at": None},
    {"followup_created_at": datetime.fromisoformat("2026-12-26T14:42:00")},
    {"followup_created_at": datetime.fromisoformat("2026-12-26T14:41:59+00:00")},
])
def test_missing_naive_or_earlier_server_clocks_fail_closed(change):
    assert not _confirmed_strategy_followup_source(
        inventory_exchange(), **{**EXPECTED, **change})


@pytest.mark.parametrize("field,value", [
    ("strategy_id", 53),
    ("base_amount", "100"),
    ("currency", "USD"),
])
def test_direct_linked_strategy_rejects_wrong_target_or_value(field, value):
    exchange = inventory_exchange()
    item = exchange["tool_trace"][0]["result"]["results"][0]
    item["scope"] = "read_linked_strategy"
    item["data"] = item["data"]["setups"][0]["linked_strategies"][0]
    item["data"][field] = value
    assert not _confirmed_strategy_followup_source(exchange, **EXPECTED)


@pytest.mark.parametrize("mutation", [
    lambda x: x.update(run_id="different-run"),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"]["coverage"].update(owner_user_id=8),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"]["coverage"].update(run_id="different-run"),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"]["coverage"].update(read_at="2026-12-26T14:41:59+00:00"),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"].update(complete=False),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"]["coverage"].update(strategies_complete=False),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"]["setups"][0]["linked_strategies"][0].update(strategy_id=53),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"]["setups"][0]["linked_strategies"][0].update(base_amount="100"),
    lambda x: x["tool_trace"][0]["result"]["results"][0]["data"]["setups"][0]["linked_strategies"][0].update(currency="USD"),
    lambda x: x["tool_trace"][0]["result"].update(status="error"),
    lambda x: x["tool_trace"][0]["result"]["results"][0].update(status="unavailable"),
    lambda x: x["tool_trace"][0]["result"]["results"][0].update(availability="unavailable"),
])
def test_inventory_rejects_wrong_identity_value_staleness_and_incomplete_source(mutation):
    exchange = deepcopy(inventory_exchange())
    mutation(exchange)
    assert not _confirmed_strategy_followup_source(exchange, **EXPECTED)


def test_conflicting_duplicate_target_is_not_a_complete_single_fact():
    exchange = inventory_exchange()
    strategies = exchange["tool_trace"][0]["result"]["results"][0]["data"]["setups"][0]["linked_strategies"]
    strategies.append({**strategies[0], "base_amount": "100"})
    assert not _confirmed_strategy_followup_source(exchange, **EXPECTED)
