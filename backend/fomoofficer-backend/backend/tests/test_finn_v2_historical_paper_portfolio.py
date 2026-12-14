import asyncio
from datetime import date, datetime, timezone

import pytest

from backend.services.finn_v2_historical_paper_portfolio import (
    requested_historical_paper_day, render_historical_paper_portfolio,
    historical_day_utc_bounds,
)
from backend.services.finn_v2_tool_adapters.portfolio_tool_adapter import PortfolioToolAdapter


def test_historical_paper_day_requires_past_explicit_portfolio_date():
    today = date(2026, 12, 14)
    assert requested_historical_paper_day(
        "Hoe stond mijn totale Paper-portefeuille er zondagavond 13 december voor, inclusief ETH-positie en cash?",
        today=today,
    ) == (date(2026, 12, 13), True)
    assert requested_historical_paper_day(
        "Hoe stond mijn Paper-portefeuille op 2026-12-13?", today=today,
    ) == (date(2026, 12, 13), False)
    assert requested_historical_paper_day(
        "Hoe staat mijn Paper-portefeuille vandaag?", today=today,
    ) is None
    assert requested_historical_paper_day(
        "Hoe stond mijn Paper-portefeuille maandag 13 december?", today=today,
    ) is None


def test_historical_day_bounds_follow_user_zone_and_dst():
    assert historical_day_utc_bounds(date(2026, 12, 13), time_zone="America/New_York") == (
        datetime(2026, 12, 13, 5, tzinfo=timezone.utc),
        datetime(2026, 12, 14, 5, tzinfo=timezone.utc),
    )
    assert historical_day_utc_bounds(date(2026, 3, 8), time_zone="America/New_York") == (
        datetime(2026, 3, 8, 5, tzinfo=timezone.utc),
        datetime(2026, 3, 9, 4, tzinfo=timezone.utc),
    )


def test_historical_paper_read_uses_owner_day_snapshot_not_current_portfolio():
    class Session:
        async def execute(self, query, params):
            assert "FROM portfolio_value_snapshots_v2" in str(query)
            assert params["user_id"] == 42
            assert params["start_utc"] == datetime(2026, 12, 12, 23, tzinfo=timezone.utc)
            assert params["end_utc"] == datetime(2026, 12, 13, 23, tzinfo=timezone.utc)

            class Result:
                def mappings(self):
                    return self
                def first(self):
                    return {
                        "ts": datetime(2026, 12, 13, 4, 0, tzinfo=timezone.utc),
                        "equity_eur": "10003.42", "cash_eur": "9995.61",
                        "position_value_eur": "7.81", "covered_bot_count": 2,
                        "source_min_at": datetime(2026, 12, 13, 4, 15, tzinfo=timezone.utc),
                        "evidence_json": {"valuation_version": 2, "positions": [
                            {"bot_id": 300, "symbol": "ETH", "quantity": 0},
                            {"bot_id": 129, "symbol": "BTC", "quantity": 0.00017557},
                        ]},
                    }
            return Result()

    adapter = PortfolioToolAdapter(Session())
    result = asyncio.run(adapter.execute(user_id=42, asset="ETH", environment="paper",
                                         historical_date="2026-12-13"))
    snapshot = result["data"].historical_snapshot
    assert snapshot.equity_eur == 10003.42
    assert snapshot.position_coverage_complete is True
    answer = render_historical_paper_portfolio({"results": [{
        "scope": "read_portfolio", "status": "completed",
        "data": result["data"].dict(by_alias=True),
    }]}, day=date(2026, 12, 13), evening=True, asset="ETH")
    assert "geen avondmeting" in answer
    assert "uurvak vanaf 05:00 CET" in answer
    assert "€10.003,42" in answer and "€9.995,61" in answer
    assert "0 ETH" in answer
    assert "2026-12-14" not in answer


def test_historical_paper_answer_never_substitutes_current_balance_on_missing_snapshot():
    answer = render_historical_paper_portfolio(
        {"results": [{"scope": "read_portfolio", "status": "unavailable",
                      "reason": "historical_portfolio_not_found"}]},
        day=date(2026, 12, 13), evening=True, asset="ETH",
    )
    assert "geen controleerbare Paper-portefeuillemeting" in answer
    assert "huidige saldo niet" in answer


@pytest.mark.parametrize("bad_amount", ["nan", "-1", "10004.00"])
def test_historical_paper_read_rejects_invalid_snapshot_amounts(bad_amount):
    class Session:
        async def execute(self, _query, _params):
            class Result:
                def mappings(self):
                    return self
                def first(self):
                    return {"ts": datetime(2026, 12, 13, 4, tzinfo=timezone.utc),
                            "equity_eur": bad_amount, "cash_eur": "9995.61",
                            "position_value_eur": "7.81", "covered_bot_count": 1,
                            "source_min_at": datetime(2026, 12, 13, 4, tzinfo=timezone.utc),
                            "evidence_json": {"positions": []}}
            return Result()

    with pytest.raises(LookupError, match="historical_portfolio_invalid"):
        asyncio.run(PortfolioToolAdapter(Session()).execute(
            user_id=42, environment="paper", historical_date="2026-12-13"))
