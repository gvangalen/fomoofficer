"""Shared local READ source boundaries: exact assets and attested clocks."""

import asyncio
from copy import deepcopy
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import json

from backend.infrastructure.repositories.asset_catalog_repository import AssetCatalogRepository
from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.infrastructure.repositories.setup_repository import SetupRepository
from backend.services.finn_v2_data_only_read import (
    DataOnlyOwnerLookup, DataOnlyReadCatalog, _read_time_provenance,
)
from backend.services.finn_v2_tool_adapters.display_source_moment import source_moment_provenance
from backend.services.finn_v2_responses_loop import FinnResponsesLoop


def _owner_reader(monkeypatch, *, catalog_rows=None, owner_symbols=(), read_payload=None):
    catalog_rows = catalog_rows or {}

    async def search(self, query, limit=101):
        return catalog_rows.get(query, [])

    async def get_assets(self, symbols):
        return {}

    async def setups(self, user_id, setup_type=None):
        assert user_id == 7
        return [{"symbol": value} for value in owner_symbols]

    async def bots(self, user_id):
        assert user_id == 7
        return []

    monkeypatch.setattr(AssetCatalogRepository, "lookup_exact_reference", search)
    monkeypatch.setattr(AssetCatalogRepository, "get_assets", get_assets)
    monkeypatch.setattr(SetupRepository, "get_all_setups", setups)
    monkeypatch.setattr(BotRepository, "get_bot_configs", bots)
    calls = []

    async def read(call):
        calls.append(call)
        return read_payload or {"status": "completed", "results": [{
            "scope": "read_saved_setup_inventory", "status": "completed",
            "data": {"setups": [], "complete": True},
        }]}

    @asynccontextmanager
    async def sessions():
        yield object()

    return DataOnlyOwnerLookup(read_executor=read, session_factory=sessions,
                               user_id=7), calls


def test_catalog_symbol_name_and_caption_reach_same_owner_filter(monkeypatch):
    owner, calls = _owner_reader(monkeypatch)
    catalog = DataOnlyReadCatalog()
    for label in ("MSFT", "Microsoft", "Microsoft (MSFT)"):
        result = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
            "asset": label, "quote_currency": "USD",
        })))
        assert result["status"] == "completed"
        assert result["results"][0]["data"]["setups"] == []
        assert calls[-1].inputs == {"asset": "MSFT", "quote_currency": "USD"}
    assert len(calls) == 3
    asyncio.run(owner(catalog.validate("get_saved_bots", {
        "asset": "Microsoft", "environment": "paper",
    })))
    assert calls[-1].inputs == {"asset": "MSFT", "environment": "paper"}


def test_unknown_is_not_a_zero_row_read_and_owner_custom_symbol_survives(monkeypatch):
    owner, calls = _owner_reader(monkeypatch, owner_symbols=("OWNX",))
    catalog = DataOnlyReadCatalog()
    unknown = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "NOTREGISTERED", "quote_currency": None,
    })))
    assert unknown == {"status": "unavailable", "reason": "asset_reference_unresolved",
                       "results": []}
    assert calls == []
    owned = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "OWNX", "quote_currency": None,
    })))
    assert owned["status"] == "completed"
    assert calls[-1].inputs["asset"] == "OWNX"


def test_registered_inactive_asset_name_can_still_read_owner_history(monkeypatch):
    owned_history = {"status": "completed", "results": [{
        "scope": "read_review_history", "status": "completed",
        "source": "bot_decisions_and_finn_trade_reviews",
        "data": {"latest_bot_decisions": [{"bot_id": 92, "decision_id": 7,
                                           "symbol": "OLDX", "action": "hold"}]},
    }]}
    owner, calls = _owner_reader(monkeypatch, catalog_rows={"Old Asset": [
        {"symbol": "OLDX", "display_name": "Old Asset", "is_active": False},
    ]}, read_payload=owned_history)
    catalog = DataOnlyReadCatalog()
    result = asyncio.run(owner(catalog.validate("get_decision_history", {
        "asset": "Old Asset", "timeframe": None, "report_date": None,
    })))
    assert result["status"] == "completed"
    assert calls[-1].inputs["asset"] == "OLDX"
    assert result["results"][0]["data"]["latest_bot_decisions"][0]["bot_id"] == 92
    assert result["asset_reference"] == {
        "symbol": "OLDX", "registered_active": False,
        "resolution_source": "registered_catalog",
        "authority": "lookup_only_not_trading_permission",
    }


def test_ambiguous_catalog_name_and_conflicting_pair_never_read_owner(monkeypatch):
    owner, calls = _owner_reader(monkeypatch, catalog_rows={"Atlas": [
        {"symbol": "ATL1", "display_name": "Atlas", "is_active": True},
        {"symbol": "ATL2", "display_name": "Atlas", "is_active": True},
    ]})
    catalog = DataOnlyReadCatalog()
    ambiguous = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "Atlas", "quote_currency": None,
    })))
    assert ambiguous["status"] == "needs_input"
    assert ambiguous["reason"] == "asset_reference_ambiguous"
    assert ambiguous["candidates"] == ["ATL1", "ATL2"]
    conflicting_caption = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "Microsoft (ETH)", "quote_currency": None,
    })))
    assert conflicting_caption["reason"] == "asset_reference_caption_conflict"
    unverified_caption = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "Invented Caption (MSFT)", "quote_currency": None,
    })))
    assert unverified_caption["reason"] == "asset_reference_caption_unverified"
    conflict = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "MSFT/EUR", "quote_currency": "USD",
    })))
    assert conflict["reason"] == "asset_reference_pair_conflict"
    assert calls == []


