"""Provider boundary regressions. Use structural facts, never a fixed answer oracle."""
import asyncio
from copy import deepcopy
from datetime import datetime, timezone
import json

import pytest

from backend.services.finn_v2_read_time_projection import project_read_time_provenance
from backend.tests.test_finn_plan_choices import INVENTORY, inventory, setups, turn
from backend.tests.test_finn_plan_source_observation import _collection_member, _enrich, _reading, _status


def project(scope, source, data, status="completed"):
    return project_read_time_provenance({"results": [
        {"scope": scope, "source": source, "status": status, "data": data}]})["results"][0]["data"]


@pytest.mark.parametrize("frequency", ["monthly", "weekly", "daily"])
@pytest.mark.parametrize("mode", ["choose", "explain", None])
def test_actual_continuation_retains_discriminators_after_tool_choice(frequency, mode):
    first, other = setups()
    # Both names and chart intervals could mislead. The recurrence comes from the parent.
    first.update(setup_type="dca", dca_frequency=frequency, timeframe="1H")
    other.update(setup_type="trade", dca_frequency=frequency, timeframe="1D")
    raw = asyncio.run(inventory(verified=[other, first]))
    original = deepcopy(raw)
    log = []
    literal = "**provider**  Ω"
    result = turn(INVENTORY, {"asset": "SOL", "quote_currency": "EUR", "answer_mode": mode},
                  literal, log, message="Toon de opgeslagen gegevens van mijn periodieke plan.", source=raw)
    assert raw == original and result.response.text == literal
    assert len(log) == 2
    frame, = [json.loads(item["output"]) for item in log[-1]["input"]
              if item.get("type") == "function_call_output"]
    view = frame["results"][0]["data"]["saved_condition_comparison"]
    assert view["selects_setup"] is False
    assert [(r["setup_id"], r["chart_interval"], r["purchase_cadence"], r["setup_type"])
            for r in view["subjects"]] == [(12, "1D", None, "trade"), (4, "1H", frequency, "dca")]
    if mode == "choose":
        assert frame["plan_choice_count"] == 2
        assert log[-1]["tool_choice"] == "none"
        assert "saved_condition_comparison" in log[-1]["instructions"]
    elif mode == "explain":
        assert any(tool["name"] == "get_saved_bots" for tool in log[-1]["tools"])
    assert "retrieved this turn" not in log[0]["instructions"]
    assert "retrieved this turn" in log[1]["instructions"]
    assert "purchase_cadence" not in str(result.response.tool_trace)


@pytest.mark.parametrize("frequency", ["", False, {}, "custom", None])
def test_missing_cadence_and_siblings_are_not_guesses(frequency):
    a, b = setups()
    a.update(setup_type="dca", dca_frequency=frequency)
    b.update(setup_type="dca", dca_frequency="monthly")
    payload = asyncio.run(inventory(verified=[a, b], truncated=True))["results"][0]["data"]
    view = project("read_saved_setup_inventory", "setups", payload)["saved_condition_comparison"]
    assert [row["purchase_cadence"] for row in view["subjects"]] == [None, "monthly"]
    assert view["selects_setup"] is False


def test_retrieval_cannot_refresh_an_older_booking_or_worker_activity():
    data, member = _collection_member()
    _enrich(data, [_reading()])
    shown = project("read_saved_setup_inventory", "setups", data)
    snapshot = shown["setups"][0]["linked_bots"][0]["bot_snapshot"]
    assert "evidence_roles" not in member["bot_snapshot"]
    assert snapshot["evidence_roles"]["configuration_retrieval"] == "dated_read"
    assert snapshot["evidence_roles"]["execution_now"] == "not_attested"
    assert snapshot["evidence_roles"]["last_booking"] == "see_separate_booking_clock"
    assert snapshot["last_execution"]["booking_clock"]["zone_verified"] is False
    assert snapshot["evidence_roles"]["booking_instant"] == "unverified"
    member["bot_snapshot"]["last_execution"]["environment"] = "live"
    rejected = project("read_saved_setup_inventory", "setups", data)
    assert rejected["setups"][0]["linked_bots"][0]["bot_snapshot"]["evidence_roles"][
        "last_booking"] == "not_verified_here"


def test_retrieved_configuration_is_not_activity_or_an_inferred_fill():
    _, status = _status(_reading(fill_state=None))
    raw = status.model_dump(mode="json")
    view = project("read_bot_status", "bot_configs", raw)
    assert view["evidence_roles"]["configuration_retrieval"] == "dated_read"
    assert view["evidence_roles"]["last_booking"] == "not_verified_here"
    assert view["evidence_roles"]["execution_now"] == "not_attested"
    for patch in ({"read_at": None}, {"read_at": "2025-02-21T11:00:00"}, {"read_basis": "adapter_only"}):
        assert project("read_bot_status", "bot_configs", {**raw, **patch})[
            "evidence_roles"]["configuration_retrieval"] == "time_unverified"
    assert project("read_bot_status", "other", raw)["evidence_roles"]["configuration_retrieval"] == "time_unverified"


@pytest.mark.parametrize("verified", [True, False])
def test_reading_a_stored_observation_does_not_make_it_a_new_measurement(verified):
    stamp = datetime(2026, 8, 11, 12, 0, tzinfo=timezone.utc)
    source = {"source_observed_source_time_raw": stamp.isoformat(),
              "source_observed_zone_verified": verified}
    one = project("read_market_snapshot", "market_data", {**source, "as_of": "2026-10-10"})
    two = project("read_market_snapshot", "market_data", {**source, "as_of": "2026-12-10"})
    assert one["market_source_clock"] == two["market_source_clock"]
    assert one["market_source_clock"]["zone_verified"] is verified
    assert not two["evidence_roles"]["new_provider_measurement_by_this_read"]
    assert "evidence_roles" not in project("read_market_snapshot", "other", source)
    assert "evidence_roles" not in project("read_market_snapshot", "market_data", source, "partial")


def test_same_bot_legacy_history_does_not_become_a_ledger_proof():
    history = project("read_review_history", "reviews", {"paper_fills": [
        {"bot_id": 45, "pair": None, "decision_id": None, "source": "unlinked",
         "execution_source_time_raw": "2026-09-11T08:03:02"}]})
    assert history["evidence_roles"]["retrieval"] == "stored_history"
    assert history["paper_fills"][0]["execution_clock"]["zone_verified"] is False
    assert history["paper_fills"][0]["decision_id"] is None


def test_verified_booking_time_is_an_independent_instant_and_not_an_execution_now():
    data, member = _collection_member()
    at = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)
    _enrich(data, [_reading(recorded_at=at)])
    def evidence():
        view = project("read_saved_setup_inventory", "setups", data)
        return view["setups"][0]["linked_bots"][0]["bot_snapshot"]["evidence_roles"]
    assert evidence()["booking_instant"] == "attested"
    assert evidence()["execution_now"] == "not_attested"
    member["bot_id"] = False
    assert evidence()["configuration_retrieval"] == "time_unverified"
    assert evidence()["booking_instant"] == "unverified"


def test_repeated_cadence_remains_a_collection_without_any_implicit_selection():
    a, b = setups()
    for item in (a, b):
        item.update(setup_type="dca", dca_frequency="weekly")
    raw = asyncio.run(inventory(verified=[a, b]))
    log = []
    got = turn(INVENTORY, {"answer_mode": "choose"}, "Welke?", log,
               message="Vergelijk de mogelijkheden.", source=raw)
    assert got.response.tool_trace[0]["result"]["plan_choice_count"] == 2
    assert log[-1]["tool_choice"] == "none"
    assert len(log) == 2
