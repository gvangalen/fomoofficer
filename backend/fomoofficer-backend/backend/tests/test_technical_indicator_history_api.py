import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from backend.api import technical_data_api
from backend.infrastructure.repositories.technical_data_repository import TechnicalDataRepository


def test_history_uses_exact_market_source_time_and_matching_candle(monkeypatch):
    reading = SimpleNamespace(
        value=0.96,
        timestamp=datetime(2026, 12, 13, 10, 0),
        source_observed_at=datetime(2026, 12, 12, 23, 59, 59),
    )
    repository = SimpleNamespace(
        get_indicator_history=AsyncMock(return_value=[reading]),
        get_candle_prices_for_history=AsyncMock(return_value={
            datetime(2026, 12, 12).date(): 48000.0,
        }),
    )
    monkeypatch.setattr(technical_data_api, "TechnicalDataRepository", lambda _session: repository)

    result = asyncio.run(technical_data_api.get_indicator_history(
        "ma_200", symbol="btc", limit=90, market_id=71, hours=168,
        current_user={"id": 5}, session=object(),
    ))

    repository.get_indicator_history.assert_awaited_once_with(
        "ma_200", 5, symbol="BTC", limit=90, market_id=71, hours=168,
    )
    repository.get_candle_prices_for_history.assert_awaited_once_with(
        71, reading.source_observed_at, reading.source_observed_at,
    )
    assert result[0].timestamp == reading.source_observed_at
    assert result[0].reference_price == 50000.0


def test_history_never_invents_average_price_without_exact_candle(monkeypatch):
    reading = SimpleNamespace(value=1.02, source_observed_at=datetime(2026, 12, 12, 23, 59, 59))
    repository = SimpleNamespace(
        get_indicator_history=AsyncMock(return_value=[reading]),
        get_candle_prices_for_history=AsyncMock(return_value={}),
    )
    monkeypatch.setattr(technical_data_api, "TechnicalDataRepository", lambda _session: repository)

    result = asyncio.run(technical_data_api.get_indicator_history(
        "ma_50", symbol="BTC", limit=90, market_id=71, hours=168,
        current_user={"id": 5}, session=object(),
    ))

    assert result[0].reference_price is None


def test_history_query_is_scoped_to_owner_market_and_dated_sources():
    class _Result:
        def scalars(self):
            return self

        def all(self):
            return []

    class _Session:
        def __init__(self):
            self.statement = None

        async def execute(self, statement):
            self.statement = statement
            return _Result()

    session = _Session()
    asyncio.run(TechnicalDataRepository(session).get_indicator_history(
        "rsi", 5, symbol="BTC", market_id=71, hours=168,
    ))

    statement = str(session.statement)
    assert "technical_indicators.user_id" in statement
    assert "technical_indicators.market_id" in statement
    assert "technical_indicators.source_observed_at IS NOT NULL" in statement
    assert "technical_indicators.source_observed_at >=" in statement