def test_known_pair_filter_is_exact_and_unsupported_pair_is_unavailable(monkeypatch):
    owner, calls = _owner_reader(monkeypatch)
    catalog = DataOnlyReadCatalog()
    result = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "MSFT/USD", "quote_currency": None,
    })))
    assert result["status"] == "completed"
    assert calls[-1].inputs == {"asset": "MSFT", "quote_currency": "USD"}
    unsupported = asyncio.run(owner(catalog.validate("get_decision_history", {
        "asset": "MSFT/USD", "timeframe": None, "report_date": None,
    })))
    assert unsupported["reason"] == "asset_reference_pair_filter_unavailable"
    invalid_quote = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "MSFT/UNKNOWN", "quote_currency": None,
    })))
    assert invalid_quote["reason"] == "asset_reference_quote_invalid"
    assert len(calls) == 1


def test_catalog_failure_and_coverage_limit_are_not_reported_as_unknown(monkeypatch):
    owner, calls = _owner_reader(monkeypatch)
    catalog = DataOnlyReadCatalog()

    async def broken(self, reference, limit=101):
        raise RuntimeError("database is unavailable")

    monkeypatch.setattr(AssetCatalogRepository, "lookup_exact_reference", broken)
    failed = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "MSFT", "quote_currency": None,
    })))
    assert failed["reason"] == "asset_catalog_unavailable"
    assert calls == []

    async def truncated(self, reference, limit=101):
        return [{"symbol": f"X{i}", "display_name": reference}
                for i in range(limit)]

    monkeypatch.setattr(AssetCatalogRepository, "lookup_exact_reference", truncated)
    limited = asyncio.run(owner(catalog.validate("get_saved_setup_inventory", {
        "asset": "MSFT", "quote_currency": None,
    })))
    assert limited["reason"] == "asset_catalog_incomplete"
    assert calls == []


def test_repository_exact_lookup_keeps_inactive_rows_and_bound_query():
    class Rows:
        def fetchall(self):
            return [type("Row", (), {"_mapping": {
                "symbol": "OLDX", "display_name": "Old Asset", "is_active": False,
            }})()]

    class Session:
        async def execute(self, query, params):
            sql = str(query).lower()
            assert "lower(symbol)" in sql and "lower(display_name)" in sql
            assert "is_active = true" not in sql
            assert params == {"reference": "Old Asset", "limit": 101}
            return Rows()

    rows = asyncio.run(AssetCatalogRepository(Session()).lookup_exact_reference("Old Asset"))
    assert rows == [{"symbol": "OLDX", "display_name": "Old Asset", "is_active": False}]


def test_clock_display_verifies_aware_dst_and_never_promotes_naive_or_legacy():
    before = source_moment_provenance(
        "2026-03-29T00:30:00+00:00", basis="market_source_observation",
        zone_verified=True)
    after = source_moment_provenance(
        "2026-03-29T01:30:00+00:00", basis="market_source_observation",
        zone_verified=True)
    assert before["amsterdam"] == "2026-03-29 01:30:00 CET"
    assert after["amsterdam"] == "2026-03-29 03:30:00 CEST"
    assert before["source_zone"] == "+0000"
    assert before["zone_verified"] is True
    for value, verified in (("2026-11-27T10:01:00", True),
                            ("2026-11-27T10:01:00+00:00", False)):
        clock = source_moment_provenance(
            value, basis="legacy_naive_utc_convention", zone_verified=verified)
        assert clock["zone_verified"] is False
        assert clock["utc"] is None and clock["amsterdam"] is None


def test_review_source_projection_keeps_unverified_event_separate_from_read_clock():
    source = {"status": "completed", "results": [{
        "scope": "read_review_history", "status": "completed",
        "source": "bot_decisions_and_finn_trade_reviews",
        "data": {"paper_fills": [{
            "execution_id": 1, "executed_at": "2026-11-27T10:01:00+00:00",
            "execution_source_time_raw": "2026-11-27T10:01:00",
            "execution_time_zone_verified": False,
            "execution_time_basis": "paper_order_ledger_last_execute",
        }], "latest_bot_decisions": [{
            "decision_id": 1, "decision_at": "2026-11-27T10:00:00+00:00",
            "decision_at_amsterdam": "2026-11-27 11:00:00 CET",
            "decision_source_time_raw": "2026-11-27T10:00:00",
            "decision_time_zone_verified": False,
            "decision_time_basis": "legacy_naive_utc_convention",
        }]},
    }]}
    shown = _read_time_provenance(source)
    fill = shown["results"][0]["data"]["paper_fills"][0]
    decision = shown["results"][0]["data"]["latest_bot_decisions"][0]
    assert source["results"][0]["data"]["paper_fills"][0]["executed_at"].endswith("+00:00")
    assert "executed_at" not in fill
    assert fill["execution_clock"]["zone_verified"] is False
    assert fill["execution_clock"]["recorded_time"] == "10:01:00"
    assert fill["execution_clock"]["instant"] is None
    assert "decision_at" not in decision
    assert "decision_at_amsterdam" not in decision
    assert decision["decision_clock"]["zone_verified"] is False
    assert decision["decision_clock"]["recorded_time"] == "10:00:00"


