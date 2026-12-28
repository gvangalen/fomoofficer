from copy import deepcopy
from datetime import datetime, timezone
from unittest.mock import AsyncMock
import asyncio
import json
from types import SimpleNamespace

from backend.services.finn_v2_read_time_projection import project_read_time_provenance


def test_unknown_decision_zone_is_not_presented_as_utc_or_cet():
    raw = {"results": [
        {"scope": "read_review_history", "status": "completed", "data": {
            "typed_items_complete": False,
            "items": ["Legacy decision at 2026-11-27T10:09:17+01:00"],
            "latest_bot_decisions": [{
                "decision_id": 7,
                "decision_source_time_raw": "2026-11-27T09:09:17",
                "decision_time_basis": "legacy_naive_utc_convention",
                "decision_time_zone_verified": False,
                "decision_at": "2026-11-27T09:09:17Z",
                "decision_at_amsterdam": "2026-11-27T10:09:17+01:00",
            }],
        }},
        {"scope": "read_bot_status", "source": "bot_configs", "data": {
            "latest_decision": {
                "decision_source_time_raw": "2026-11-27T09:09:17",
                "decision_time_basis": "legacy_naive_utc_convention",
                "decision_time_zone_verified": False,
                "decision_at": "2026-11-27T09:09:17Z",
                "decision_at_amsterdam": "2026-11-27T10:09:17+01:00",
            },
        }},
    ]}
    before = deepcopy(raw)
    projected = project_read_time_provenance(raw)
    assert raw == before
    review = projected["results"][0]["data"]["latest_bot_decisions"][0]
    assert "items" not in projected["results"][0]["data"]
    status = projected["results"][1]["data"]["latest_decision"]
    for row in (review, status):
        assert row["decision_clock"]["zone_verified"] is False
        assert row["decision_clock"]["recorded_date"] == "2026-11-27"
        assert row["decision_clock"]["recorded_time"] == "09:09:17"
        assert row["decision_clock"]["instant"] is None
        assert "decision_at" not in row
        assert "decision_at_amsterdam" not in row


def test_aware_source_is_attested_only_with_positive_flag():
    source = {"results": [{"scope": "read_review_history", "data": {
        "latest_bot_decisions": [{
            "decision_source_time_raw": "2026-11-27T09:09:17+00:00",
            "decision_time_zone_verified": True,
            "decision_time_basis": "saved_aware_decision_event",
        }],
    }}]}
    verified = project_read_time_provenance(source)["results"][0]["data"]["latest_bot_decisions"][0]
    assert verified["decision_clock"]["zone_verified"] is True
    assert verified["decision_clock"]["utc"] == "2026-11-27T09:09:17+00:00"
    source["results"][0]["data"]["latest_bot_decisions"][0]["decision_time_zone_verified"] = False
    unverified = project_read_time_provenance(source)["results"][0]["data"]["latest_bot_decisions"][0]
    assert unverified["decision_clock"]["zone_verified"] is False
    assert unverified["decision_clock"]["instant"] is None


def test_report_generation_does_not_promote_legacy_normalized_alias():
    raw = {"results": [{"scope": "read_latest_report", "data": {
        "generated_at": "2026-11-27T09:09:17+00:00",
        "generated_at_amsterdam": "2026-11-27 10:09:17 CET",
        "generation_source_time_raw": "2026-11-27T09:09:17",
        "generation_time_zone_verified": False,
    }}]}
    before = deepcopy(raw)
    projected = project_read_time_provenance(raw)["results"][0]["data"]
    assert raw == before
    assert projected["generation_clock"]["zone_verified"] is False
    assert projected["generation_clock"]["recorded_time"] == "09:09:17"
    assert "generated_at" not in projected and "generated_at_amsterdam" not in projected
    raw["results"][0]["data"].update({
        "generation_source_time_raw": "2026-11-27T09:09:17+00:00",
        "generation_time_zone_verified": True,
    })
    verified = project_read_time_provenance(raw)["results"][0]["data"]
    assert verified["generation_clock"]["zone_verified"] is True
    assert verified["generation_clock"]["utc"] == "2026-11-27T09:09:17+00:00"


def test_current_decision_and_older_report_snapshot_keep_distinct_model_clock_roles():
    report_bot = {"bot_id": 7, "latest_decision": {
        "at_amsterdam": "2026-12-27 05:15:33 CET", "reason": "old hold",
    }}
    raw = {"results": [
        {"scope": "read_review_history", "status": "completed", "data": {
            "latest_bot_decisions": [{"bot_id": 7, "decision_source_time_raw":
                "2026-12-27 22:45:18.108372", "decision_time_zone_verified": False,
                "decision_at_amsterdam": "2026-12-27 23:45:18 CET"}],
        }},
        {"scope": "read_latest_report", "status": "completed", "data": {
            "score_source_snapshot": {"report_v2": {"automation": {"bots": [report_bot]}}},
        }},
    ]}
    before = deepcopy(raw)
    model = project_read_time_provenance(raw)
    assert raw == before
    current = model["results"][0]["data"]["latest_bot_decisions"][0]
    assert current["decision_clock"]["source_zone"] == "unknown"
    assert current["decision_clock"]["instant"] is None
    historical = model["results"][1]["data"]["score_source_snapshot"]["report_v2"]["automation"]["bots"][0]
    assert "latest_decision" not in historical
    decision = historical["decision_in_saved_report"]
    assert decision["clock"]["basis"] == "historical_report_decision_without_attested_source"
    assert decision["clock"]["zone_verified"] is False
    assert decision["clock"]["instant"] is None
    assert "legacy_display_unverified" not in decision
    assert "at_amsterdam" not in decision and "at" not in decision


