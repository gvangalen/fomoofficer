"""The model receives source registration dates, without invented source instants."""

import asyncio
from copy import deepcopy
from datetime import date, datetime, timezone
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.services.finn_v2_read_time_projection import project_read_time_provenance
from backend.services.finn_v2_responses_loop import FinnResponsesLoop
from backend.services.finn_v2_tool_adapters.score_tool_adapter import ScoreToolAdapter
from backend.services.score_source_registration_dates import (
    score_source_registration_provenance,
    stored_registration_date,
)


def _assessment():
    return {
        "symbol": "AAPL", "as_of": date(2026, 12, 26), "source_status": "unverified_scores",
        "benchmark_score": None, "benchmark_weights": None,
        "reported_scores": {"market_score": None, "macro_score": None, "technical_score": None},
        "component_source_status": {"market_score": "fresh", "macro_score": "stale_source",
                                    "technical_score": "missing_score"},
        "component_source_observed_at": {
            "market": {"price": "2026-12-24T21:17:00"},
            "macro": {"monthly": "2026-12-01T00:00:00"},
            "technical": {"rsi": None},
        },
        "verified_indicator_names": {"market": ["price"], "macro": [], "technical": []},
        "component_indicator_source_status": {"market": {"price": "fresh"},
                                               "macro": {"monthly": "stale"}},
        "component_status_explanation": {},
    }


def _saved_row():
    return {"indicator_evidence": {"market": {"price": {
        "score": 55, "source_observed_at": "2026-12-24T21:17:00",
    }}, "macro": {"monthly": {"score": 12, "source_observed_at": "2026-12-01T00:00:00"}}}}


def _partial_assessment_and_row():
    assessment = _assessment()
    assessment["component_source_observed_at"] = {
        "macro": {}, "market": {}, "technical": {"rsi": "2026-12-24T19:11:00"},
    }
    assessment["verified_indicator_names"] = {"macro": [], "market": [], "technical": ["rsi"]}
    assessment["component_source_status"] = {
        "macro_score": "missing_score", "market_score": "missing_score", "technical_score": "fresh",
    }
    assessment["reported_scores"]["technical_score"] = 40
    saved = {"indicator_evidence": {"technical": {"rsi": {
        "score": 40, "source_observed_at": "2026-12-24T19:11:00",
    }}}}
    return assessment, saved


def _score_result(assessment=None, saved_row=None):
    adapter = ScoreToolAdapter(object())
    adapter.context = SimpleNamespace(
        benchmark_for_asset=AsyncMock(return_value=assessment or _assessment()),
        matches=SimpleNamespace(last_source_row=_saved_row() if saved_row is None else saved_row),
        market_data=None,
    )
    result = asyncio.run(adapter.execute(user_id=7, asset="AAPL", quote_currency="USD"))
    return {"scope": "read_asset_scores", "status": "completed",
            "checked_at": "2026-12-26T12:00:00+00:00",
            "data": result["data"].model_dump(mode="json")}


@pytest.mark.parametrize("value,expected", [
    (datetime(2026, 12, 24, 21, 17), "2026-12-24"),
    (date(2026, 12, 24), "2026-12-24"),
    ("2026-12-24T21:17:00.123456", "2026-12-24"),
    ("2026-12-24", "2026-12-24"),
    ("2026-12-24T21:17:00+00:00", None),
    (datetime(2026, 12, 24, tzinfo=timezone.utc), None),
    ("2026-12-24T99:17:00", None),
    ("2026-12-24T21:17:00+01:00", None),
])
def test_original_stored_date_excludes_legacy_zone_alias(value, expected):
    assert stored_registration_date(value) == expected


def test_producer_projection_keeps_report_check_and_indicator_roles_distinct():
    row = _score_result()
    raw = {"results": [row]}
    original = deepcopy(raw)
    shown = project_read_time_provenance(raw)["results"][0]
    assert raw == original
    data = shown["data"]
    assert data["as_of"] == "2026-12-26"
    assert shown["score_check_clock"]["utc"] == "2026-12-26T12:00:00+00:00"
    assert data["component_source_observed_at"] == {
        "market": {"price": "2026-12-24"}, "macro": {"monthly": "2026-12-01"},
        "technical": {"rsi": None},
    }
    assert data["component_source_observed_at_role"] == "stored_registration_date_only"
    assert data["component_source_clock_confidence"] == {
        "recorded_time": None, "precision": "unknown", "source_zone": "unknown",
        "zone_verified": False, "instant": None,
    }
    assert data["indicator_evidence"]["market"]["price"]["source_observed_at"] == "2026-12-24"
    assert "macro" not in data["indicator_evidence"]
    assert data["source_registration_completeness"] == {
        "scope": "returned_configured_source_rows_only", "returned_component_rows": 3,
        "stored_component_dates_present": 2, "returned_scored_evidence_rows": 1,
        "verified_scored_evidence_dates_present": 1, "configured_total_known": False,
    }
    assert "oldest_indicator_source_observed_at" not in data
    assert "source_registration_date_provenance" not in data
    assert row["data"]["component_source_observed_at"]["market"]["price"].endswith("+00:00")