def test_unverified_review_aliases_are_neutral_and_raw_history_is_unchanged():
    source = {"status": "completed", "results": [{
        "scope": "read_review_history", "status": "completed",
        "as_of": "2026-11-27T10:01:00+00:00",
        "as_of_legacy_utc_convention": "2026-11-27T10:01:00+00:00",
        "data": {"paper_fills": [{
            "execution_id": 902, "filled_amount_eur": 9.9,
            "executed_at": "2026-11-27T10:01:00+00:00",
            "execution_source_time_raw": "2026-11-27T10:01:00+05:30",
            "execution_time_zone_verified": False,
            "execution_time_basis": "legacy_naive_utc_convention",
            "execution_recorded_at": "2026-11-27T10:02:00+00:00",
            "order_created_at": "2026-11-27T10:00:00+00:00",
            "order_updated_at": "2026-11-27T10:03:00+00:00",
            "ledger_first_execution_at": "2026-11-27T10:01:00+00:00",
            "ledger_last_execution_at": "2026-11-27T10:01:00+00:00",
        }], "latest_bot_decisions": [{
            "decision_id": 701, "action": "HOLD",
            "decision_at": "2026-11-27T10:00:00+00:00",
            "decision_at_amsterdam": "2026-11-27 11:00:00 CET",
            "decision_source_time_raw": "2026-11-27T10:00:00",
            "decision_time_zone_verified": False,
            "decision_time_basis": "legacy_naive_utc_convention",
        }]},
    }]}
    original = deepcopy(source)
    shown = _read_time_provenance(source)["results"][0]
    assert source == original
    assert "as_of" not in shown and "as_of_legacy_utc_convention" not in shown
    fill = shown["data"]["paper_fills"][0]
    assert fill["execution_id"] == 902 and fill["filled_amount_eur"] == 9.9
    assert fill["execution_clock"] == {
        "basis": "execution_source_calendar_without_zone",
        "recorded_date": "2026-11-27", "recorded_time": "10:01:00",
        "source_zone": "unknown", "zone_verified": False, "instant": None,
    }
    assert fill["execution_recorded_at_clock"]["recorded_time"] is None
    assert fill["order_created_at_clock"]["recorded_time"] is None
    assert all(key not in fill for key in (
        "executed_at", "execution_source_time_raw", "execution_recorded_at",
        "order_created_at", "order_updated_at", "ledger_first_execution_at",
        "ledger_last_execution_at"))
    decision = shown["data"]["latest_bot_decisions"][0]
    assert decision["decision_clock"]["recorded_time"] == "10:00:00"
    assert "decision_at" not in decision and "decision_at_amsterdam" not in decision
    assert "+05:30" not in json.dumps(shown)
    assert " CET" not in json.dumps(shown)
    assert "_utc_convention" not in json.dumps(shown)


def test_verified_event_instant_does_not_verify_sibling_safety_or_order_clocks():
    source = {"status": "completed", "results": [{
        "scope": "read_review_history", "status": "completed",
        "data": {"latest_bot_decisions": [{
            "decision_id": 701, "action": "HOLD",
            "decision_at": "2026-12-22T21:50:00+05:30",
            "decision_source_time_raw": "2026-12-22T21:50:00+05:30",
            "decision_time_zone_verified": True,
            "safety_checked_at": "2026-12-22T21:40:00+00:00",
        }], "paper_fills": [{
            "execution_id": 902, "filled_amount_eur": 9.9,
            "executed_at": "2026-12-22T21:55:00+05:30",
            "execution_source_time_raw": "2026-12-22T21:55:00+05:30",
            "execution_time_zone_verified": True,
            "execution_recorded_at": "2026-12-22T21:56:00+00:00",
            "order_created_at": "2026-12-22T21:30:00+00:00",
            "order_updated_at": "2026-12-22T21:57:00+00:00",
            "ledger_first_execution_at": "2026-12-22T21:54:00+00:00",
            "ledger_last_execution_at": "2026-12-22T21:55:00+00:00",
        }]},
    }]}
    original = deepcopy(source)
    shown = _read_time_provenance(source)["results"][0]["data"]
    assert source == original
    decision = shown["latest_bot_decisions"][0]
    fill = shown["paper_fills"][0]
    assert decision["decision_id"] == 701 and fill["execution_id"] == 902
    assert fill["filled_amount_eur"] == 9.9
    assert decision["decision_clock"]["zone_verified"] is True
    assert decision["decision_clock"]["source_zone"] == "+0530"
    assert fill["execution_clock"]["zone_verified"] is True
    assert fill["execution_clock"]["source_zone"] == "+0530"
    assert decision["safety_checked_at_clock"]["instant"] is None
    assert "safety_checked_at" not in decision
    for role in ("execution_recorded_at", "order_created_at", "order_updated_at",
                 "ledger_first_execution_at", "ledger_last_execution_at"):
        assert role not in fill
        assert fill[f"{role}_clock"]["instant"] is None
        assert fill[f"{role}_clock"]["recorded_time"] is None
    assert "21:40:00+00:00" not in json.dumps(shown)
    assert "21:56:00+00:00" not in json.dumps(shown)


