import asyncio
import copy
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from backend.services.report_environment_service import owner_live_configuration, report_environment, scope_report_context
from backend.services import finn_unified_report_service as reports


def mixed_context():
    return {"locale": "nl", "observed_at": "2026-12-15T20:00:00Z", "assets": [{
        "symbol": "BTC", "pair": "BTC/EUR", "market_id": 1,
        "setups": [{"id": 1, "name": "Real plan", "account_type": "live"}, {"id": 2, "name": "Simulation plan", "account_type": "paper"}],
        "strategies": [{"id": 10, "setup_id": 1, "name": "Real strategy", "execution_mode": "fixed"}, {"id": 20, "setup_id": 2, "name": "Simulation strategy", "execution_mode": "custom"}],
        "bots": [{"id": 100, "strategy_id": 10, "is_live": True}, {"id": 200, "strategy_id": 20, "is_live": False}],
        "benchmark": {"source_status": "missing_scores", "matches": [{"setup_id": 1}, {"setup_id": 2}]},
    }], "report_bot_status": {"bots": [{"bot_id": 100, "is_live": True}, {"bot_id": 200, "is_live": False}]},
        "report_portfolios": {"live": {"environment": "live", "valuation_available": True, "global": {"cash_balance": 100}}, "paper": {"environment": "paper", "valuation_available": True, "global": {"cash_balance": 9999}}}}


def test_live_report_removes_paper_portfolio_plans_matches_strategies_and_bots_without_mutating_input():
    context = mixed_context(); before = copy.deepcopy(context)
    result = scope_report_context(context)
    assert result["report_environment"] == "live"
    assert result["report_paper_fallback"] is False
    assert set(result["report_portfolios"]) == {"live"}
    asset = result["assets"][0]
    assert [r["id"] for r in asset["setups"]] == [1]
    assert [r["id"] for r in asset["strategies"]] == [10]
    assert [r["id"] for r in asset["bots"]] == [100]
    assert asset["benchmark"]["matches"] == [{"setup_id": 1}]
    assert [r["bot_id"] for r in result["report_bot_status"]["bots"]] == [100]
    assert context == before
    assert scope_report_context(result) == result


@pytest.mark.parametrize("live", [{"valuation_available": True}, {"exchange_name": "bitvavo"}])
def test_live_account_without_live_bot_still_excludes_paper(live):
    assert report_environment({"report_portfolios": {"live": live}}) == "live"


@pytest.mark.parametrize("flags", [{"report_live_configured": True}, {"report_live_presence_unknown": True}])
def test_live_outage_or_unknown_presence_never_becomes_paper(flags):
    result = scope_report_context({**flags, "report_portfolios": {"live": {"valuation_status": "unavailable"}, "paper": {"valuation_available": True}}})
    assert result["report_environment"] == "live"
    assert set(result["report_portfolios"]) == {"live"}


def test_paper_fallback_only_when_no_live_context_exists():
    result = scope_report_context({"report_live_configured": False, "assets": [{"setups": [{"id": 2, "account_type": "paper"}], "bots": [], "strategies": [], "benchmark": {"matches": [{"setup_id": 2}]}}], "report_portfolios": {"paper": {"valuation_available": True}}})
    assert result["report_environment"] == "paper" and result["report_paper_fallback"]
    assert set(result["report_portfolios"]) == {"paper"}
    assert result["assets"][0]["setups"][0]["id"] == 2


def test_live_bot_can_prove_a_legacy_unclassified_plan_but_never_an_explicit_paper_plan():
    context = mixed_context(); asset = context["assets"][0]
    asset["setups"][0].pop("account_type")
    asset["setups"] += [{"id": 3, "name": "Unknown unlinked"}]
    assert [r["id"] for r in scope_report_context(context)["assets"][0]["setups"]] == [1]
    asset["strategies"][0]["setup_id"] = 2
    assert scope_report_context(context)["assets"][0]["strategies"] == []


def test_presence_read_is_owner_scoped_and_contains_no_credentials():
    class Session:
        async def execute(self, query, params):
            assert params == {"user_id": 7}
            assert "api_key" not in str(query) and "api_secret" not in str(query)
            assert str(query).count("user_id=:user_id") == 4
            return SimpleNamespace(scalar_one=lambda: True)
    assert asyncio.run(owner_live_configuration(Session(), 7)) is True
    class Broken:
        async def execute(self, *args): raise RuntimeError("DB unavailable")
    assert asyncio.run(owner_live_configuration(Broken(), 7)) is None


def test_generated_report_prompt_and_snapshot_are_live_only_even_if_provider_mentions_paper(monkeypatch):
    captured = []
    def provider(**kwargs):
        captured.append(json.loads(kwargs["prompt"]))
        return {key: "Paper portfolio has a balance and a simulation strategy." for key in (*reports.REPORT_SECTIONS, *reports.REPORT_V2_SECTIONS)}
    monkeypatch.setattr(reports, "ask_gpt_json", provider)
    result = reports.generate_unified_daily_report_sections(7, frozen_context=mixed_context())
    evidence = captured[0]["report_v2_evidence"]
    assert evidence["environment"] == "live" and not evidence["paper_fallback"]
    assert set(evidence["portfolio"]) == {"live"}
    assert "Simulation" not in json.dumps(captured[0])
    v2 = result["score_source_snapshot"]["report_v2"]
    assert v2["environment"] == "live" and set(v2["portfolio"]) == {"live"}
    assert [row["id"] for row in v2["plans"][0]["setups"]] == [1]
    assert all("paper" not in value.lower() for value in v2["sections"].values())