def test_legacy_or_malformed_provenance_never_supplies_a_registration_date():
    row = _score_result()
    for provenance in (None, {}, {"basis": "owner_indicator_rows_pre_legacy_display",
                                  "component_dates": {"market": {"price": "2026-12-24"}},
                                  "scored_evidence_dates": {}, "completeness": {}}):
        modified = deepcopy(row)
        modified["data"]["source_registration_date_provenance"] = provenance
        data = project_read_time_provenance({"results": [modified]})["results"][0]["data"]
        assert "component_source_observed_at" not in data
        assert "source_registration_completeness" not in data
        assert "source_observed_at" not in data["indicator_evidence"]["market"]["price"]
        assert data["indicator_evidence"]["market"]["price"]["source_clock"]["instant"] is None


def test_rejected_quote_cannot_relabel_registration_dates_as_another_pair():
    adapter = ScoreToolAdapter(object())
    adapter.context = SimpleNamespace(
        benchmark_for_asset=AsyncMock(return_value=_assessment()),
        matches=SimpleNamespace(last_source_row=_saved_row()), market_data=None,
    )
    raw_data = asyncio.run(adapter.execute(user_id=7, asset="AAPL", quote_currency="EUR"))["data"]
    assert raw_data.source_status == "unavailable"
    assert raw_data.pair is None
    assert raw_data.source_registration_date_provenance == {}
    shown = project_read_time_provenance({"results": [{
        "scope": "read_asset_scores", "data": raw_data.model_dump(mode="json")}]})["results"][0]["data"]
    assert "component_source_observed_at" not in shown
    assert "source_registration_completeness" not in shown


def test_date_only_and_aware_legacy_rows_remain_distinct_in_model_view():
    assessment = _assessment()
    assessment["component_source_observed_at"]["market"]["price"] = "2026-12-24"
    assessment["component_source_observed_at"]["macro"]["monthly"] = "2026-12-01T00:00:00+00:00"
    row = _score_result(assessment)
    shown = project_read_time_provenance({"results": [row]})["results"][0]["data"]
    assert shown["component_source_observed_at"]["market"]["price"] == "2026-12-24"
    assert shown["component_source_observed_at"]["macro"]["monthly"] is None
    assert shown["component_source_clock_confidence"]["precision"] == "unknown"
    assert shown["component_source_clock_confidence"]["instant"] is None
    assert shown["source_registration_completeness"]["stored_component_dates_present"] == 1


def test_real_partial_empty_categories_keep_registration_date_and_reprojection_fails_closed():
    assessment, saved = _partial_assessment_and_row()
    raw = {"results": [_score_result(assessment, saved)]}
    original = deepcopy(raw)
    projected = project_read_time_provenance(raw)
    assert raw == original
    row = projected["results"][0]
    assert row["data"]["benchmark_score"] is None
    assert row["data"]["reported_scores"]["technical_score"] == 40
    assert row["data"]["component_source_observed_at"] == {
        "macro": {}, "market": {}, "technical": {"rsi": "2026-12-24"},
    }
    assert row["data"]["indicator_evidence"]["technical"]["rsi"]["source_observed_at"] == "2026-12-24"
    assert row["data"]["source_registration_completeness"]["returned_component_rows"] == 1
    assert row["score_check_clock"]["zone_verified"] is True
    with pytest.raises(ValueError, match="read_time_model_view_reprojection"):
        project_read_time_provenance(projected)
    assert projected["results"][0]["data"]["component_source_observed_at"]["technical"]["rsi"] == "2026-12-24"


def test_mixed_and_partial_evidence_dates_are_row_local():
    assessment = _assessment()
    assessment["component_source_observed_at"]["macro"]["monthly"] = "2026-12-01T00:00:00+00:00"
    assessment["component_source_observed_at"]["technical"]["rsi"] = "malformed"
    assessment["verified_indicator_names"]["macro"] = ["monthly"]
    verified = {"market": {"price": {"score": 55, "source_observed_at": "2026-12-24T21:17:00"}},
                "macro": {"monthly": {"score": 12, "source_observed_at": "2026-12-01T00:00:00+00:00"}}}
    provenance = score_source_registration_provenance(assessment, verified)
    assert provenance["component_dates"] == {
        "market": {"price": "2026-12-24"}, "macro": {"monthly": None},
        "technical": {"rsi": None},
    }
    assert provenance["scored_evidence_dates"] == {"market": {"price": "2026-12-24"}}
    assert provenance["completeness"]["returned_scored_evidence_rows"] == 2
    assert provenance["completeness"]["verified_scored_evidence_dates_present"] == 1