def test_closed_trade_ledger_entry_exit_keep_unknown_zone_and_raw_evidence():
    source = {"status": "completed", "results": [{
        "scope": "read_review_history", "status": "completed",
        "source": "bot_decisions_and_finn_trade_reviews",
        "data": {"closed_trades": [{
            "review_id": 77, "bot_id": 304, "pnl_eur": "9.90",
            "entry_at": "2026-12-22T09:00:00+05:30",
            "exit_at": "2026-12-22T10:00:00+05:30",
            "paper_exit_decision_at": "2026-12-22T09:50:00+00:00",
            "paper_exit_evidence": {
                "trigger": "target", "source_price_currency": "USD",
                "source_price": "320", "saved_first_target": "320",
                "source_price_at": "2026-12-22T09:30:00+00:00",
                "execution_source_price_at": "2026-12-22T09:55:00+00:00",
                "execution_fx_eur_per_unit": "0.92",
                "execution_fx_observed_at": "2026-12-22T09:54:00+00:00",
            },
            "plan_source_evidence": {"first_target": "320",
                                     "fx_as_of": "2026-12-22T09:20:00+00:00"},
            "order_plan_evidence": {"first_target": "320",
                                    "fx_as_of": "2026-12-22T09:21:00+00:00"},
            "finn_bot_origin": {"run_id": "owner-run", "configured_at": "2026-12-22T08:00:00+00:00"},
            "finn_proposal_outcome": {"proposal_id": "prop-1", "executed_at": "2026-12-22T08:30:00+00:00"},
            "finn_advice_outcome": {"decision_id": 501, "choice": "accepted",
                                    "decided_at": "2026-12-22T08:40:00+00:00"},
            "confirmed_lesson": {"lesson_text": "I followed the plan.",
                                 "source": "user_confirmed_reflection_not_trade_fact_or_original_plan",
                                 "confirmed_at": "2026-12-22T11:00:00+05:30"},
        }]},
    }]}
    original = deepcopy(source)
    trade = _read_time_provenance(source)["results"][0]["data"]["closed_trades"][0]
    assert source == original
    assert trade["review_id"] == 77 and trade["bot_id"] == 304 and trade["pnl_eur"] == "9.90"
    for role in ("entry", "exit"):
        assert f"{role}_at" not in trade
        assert trade[f"{role}_clock"]["zone_verified"] is False
        assert trade[f"{role}_clock"]["instant"] is None
        assert trade[f"{role}_clock"]["source_zone"] == "unknown"
        assert trade[f"{role}_clock"]["recorded_time"] is None
    assert trade["confirmed_lesson"]["lesson_text"] == "I followed the plan."
    assert trade["confirmed_lesson"]["confirmed_clock"]["zone_verified"] is True
    assert trade["paper_exit_evidence"]["source_price"] == "320"
    assert trade["paper_exit_evidence"]["saved_first_target"] == "320"
    assert trade["paper_exit_evidence"]["execution_fx_eur_per_unit"] == "0.92"
    assert trade["plan_source_evidence"]["first_target"] == "320"
    assert trade["order_plan_evidence"]["first_target"] == "320"
    assert trade["finn_bot_origin"]["run_id"] == "owner-run"
    assert trade["finn_proposal_outcome"]["proposal_id"] == "prop-1"
    assert trade["finn_advice_outcome"]["decision_id"] == 501
    assert trade["paper_exit_decision_clock"]["instant"] is None
    for parent, role in (
        ("paper_exit_evidence", "source_price_at"),
        ("paper_exit_evidence", "execution_source_price_at"),
        ("paper_exit_evidence", "execution_fx_observed_at"),
        ("plan_source_evidence", "fx_as_of"),
        ("order_plan_evidence", "fx_as_of"),
        ("finn_bot_origin", "configured_at"),
        ("finn_proposal_outcome", "executed_at"),
        ("finn_advice_outcome", "decided_at"),
    ):
        assert role not in trade[parent]
        assert trade[parent][f"{role}_clock"]["instant"] is None
    assert "09:50:00+00:00" not in json.dumps(trade)
    assert "09:54:00+00:00" not in json.dumps(trade)


def test_unknown_source_clock_uses_only_original_components_or_unknown():
    for raw, attested, expected_date, expected_time in (
        ("2026-12-22T21:50:00+05:30", False, "2026-12-22", "21:50:00"),
        ("2026-12-22T21:50:00.123456+05:30", False, "2026-12-22", "21:50:00.123456"),
        ("2026-12-22T21:50:00", False, "2026-12-22", "21:50:00"),
        ("invalid-clock", False, None, None),
        (None, False, None, None),
        ("2026-12-22 21:50 CET", True, None, None),
    ):
        source = {"status": "completed", "results": [{
            "scope": "read_market_snapshot", "status": "completed",
            "source": "market_data", "as_of": "2026-12-22T16:20:00+00:00",
            "data": {"price": 80, "quote_currency": "USD",
                     "source_observed_source_time_raw": raw,
                     "source_observed_zone_verified": attested,
                     "source_observed_at_utc": "2026-12-22T16:20:00+00:00",
                     "source_ref": {"measurement_id": 12,
                                    "source_observed_at_utc": "2026-12-22T16:20:00+00:00"}},
        }]}
        original = deepcopy(source)
        shown = _read_time_provenance(source)["results"][0]
        clock = shown["data"]["market_source_clock"]
        assert source == original
        assert (clock["recorded_date"], clock["recorded_time"]) == (
            expected_date, expected_time)
        assert clock["source_zone"] == "unknown" and clock["instant"] is None
        assert shown["data"]["price"] == 80
        assert shown["data"]["source_ref"]["measurement_id"] == 12
        assert "+00:00" not in json.dumps(shown)
        assert "+05:30" not in json.dumps(shown)


def test_invalid_capture_and_untrusted_read_aliases_do_not_become_instants():
    source = {"status": "completed", "results": [{
        "scope": "read_portfolio", "status": "completed",
        "source": "portfolio_value_snapshots_v2", "as_of": "invalid-clock UTC",
        "data": {"read_at": "invalid-clock UTC", "valuation_as_of": None,
                 "historical_snapshot": {"captured_at": "invalid-clock UTC",
                                         "source_min_at": None}},
    }, {
        "scope": "read_portfolio", "status": "completed", "source": "unknown",
        "data": {"read_at": "2026-12-22T22:10:00+00:00",
                 "valuation_as_of": "2026-12-22T21:50:00+00:00", "bots": []},
    }]}
    shown = _read_time_provenance(source)["results"]
    assert shown[0]["data"]["capture_clock"]["zone_verified"] is False
    assert shown[0]["data"]["capture_clock"]["instant"] is None
    assert "as_of" not in shown[0]
    assert shown[1]["data"]["read_clock"]["zone_verified"] is False
    assert shown[1]["data"]["read_clock"]["recorded_time"] is None
    assert "+00:00" not in json.dumps(shown)
    assert "invalid-clock UTC" not in json.dumps(shown)