def test_live_scope_guard_cannot_be_bypassed_by_user_defined_names():
    facts = {"assets": [{"setups": [{"name": "Paper moon Live plan"}]}]}
    assert reports._report_scope_contradiction("Use Paper moon Live plan.", facts, {"report_environment": "live"})
    assert reports._report_scope_contradiction("Your Paper balance is 100.", {"assets": [{"setups": [{"name": "Paper"}]}]}, {"report_environment": "live"})
    assert reports._report_scope_contradiction("Your Paper balance is 100.", facts, {"report_environment": "live"})


@pytest.mark.parametrize("stored_environment", ["paper", None])
def test_previous_report_prose_from_paper_or_unknown_scope_never_enters_live_comparison(stored_environment):
    previous = {"report_date": "2026-12-14", "snapshot": {"assets": [], "report_v2": {
        "environment": stored_environment, "sections": {"outlook_v2": "Simulated balance is ready for a large allocation."}}}}
    comparison = reports._report_v2_comparison({"report_environment": "live", "report_previous": [previous]}, {"assets": []})
    assert comparison["previous_outlook"] is None
    assert comparison["environment"] == "live"
    from datetime import date
    period = reports._report_v2_period_comparison({"report_environment": "live", "report_previous": [previous]}, {"assets": []}, "weekly", as_of_date=date(2026, 12, 15))
    assert period["previous_outlook"] is None


def test_matching_scope_previous_outlook_is_retained():
    previous = {"report_date": "2026-12-14", "snapshot": {"assets": [], "report_v2": {
        "environment": "live", "sections": {"outlook_v2": "Live plan has not executed in this period."}}}}
    assert reports._report_v2_comparison({"report_environment": "live", "report_previous": [previous]}, {"assets": []})["previous_outlook"] == "Live plan has not executed in this period."


@pytest.mark.parametrize("presence, expected", [(True, "live"), (False, "paper"), (None, "live")])
def test_current_trader_status_uses_same_scope_even_without_bots(monkeypatch, presence, expected):
    from backend.services import daily_report_trader_status_service as status
    read = AsyncMock(return_value=presence)
    monkeypatch.setattr(status, "owner_live_configuration", read)
    monkeypatch.setattr(status, "BotService", lambda session: SimpleNamespace(get_bot_portfolios=AsyncMock(return_value=[])))
    session = object()
    result = asyncio.run(status.current_daily_trader_status(session, 7))
    read.assert_awaited_once_with(session, 7)
    assert result["environment"] == expected and result["bots"] == []


def test_closed_period_keeps_live_account_scope_even_after_a_later_paper_only_day():
    def row(day, environment):
        return {"report_date": day, "snapshot": {"observed_at": day+"T20:00:00Z", "assets": [], "report_v2": {
            "environment": environment, "portfolio": {environment: {"valuation_available": True, "marker": day}},
            "automation": {"bots": []}, "plans": []}}}
    context = reports._frozen_period_context([row("2026-12-14", "live"), row("2026-12-15", "paper")])
    scoped = scope_report_context(context)
    assert scoped["report_environment"] == "live"
    assert scoped["report_portfolios"]["live"]["marker"] == "2026-12-14"
    assert scoped["observed_at"] == "2026-12-15T20:00:00Z"


def test_real_live_history_table_keeps_live_selected_after_connection_removal():
    import sqlite3
    connection = sqlite3.connect(":memory:")
    for sql in ["CREATE TABLE exchange_keys (user_id INT, is_active BOOLEAN)",
                "CREATE TABLE bot_configs (user_id INT, is_live BOOLEAN)",
                "CREATE TABLE setups (user_id INT, account_type TEXT)",
                "CREATE TABLE live_portfolio_value_snapshots (user_id INT, valuation_version INT, equity_eur NUMERIC)"]:
        connection.execute(sql)
    class Session:
        async def execute(self, query, params):
            value = connection.execute(str(query), params).fetchone()[0]
            return SimpleNamespace(scalar_one=lambda: value)
    assert asyncio.run(owner_live_configuration(Session(), 7)) is False
    connection.execute("INSERT INTO live_portfolio_value_snapshots VALUES (7, 3, 1000)")
    assert asyncio.run(owner_live_configuration(Session(), 7)) is True
    assert asyncio.run(owner_live_configuration(Session(), 8)) is False
    connection.close()


def test_frozen_live_report_keeps_its_proven_live_plans_when_rebuilt(monkeypatch):
    monkeypatch.setattr(reports, "ask_gpt_json", lambda **kwargs: {})
    daily = reports.generate_unified_daily_report_sections(7, frozen_context=mixed_context())
    stored = daily["score_source_snapshot"]
    rebuilt = scope_report_context(reports._frozen_period_context([{"report_date": "2026-12-15", "snapshot": stored}]))
    assert rebuilt["report_environment"] == "live"
    assert [row["id"] for row in rebuilt["assets"][0]["setups"]] == [1]
    assert [row["id"] for row in rebuilt["assets"][0]["strategies"]] == [10]
    assert rebuilt["assets"][0]["setups"][0]["account_type"] == "live"