def test_setup_market_matches_producer_uses_same_original_row_dates(monkeypatch):
    from backend.services import finn_v2_tool_execution_service as execution_module

    assessment = {**_assessment(), "matches": []}
    context = SimpleNamespace(
        benchmark_for_asset=AsyncMock(return_value=assessment),
        matches=SimpleNamespace(last_source_row=_saved_row()),
    )
    monkeypatch.setattr(execution_module, "FinnSharedContextService", lambda _session: context)
    service = object.__new__(execution_module.FinnV2ToolExecutionService)
    service.session = object()
    service.resolver = SimpleNamespace(_coerce_int=int)
    service._ensure_asset = AsyncMock(return_value={"asset": "AAPL"})
    service._resolve_read_market_scope = AsyncMock(return_value={
        "market_id": None, "quote_currency": "USD"})
    output = asyncio.run(service._dispatch_tool(
        tool_name="read_setup_market_matches", user_id=7,
        selector={"asset": "AAPL", "quote_currency": "USD"}, run=None, shared_state={},
    ))
    raw = {"results": [{"scope": "read_setup_market_matches", "status": "completed",
                        "checked_at": "2026-12-26T12:00:00+00:00",
                        "data": output["data"].model_dump(mode="json")}]}
    shown = project_read_time_provenance(raw)["results"][0]["data"]
    assert shown["component_source_observed_at"]["market"]["price"] == "2026-12-24"
    assert shown["indicator_evidence"]["market"]["price"]["source_observed_at"] == "2026-12-24"
    assert "oldest_indicator_source_observed_at" not in shown
    assert raw["results"][0]["data"]["component_source_observed_at"]["market"]["price"].endswith("21:17:00")


def test_actual_responses_function_call_output_contains_only_safe_source_dates():
    row = _score_result(*_partial_assessment_and_row())
    raw_source = {"status": "completed", "results": [row]}
    raw_before = deepcopy(raw_source)
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                call = SimpleNamespace(type="function_call", call_id="score-1",
                                       name="get_current_asset_scores",
                                       arguments=json.dumps({"asset": "AAPL", "quote_currency": "USD"}))
                return SimpleNamespace(id="first", status="completed", output_text="", output=[call])
            return SimpleNamespace(id="second", status="completed", output_text="De bronregistratie is gedateerd.", output=[])

    fake = Responses()
    async def execute(_call):
        # A handler may give the loop a compact model output as well as its
        # unchanged private trace result. Both must originate from raw data.
        return {**deepcopy(raw_source), "_model_output": deepcopy(raw_source)}

    loop = FinnResponsesLoop(client=SimpleNamespace(responses=fake), executor=execute)
    result = asyncio.run(loop.run(message="Wat is de AAPL scorebron?", instructions="FINN",
                                  model_led_coach=True, read_only_turn=True, native_read_turn=True))
    assert raw_source == raw_before
    assert result.tool_trace[0]["result"]["results"][0]["data"]["component_source_observed_at"] == row["data"]["component_source_observed_at"]
    visible = [item for item in fake.requests[1]["input"] if item.get("type") == "function_call_output"]
    assert len(visible) == 1
    output = json.loads(visible[0]["output"])
    shown = output["results"][0]
    assert shown["data"]["component_source_observed_at"]["technical"]["rsi"] == "2026-12-24"
    assert shown["data"]["component_source_observed_at"]["macro"] == {}
    assert shown["data"]["indicator_evidence"]["technical"]["rsi"]["source_observed_at"] == "2026-12-24"
    assert shown["data"]["benchmark_score"] is None
    assert shown["score_check_clock"]["zone_verified"] is True
    assert "oldest_indicator_source_observed_at" not in visible[0]["output"]
    assert "2026-12-24T19:11:00+00:00" not in visible[0]["output"]


def test_data_only_read_serializes_partial_source_once_from_raw_trace():
    from backend.services.finn_v2_data_only_read import DataOnlyReadCatalog

    assessment, saved = _partial_assessment_and_row()
    raw = {"status": "completed", "results": [_score_result(assessment, saved)]}
    original = deepcopy(raw)

    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                call = SimpleNamespace(type="function_call", call_id="partial-score",
                                       name="get_current_asset_scores",
                                       arguments=json.dumps({"asset": "AAPL", "quote_currency": "USD"}))
                return SimpleNamespace(id="first", status="completed", output_text="", output=[call])
            return SimpleNamespace(id="second", status="completed", output_text="Technische score 40; benchmark onbekend.", output=[])

    fake = Responses()
    async def execute(_call):
        return raw

    loop = FinnResponsesLoop(client=SimpleNamespace(responses=fake), executor=execute,
                             catalog=DataOnlyReadCatalog())
    asyncio.run(loop.run_data_only_read(message="Wat weten de scorebronnen?"))
    assert raw == original
    visible = [item for item in fake.requests[1]["input"] if item.get("type") == "function_call_output"]
    assert len(visible) == 1
    output = json.loads(visible[0]["output"])
    score = output["results"][0]
    assert score["data"]["component_source_observed_at"]["technical"]["rsi"] == "2026-12-24"
    assert score["data"]["benchmark_score"] is None
    assert score["score_check_clock"]["zone_verified"] is True
    assert "oldest_indicator_source_observed_at" not in visible[0]["output"]