def test_score_technical_bot_and_report_model_clocks_do_not_promote_legacy_aliases():
    source = {"status": "completed", "results": [{
        "scope": "read_asset_scores", "status": "completed",
        "data": {"as_of": "2026-12-22", "benchmark_score": 56.7,
                 "component_source_observed_at": {"technical": {
                     "MA50": "2026-12-22T21:50:00+00:00"}},
                 "oldest_indicator_source_observed_at": "2026-12-22T21:50:00+00:00",
                 "indicator_evidence": {"technical": {"MA50": {
                     "value": 100, "source_observed_at": "2026-12-22T21:50:00+00:00"}}},
                 "market_quote_source_ref": {"measurement_id": 1,
                     "source_observed_at_utc": "2026-12-22T21:50:00+00:00"}},
    }, {
        "scope": "read_technical_snapshot", "status": "completed",
        "source": "technical_indicators", "as_of": "2026-12-22T21:50:00+00:00",
        "data": {"read_at": "2026-12-22T22:10:00+00:00", "items": [{
            "measurement_id": 1, "indicator": "MA50", "value": 100,
            "timestamp": "2026-12-22T21:55:00+00:00",
            "source_observed_at": "2026-12-22T21:50:00+00:00"}]},
    }, {
        "scope": "read_bot_status", "status": "completed",
        "source": "bot_configs", "as_of": "2026-12-22T21:50:00+00:00",
        "data": {"bot_id": 304, "read_at": "2026-12-22T22:10:00+00:00",
                 "last_run": "2026-12-22T21:50:00+00:00",
                 "latest_decision": {"decision_id": 701, "action": "HOLD",
                     "decision_at": "2026-12-22T21:50:00+00:00",
                     "decision_at_amsterdam": "2026-12-22 22:50:00 CET",
                     "safety_checked_at": "2026-12-22T21:50:00+00:00"}},
    }, {
        "scope": "read_latest_report", "status": "completed", "source": "daily_reports",
        "as_of": "2026-12-22", "data": {
            "report_date": "2026-12-22", "market_score": 56.7,
            "generated_at": "2026-12-22T22:10:00+00:00",
            "generated_at_amsterdam": "2026-12-22 23:10:00 CET",
            "score_source_snapshot": {"assets": [{"symbol": "AAPL",
                "market_snapshot": {"price": 80, "as_of": "2026-12-22T21:50:00+00:00",
                    "source_observed_at_amsterdam": "2026-12-22 22:50:00 CET",
                    "source_ref": {"measurement_id": 2,
                        "source_observed_at_utc": "2026-12-22T21:50:00+00:00"}}}]}}
    }]}
    original = deepcopy(source)
    score, technical, bot, report = _read_time_provenance(source)["results"]
    assert source == original
    assert score["data"]["as_of"] == "2026-12-22"
    assert score["data"]["benchmark_score"] == 56.7
    assert score["data"]["indicator_evidence"]["technical"]["MA50"]["value"] == 100
    assert score["data"]["component_source_clocks"]["technical"]["MA50"]["instant"] is None
    assert score["data"]["market_quote_source_ref"]["measurement_id"] == 1
    assert technical["data"]["read_clock"]["zone_verified"] is True
    assert technical["data"]["items"][0]["measurement_id"] == 1
    assert technical["data"]["items"][0]["observation_clock"]["instant"] is None
    assert bot["data"]["read_clock"]["zone_verified"] is True
    assert bot["data"]["latest_decision"]["decision_id"] == 701
    assert bot["data"]["latest_decision"]["decision_clock"]["instant"] is None
    assert report["data"]["report_date"] == "2026-12-22"
    assert report["data"]["market_score"] == 56.7
    assert report["data"]["score_source_snapshot"]["assets"][0]["market_snapshot"]["price"] == 80
    assert report["data"]["score_source_snapshot"]["assets"][0]["market_snapshot"]["source_ref"]["measurement_id"] == 2
    assert "+00:00" not in json.dumps(score)
    assert "+00:00" not in json.dumps(report)
    assert " CET" not in json.dumps(bot["data"]["latest_decision"])
    assert " CET" not in json.dumps(report)


def test_saved_report_mapping_assets_keep_values_without_unverified_market_offset():
    source = {"status": "completed", "results": [{
        "scope": "read_latest_report", "status": "completed",
        "data": {"report_date": "2026-12-22", "score_source_snapshot": {
            "assets": {"AAPL": {"symbol": "AAPL", "market_snapshot": {
                "price": 80, "as_of": "2026-12-22T21:50:00+00:00",
                "source_observed_at_amsterdam": "2026-12-22 22:50:00 CET",
                "source_ref": {"measurement_id": 2,
                               "source_observed_at_utc": "2026-12-22T21:50:00+00:00"},
            }}}}},
    }]}
    shown = _read_time_provenance(source)["results"][0]["data"]
    market = shown["score_source_snapshot"]["assets"]["AAPL"]["market_snapshot"]
    assert market["price"] == 80 and market["source_ref"]["measurement_id"] == 2
    assert market["source_clock"]["instant"] is None
    assert "+00:00" not in json.dumps(shown)
    assert " CET" not in json.dumps(shown)


def test_setup_market_match_keeps_calendar_report_date_and_nested_match_values():
    source = {"status": "completed", "results": [{
        "scope": "read_setup_market_matches", "status": "completed",
        "data": {"as_of": "2026-12-22", "benchmark_score": 56.7,
                 "matches": [{"setup_id": 9, "as_of": "2026-12-22",
                              "match_score": 62.0}],
                 "indicator_evidence": {"technical": {"MA50": {
                     "score": 20, "source_observed_at": "2026-12-22T21:50:00+00:00"}}}},
    }]}
    shown = _read_time_provenance(source)["results"][0]["data"]
    assert shown["as_of"] == "2026-12-22"
    assert shown["matches"] == [{"setup_id": 9, "as_of": "2026-12-22",
                                 "match_score": 62.0}]
    assert shown["indicator_evidence"]["technical"]["MA50"]["score"] == 20
    assert shown["indicator_evidence"]["technical"]["MA50"]["source_clock"]["instant"] is None
    assert "+00:00" not in json.dumps(shown)