def test_actual_responses_loop_sdk_round_receives_distinct_current_and_historical_roles():
    from backend.services.finn_v2_responses_loop import FinnResponsesLoop

    class _Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(id="read-1", status="completed", output_text="", output=[
                    SimpleNamespace(type="function_call", call_id="call-1",
                                    name="get_decision_history", arguments=json.dumps({
                                        "asset": "AAPL", "timeframe": None,
                                        "selection_scope": "single_subject", "report_date": None}))])
            return SimpleNamespace(id="answer-1", status="completed", output_text="Nog geen tijdclaim.", output=[])

    raw = {"status": "completed", "results": [
        {"scope": "read_review_history", "status": "completed", "data": {
            "latest_bot_decisions": [{"decision_source_time_raw": "2026-12-27 22:45:18",
                                      "decision_time_zone_verified": False}] }},
        {"scope": "read_latest_report", "status": "completed", "data": {
            "score_source_snapshot": {"report_v2": {"automation": {"bots": [
                {"latest_decision": {"at_amsterdam": "2026-12-27 05:15:33 CET", "reason": "old hold"}}]}}}}},
    ]}
    before = deepcopy(raw)
    responses = _Responses()
    asyncio.run(FinnResponsesLoop(
        client=SimpleNamespace(responses=responses), executor=AsyncMock(return_value=raw),
    ).run(message="Wanneer was de laatste beslissing?", instructions="Lees de bron.", model_led_coach=True))
    assert raw == before
    output = next(item["output"] for item in responses.requests[1]["input"]
                  if item.get("type") == "function_call_output")
    sdk = json.loads(output)
    current = sdk["results"][0]["data"]["latest_bot_decisions"][0]
    historical = sdk["results"][1]["data"]["score_source_snapshot"]["report_v2"]["automation"]["bots"][0]
    assert current["decision_clock"]["source_zone"] == "unknown"
    assert current["decision_clock"]["instant"] is None
    assert historical["decision_in_saved_report"]["clock"]["instant"] is None
    assert "05:15" not in output and "at_amsterdam" not in output


def test_report_adapter_attests_only_aware_source_timestamp():
    from backend.services.finn_v2_tool_adapters.report_tool_adapter import ReportToolAdapter
    adapter = ReportToolAdapter(object())
    row = {"id": 1, "report_date": datetime(2026, 11, 27).date(),
           "generated_at": datetime(2026, 11, 27, 9, 9, 17)}
    adapter.repository.get_latest_report = AsyncMock(return_value=row)
    naive = asyncio.run(adapter.execute(user_id=7, asset="", selector={}))['data']
    assert naive.generation_source_time_raw == "2026-11-27T09:09:17"
    assert naive.generation_time_zone_verified is False
    row["generated_at"] = row["generated_at"].replace(tzinfo=timezone.utc)
    aware = asyncio.run(adapter.execute(user_id=7, asset="", selector={}))['data']
    assert aware.generation_time_zone_verified is True
    assert aware.generation_source_time_raw == "2026-11-27T09:09:17+00:00"
def test_score_retrieval_clock_does_not_attest_stale_indicator_source():
    from backend.services.finn_v2_read_time_projection import project_read_time_provenance

    raw = {"results": [{"scope": "read_asset_scores", "status": "completed",
             "checked_at": "2026-12-26T12:00:00+00:00",
             "score_temporality": {"policy_status": "unavailable",
                 "checked_at": "2026-12-26T12:00:00+00:00",
                 "oldest_indicator_source_observed_at": "2026-11-01T10:00:00+00:00",
                 "source_clock_valid": True},
             "data": {"source_status": "stale", "component_source_status": {"macro_score": "stale"},
                      "oldest_indicator_source_observed_at": "2026-11-01T10:00:00"}}]}
    shown = project_read_time_provenance(raw)
    row = shown["results"][0]
    assert row["score_check_clock"]["basis"] == "owner_score_retrieval_check"
    assert row["score_temporality"]["policy_status"] == "unavailable"
    assert row["score_temporality"]["indicator_source_clock"]["zone_verified"] is False
    assert "oldest_indicator_source_observed_at" not in row["score_temporality"]
    assert "oldest_indicator_source_observed_at" not in row["data"]
    assert raw["results"][0]["score_temporality"]["source_clock_valid"] is True


def test_legacy_only_text_survives_without_becoming_a_source_clock():
    raw = {"results": [{"scope": "read_review_history", "status": "completed", "data": {
        "typed_items_complete": False,
        "items": ["Legacy only detail; alleged time 2026-11-27T10:09:17+01:00"],
    }}]}
    before = deepcopy(raw)
    shown = project_read_time_provenance(raw)["results"][0]["data"]
    assert raw == before
    assert shown["items"] == before["results"][0]["data"]["items"]
    assert shown["presentation_items_status"] == "unverified_legacy_only"
    assert shown["presentation_items_are_verified_facts"] is False
    assert "decision_clock" not in shown and "as_of" not in shown
    assert "presentation_items_omitted_from_model_view" not in shown


def test_attested_complete_empty_history_does_not_restore_generated_text():
    raw = {"results": [{"scope": "read_review_history", "data": {
        "typed_items_complete": True, "items": ["Generated presentation"],
        "recent_bot_decisions": [], "closed_trades": [],
    }}]}
    shown = project_read_time_provenance(raw)["results"][0]["data"]
    assert "items" not in shown
    assert shown["presentation_items_omitted_from_model_view"] is True
