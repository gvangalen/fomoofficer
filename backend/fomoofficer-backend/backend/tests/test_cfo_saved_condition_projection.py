"""The native model sees exact per-field relationships, not a selected plan."""
from copy import deepcopy
from decimal import Decimal

import pytest
from backend.services.finn_v2_read_time_projection import project_read_time_provenance


def inventory():
    return {"results": [{"scope": "read_saved_setup_inventory", "status": "completed",
        "data": {"complete": False, "setup_count": 3, "asset_filter": "SOL",
            "setups": [
                {"setup_id": 1, "name": "Band", "symbol": "MSFT", "pair": None,
                 "timeframe": "4H", "setup_type": "trade", "min_benchmark_score": 0,
                 "max_benchmark_score": 75},
                {"setup_id": 2, "name": "Band", "symbol": "SOL", "pair": "SOL/EUR",
                 "pair_identity": "verified", "timeframe": "4H", "setup_type": "trade",
                 "min_benchmark_score": 0.0, "max_benchmark_score": 75},
                {"setup_id": 3, "name": "Daily", "symbol": "SOL", "pair": "SOL/EUR",
                 "pair_identity": "verified", "timeframe": "1D", "setup_type": "dca",
                 "dca_frequency": "weekly", "min_benchmark_score": None,
                 "max_benchmark_score": None}]}}]}


def projection(raw):
    return project_read_time_provenance(raw)["results"][0]["data"]


def test_equal_chart_intervals_do_not_borrow_other_setups_purchase_schedule():
    raw=inventory(); before=deepcopy(raw)
    data=projection(raw); comparison=data["saved_condition_comparison"]
    assert comparison["fields"]["timeframe"]["equal_value_groups"] == [
        {"value":"4H", "setup_ids":[1,2]}, {"value":"1D", "setup_ids":[3]}]
    assert comparison["fields"]["min_benchmark_score"] == {
        "equal_value_groups":[{"value":0,"setup_ids":[1,2]}],
        "unknown_setup_ids":[], "not_configured_setup_ids":[3]}
    assert comparison["scope"]=="returned_setup_rows_only"
    assert comparison["inventory_count_scope"]=="returned_filtered_or_incomplete_rows"
    assert comparison["selects_setup"] is False
    assert comparison["subjects"][0]["pair"] is None
    assert data["setups"][2]["dca_frequency"]=="weekly"
    assert raw==before


@pytest.mark.parametrize("value",[None,"",False,[],{}])
def test_unknown_timeframe_is_never_an_equal_value(value):
    raw=inventory(); raw["results"][0]["data"]["setups"][1]["timeframe"]=value
    field=projection(raw)["saved_condition_comparison"]["fields"]["timeframe"]
    assert field["unknown_setup_ids"]==[2]
    assert field["equal_value_groups"]==[
        {"value":"4H","setup_ids":[1]}, {"value":"1D","setup_ids":[3]}]


@pytest.mark.parametrize("value",[True,"invalid",float('inf'),float('nan'),{},[],"NaN","Infinity","1e999999999999999999999999",-1,101])
def test_invalid_bounds_do_not_become_numeric_conditions(value):
    raw=inventory(); raw["results"][0]["data"]["setups"][1]["min_benchmark_score"]=value
    field=projection(raw)["saved_condition_comparison"]["fields"]["min_benchmark_score"]
    assert field["unknown_setup_ids"]==[2]
    assert field["equal_value_groups"]==[{"value":0,"setup_ids":[1]}]


@pytest.mark.parametrize("identity",[1,None,True,0,-1,"2"])
def test_ambiguous_or_invalid_identity_cannot_authorize_equality(identity):
    raw=inventory();raw["results"][0]["data"]["setups"][1]["setup_id"]=identity
    comparison=projection(raw)["saved_condition_comparison"]
    assert comparison["status"]=="unavailable" and "fields" not in comparison


def test_noncompleted_inventory_has_no_comparison_claim():
    raw=inventory();raw["results"][0]["status"]="unavailable"
    assert "saved_condition_comparison" not in projection(raw)


def test_database_decimal_json_strings_share_numeric_values_not_other_fields():
    from backend.services.finn_v2_responses_read_executor import to_json_safe
    raw=inventory()
    setups=raw["results"][0]["data"]["setups"]
    setups[0]["min_benchmark_score"]=Decimal("61.00")
    setups[1]["min_benchmark_score"]=61
    safe=to_json_safe(raw)
    assert safe["results"][0]["data"]["setups"][0]["min_benchmark_score"]=="61.00"
    comparison=projection(safe)["saved_condition_comparison"]
    assert comparison["fields"]["min_benchmark_score"]["equal_value_groups"]==[
        {"value":"61.00","setup_ids":[1,2]}]
    assert "differ only" not in comparison["meaning"]
    assert "other fields require separate comparison" in comparison["meaning"]
    assert comparison["fields"]["timeframe"]["equal_value_groups"][-1]=={
        "value":"1D","setup_ids":[3]}