def test_actual_market_adapter_does_not_verify_a_naive_provider_clock():
    from backend.services.finn_v2_tool_adapters.market_tool_adapter import MarketToolAdapter

    class Repo:
        def __init__(self, observed):
            self.observed = observed

        async def get_latest_quoted_snapshot(self, asset):
            assert asset == "MSFT"
            return SimpleNamespace(symbol="MSFT", quote_currency="USD",
                                   market_id=None, id=1, price=420,
                                   change_24h=None, volume=None,
                                   price_provider="recorded_provider",
                                   source_observed_at=self.observed)

    for observed, source_name, expected in (
        (datetime(2026, 12, 22, 21, 50), "market_data", False),
        (datetime(2026, 12, 22, 21, 50, tzinfo=timezone.utc), "market_data", True),
        (datetime(2026, 12, 22, 21, 50, tzinfo=timezone(timedelta(hours=5, minutes=30))), "market_data", True),
        (datetime(2026, 12, 22, 21, 50, tzinfo=timezone.utc), "unavailable", False),
    ):
        adapter = object.__new__(MarketToolAdapter)
        adapter.repository = Repo(observed)
        produced = asyncio.run(adapter.execute(asset="MSFT", user_id=7,
                                               quote_currency="USD"))
        data = produced["data"].dict()
        shown = _read_time_provenance({"status": "completed", "results": [{
            "scope": "read_market_snapshot", "status": "completed",
            "source": source_name, "as_of": produced["as_of"], "data": data,
        }]})["results"][0]
        assert shown["data"]["market_source_clock"]["zone_verified"] is expected
        if expected:
            assert shown["data"]["market_source_clock"]["source_value"] == observed.isoformat()
        else:
            assert shown["data"]["market_source_clock"]["recorded_time"] == "21:50:00"
            assert "source_value" not in shown["data"]["market_source_clock"]
        assert "source_observed_at_utc" not in shown["data"]
        assert "source_observed_at_utc" not in (shown["data"].get("source_ref") or {})
        assert (shown["data"].get("source_ref") or {}).get("measurement_id") == 1
        if not expected:
            assert shown["data"]["market_source_clock"]["instant"] is None
        else:
            assert shown["data"]["market_source_clock"]["utc"] == observed.astimezone(timezone.utc).isoformat()


def test_actual_portfolio_projection_does_not_verify_naive_price_time():
    from backend.services.portfolio_overview_service import project_portfolio
    from backend.services.portfolio_fx_service import price_in_eur

    raw_price_at = datetime(2026, 12, 22, 21, 50)
    price, projected_at, _, _ = price_in_eur(
        price=19, price_at=raw_price_at, quote_currency="EUR", fx=None,
        now=datetime(2026, 12, 22, 22, 10, tzinfo=timezone.utc))
    assert price == 19 and projected_at == datetime(2026, 12, 22, 21, 50, tzinfo=timezone.utc)
    portfolio = project_portfolio({
        "read_at": datetime(2026, 12, 22, 22, 10, tzinfo=timezone.utc),
        "bots": [{"bot_id": 92, "name": "own bot", "symbol": "MSFT",
                  "is_live": False, "is_active": False, "qty": 1,
                  "portfolio_initialized": True, "price_available": True,
                  "cash": 10, "invested": 20, "position_value": 19,
                  "price_as_of": projected_at,
                  "source_price_as_of": raw_price_at},
                 {"bot_id": 93, "name": "empty bot", "symbol": "MSFT",
                  "is_live": False, "qty": 0, "portfolio_initialized": True,
                  "price_available": True, "cash": 0, "invested": 0,
                  "position_value": 0, "price_as_of": None}],
    }, environment="paper")
    data = portfolio.dict(by_alias=True)
    data["bots"][0]["fx_as_of"] = "2026-12-22T21:40:00+00:00"
    data["valuation_as_of_utc"] = "2026-12-22T21:50:00+00:00"
    data["valuation_as_of_amsterdam"] = "2026-12-22 22:50:00 CET"
    shown = _read_time_provenance({"status": "completed", "results": [{
        "scope": "read_portfolio", "status": "completed", "source": "bot_portfolios",
        "as_of": data["valuation_as_of"], "data": data,
    }]})["results"][0]
    assert shown["data"]["read_clock"]["zone_verified"] is True
    assert shown["data"]["valuation_clock"]["zone_verified"] is False
    assert shown["data"]["valuation_clock"]["recorded_time"] is None
    assert shown["data"]["valuation_clock"]["instant"] is None
    assert "stored_utc_convention" not in shown["data"]["valuation_clock"]
    assert "valuation_as_of" not in shown["data"]
    assert "valuation_as_of_utc_legacy_convention" not in shown["data"]
    assert "as_of" not in shown
    own = next(bot for bot in shown["data"]["bots"] if bot["bot_id"] == 92)
    assert own["position_value_eur"] == 19
    assert own["quote_source_clock"]["recorded_time"] == "21:50:00"
    assert own["quote_source_clock"]["zone_verified"] is False
    assert own["valuation_effective_clock"]["recorded_time"] is None
    assert own["valuation_effective_clock"]["instant"] is None
    assert own["fx_source_clock"]["recorded_time"] is None
    assert own["fx_source_clock"]["instant"] is None
    assert "fx_as_of" not in own
    assert "price_as_of" not in own and "source_price_as_of" not in own
    empty = next(bot for bot in shown["data"]["bots"] if bot["bot_id"] == 93)
    assert empty["valuation_effective_clock"]["recorded_time"] is None


def test_live_portfolio_keeps_values_and_read_clock_without_converted_time_aliases():
    from backend.services.portfolio_overview_service import project_portfolio

    observed = datetime(2026, 12, 22, 21, 50, tzinfo=timezone.utc)
    portfolio = project_portfolio({
        "read_at": datetime(2026, 12, 22, 22, 10, tzinfo=timezone.utc),
        "bots": [{"bot_id": 94, "name": "own live bot", "symbol": "MSFT",
                  "is_live": True, "qty": 1, "portfolio_initialized": True,
                  "price_available": True, "invested": 10}],
        "live_account": {"cash_eur": 80, "total_eur": 80,
                         "position_value_eur": 20, "positions": {"MSFT": 1},
                         "prices_eur": {"MSFT": 20}, "as_of": observed},
        "live_allocations": {94: 40},
    }, environment="live")
    raw_data = portfolio.model_dump(mode="json", by_alias=True)
    source = {"status": "completed",
              "summary": {"valuation_as_of_amsterdam": "2026-12-22 22:50:00 CET"},
              "results": [{"scope": "read_portfolio", "status": "completed",
                           "source": "bot_portfolios", "as_of": observed.isoformat(),
                           "data": raw_data}]}
    shown = _read_time_provenance(source)
    data = shown["results"][0]["data"]
    assert data["read_clock"]["zone_verified"] is True
    assert data["read_clock"]["utc"] == "2026-12-22T22:10:00+00:00"
    assert data["valuation_clock"]["zone_verified"] is False
    assert data["valuation_clock"]["recorded_time"] is None
    assert data["valuation_clock"]["instant"] is None
    assert "valuation_as_of_amsterdam" not in shown["summary"]
    bot = data["bots"][0]
    assert bot["is_live"] is True and bot["position_value_eur"] == 20
    assert bot["quote_source_clock"]["recorded_time"] == "21:50:00"
    assert bot["quote_source_clock"]["zone_verified"] is False
    assert "price_as_of" not in bot and "source_price_as_of" not in bot
    assert source["summary"]["valuation_as_of_amsterdam"] == "2026-12-22 22:50:00 CET"


def test_historical_capture_clock_remains_distinct_from_unverified_valuation():
    from backend.services.finn_v2_tool_adapters.portfolio_tool_adapter import PortfolioToolAdapter

    class Session:
        async def execute(self, _query, params):
            assert params["user_id"] == 7
            row = {"ts": datetime(2026, 12, 22, 10, tzinfo=timezone.utc),
                   "source_min_at": datetime(2026, 12, 22, 9, tzinfo=timezone.utc),
                   "equity_eur": 100, "cash_eur": 80, "position_value_eur": 20,
                   "covered_bot_count": 1,
                   "evidence_json": {"positions": [{"bot_id": 92, "symbol": "MSFT", "quantity": 1}]}}
            return SimpleNamespace(mappings=lambda: SimpleNamespace(first=lambda: row))

    produced = asyncio.run(PortfolioToolAdapter(Session()).execute(
        user_id=7, environment="paper", historical_date="2026-12-22"))
    source = {"status": "completed", "results": [{
        "scope": "read_portfolio", "status": "completed",
        "source": produced["source"],
        "as_of": produced["as_of"].isoformat(),
        "data": {**produced["data"].model_dump(mode="json", by_alias=True),
                 "valuation_as_of_utc": "2026-12-22T09:00:00+00:00",
                 "valuation_as_of_amsterdam": "2026-12-22 10:00:00 CET"},
    }]}
    shown = _read_time_provenance(source)["results"][0]
    assert "as_of" not in shown
    assert shown["data"]["capture_clock"]["zone_verified"] is True
    assert shown["data"]["capture_clock"]["utc"] == "2026-12-22T10:00:00+00:00"
    assert "read_at" not in shown["data"]
    assert "read_clock" not in shown["data"]
    assert shown["data"]["valuation_clock"]["basis"] == "stored_snapshot_effective_record_calendar"
    assert shown["data"]["valuation_clock"]["zone_verified"] is False
    assert shown["data"]["valuation_clock"]["recorded_time"] == "09:00:00"
    assert shown["data"]["valuation_clock"]["instant"] is None
    assert "valuation_as_of" not in shown["data"]
    assert "source_min_at" not in shown["data"]["historical_snapshot"]
    assert source["results"][0]["data"]["valuation_as_of"] == "2026-12-22T09:00:00Z"


def test_raw_tool_trace_retains_source_clock_while_model_view_labels_convention():
    class Responses:
        def __init__(self):
            self.requests = []

        async def create(self, **kwargs):
            self.requests.append(kwargs)
            if len(self.requests) == 1:
                return SimpleNamespace(id="read", status="completed", output=[SimpleNamespace(
                    type="function_call", call_id="call-1", name="get_saved_bots", arguments="{}")],
                    output_text="")
            return SimpleNamespace(id="answer", status="completed", output=[], output_text="unknown")

    async def owner_read(_call):
        return {"status": "completed", "results": [{
            "scope": "read_market_snapshot", "status": "completed", "source": "market_data",
            "as_of": "2026-12-22T21:50:00+00:00",
            "data": {"source_observed_source_time_raw": "2026-12-22T21:50:00",
                     "source_observed_zone_verified": False,
                     "source_observed_at_utc": "2026-12-22T21:50:00+00:00",
                     "source_ref": {"measurement_id": 1,
                                    "source_observed_at_utc": "2026-12-22T21:50:00+00:00"}},
        }, {
            "scope": "read_portfolio", "status": "completed", "source": "bot_portfolios",
            "as_of": "2026-12-22T21:50:00+00:00",
            "data": {"read_at": "2026-12-22T22:10:00+00:00",
                     "valuation_as_of": "2026-12-22T21:50:00+00:00",
                     "global": {"cash_balance": 9995.61},
                     "bots": [{"bot_id": 304, "position_value_eur": 7.60,
                               "price_as_of": "2026-12-22T21:50:00+00:00",
                               "source_price_as_of": "2026-12-22T21:50:00"}]},
        }]}

    responses = Responses()
    loop = FinnResponsesLoop(client=SimpleNamespace(responses=responses),
                             executor=owner_read, catalog=DataOnlyReadCatalog())
    answer = asyncio.run(loop.run_data_only_read(message="Give the dated source."))
    raw = answer.tool_trace[0]["result"]["results"][0]["data"]
    shown = json.loads(responses.requests[1]["input"][-1]["output"])["results"][0]["data"]
    assert raw["source_ref"]["source_observed_at_utc"] == "2026-12-22T21:50:00+00:00"
    assert "source_observed_at_utc" not in shown["source_ref"]
    assert shown["source_ref"]["measurement_id"] == 1
    assert shown["market_source_clock"]["zone_verified"] is False
    raw_portfolio = answer.tool_trace[0]["result"]["results"][1]["data"]
    shown_portfolio = json.loads(responses.requests[1]["input"][-1]["output"])["results"][1]["data"]
    assert raw_portfolio["valuation_as_of"] == "2026-12-22T21:50:00+00:00"
    assert raw_portfolio["bots"][0]["price_as_of"] == "2026-12-22T21:50:00+00:00"
    assert shown_portfolio["global"]["cash_balance"] == 9995.61
    assert shown_portfolio["bots"][0]["position_value_eur"] == 7.60
    assert shown_portfolio["read_clock"]["zone_verified"] is True
    assert shown_portfolio["valuation_clock"]["instant"] is None
    assert shown_portfolio["bots"][0]["quote_source_clock"]["recorded_time"] == "21:50:00"
    assert "+00:00" not in json.dumps(shown_portfolio["valuation_clock"])


def test_review_adapter_typed_history_replaces_only_model_presentation_items():
    from backend.domain.finn_v2_source_registry import FinnV2InformationSourceRegistry
    from backend.services.finn_v2_tool_adapters.review_tool_adapter import ReviewToolAdapter

    class BotHistory:
        async def get_bot_history(self, user_id, days):
            assert (user_id, days) == (7, 30)
            return [{"decision_id": 501, "bot_id": 92, "bot_name": "Paper plan",
                     "symbol": "BTC", "decision_kind": "assessment",
                     "decision_ts": datetime(2026, 11, 27, 10, tzinfo=timezone.utc),
                     "action": "HOLD", "status": "completed",
                     "safety_check": {"state": "blocked", "reason": "score below bound"}}]

    class Repository:
        async def get_latest_bot_decisions_for_owner(self, user_id):
            assert user_id == 7
            return []

        async def get_owner_paper_fills(self, user_id, **_kwargs):
            assert user_id == 7
            return []

    class ClosedTrades:
        async def recent(self, user_id, **_kwargs):
            assert user_id == 7
            return {"status": "no_data", "coverage": {"trades": 0, "analyzed": 0,
                    "pending": 0, "unavailable": 0}, "reviews": []}

    adapter = object.__new__(ReviewToolAdapter)
    adapter.bot_service = BotHistory()
    adapter.repository = Repository()
    adapter.closed_trades = ClosedTrades()
    adapter.sources = FinnV2InformationSourceRegistry()
    produced = asyncio.run(adapter.execute(user_id=7, asset="BTC"))
    raw_data = produced["data"].model_dump(mode="json")
    assert any("11:00:00 CET" in item for item in raw_data["items"])
    assert raw_data["recent_bot_decisions"][0]["decision_id"] == 501
    assert raw_data["closed_trade_coverage"]["trades"] == 0
    assert raw_data["history_window_days"] == 30
    assert raw_data["recent_bot_decision_limit"] == 20
    assert raw_data["recent_bot_decisions_have_more"] is False
    assert raw_data["closed_trade_window_days"] == 30
    assert raw_data["closed_trade_limit"] == 5
    shown = _read_time_provenance({"status": "completed", "results": [{
        "scope": "read_review_history", "status": "completed", "data": raw_data,
    }]})["results"][0]["data"]
    assert "items" not in shown
    assert shown["presentation_items_omitted_from_model_view"] is True
    assert shown["recent_bot_decisions"][0]["action"] == "HOLD"
    assert shown["recent_bot_decisions"][0]["pair"] is None
    assert shown["recent_bot_decisions"][0]["is_live"] is None
    assert shown["recent_bot_decisions"][0]["decision_clock"]["zone_verified"] is False
    assert shown["recent_bot_decisions"][0]["decision_clock"]["recorded_date"] is None
    assert shown["recent_bot_decisions"][0]["decision_clock"]["recorded_time"] is None
    assert "decision_at" not in shown["recent_bot_decisions"][0]
    assert "decision_at_amsterdam" not in shown["recent_bot_decisions"][0]
    assert any("11:00:00 CET" in item for item in raw_data["items"])


def test_unattested_presentation_items_remain_visible_when_typed_records_are_not_complete():
    source = {"status": "completed", "results": [{
        "scope": "read_review_history", "status": "completed",
        "data": {"items": ["legacy only detail"], "typed_items_complete": False},
    }]}
    shown = _read_time_provenance(source)["results"][0]["data"]
    assert shown["items"] == ["legacy only detail"]
