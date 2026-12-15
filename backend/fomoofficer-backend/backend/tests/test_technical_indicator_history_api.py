import asyncio
from datetime import datetime, time, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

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
        get_completed_candles_for_history=AsyncMock(return_value=[]),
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
        get_completed_candles_for_history=AsyncMock(return_value=[]),
    )
    monkeypatch.setattr(technical_data_api, "TechnicalDataRepository", lambda _session: repository)

    result = asyncio.run(technical_data_api.get_indicator_history(
        "ma_50", symbol="BTC", limit=90, market_id=71, hours=168,
        current_user={"id": 5}, session=object(),
    ))

    assert result[0].reference_price is None


def _candles(count=230):
    today = datetime.now(timezone.utc).date()
    candles = []
    for index in range(count):
        close = 100 + index * 0.1 + ((index % 7) - 3) * 0.4
        candles.append({
            "high": close + 1, "low": close - 1, "close": close,
            "observed_at": datetime.combine(today - timedelta(days=count - index), time(23, 59, 59)),
        })
    return candles


def test_history_reconstructs_ma_from_existing_completed_pair_candles(monkeypatch):
    repository = SimpleNamespace(
        get_indicator_history=AsyncMock(return_value=[]),
        get_completed_candles_for_history=AsyncMock(return_value=_candles()),
    )
    monkeypatch.setattr(technical_data_api, "TechnicalDataRepository", lambda _session: repository)

    result = asyncio.run(technical_data_api.get_indicator_history(
        "ma_200", symbol="BTC", limit=90, market_id=71, hours=168,
        current_user={"id": 5}, session=object(),
    ))

    assert len(result) >= 6
    assert all(point.reference_price and point.reference_price > 0 for point in result)
    assert result[-1].timestamp.date() == datetime.now(timezone.utc).date() - timedelta(days=1)
    repository.get_completed_candles_for_history.assert_awaited_once_with(71, "BTC", 168)


def test_live_rsi_reading_extends_closed_candle_history(monkeypatch):
    live_time = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=5)
    live = SimpleNamespace(value=32.45, source_observed_at=live_time)
    repository = SimpleNamespace(
        get_indicator_history=AsyncMock(return_value=[live]),
        get_completed_candles_for_history=AsyncMock(return_value=_candles()),
    )
    monkeypatch.setattr(technical_data_api, "TechnicalDataRepository", lambda _session: repository)

    result = asyncio.run(technical_data_api.get_indicator_history(
        "rsi", symbol="BTC", limit=90, market_id=71, hours=168,
        current_user={"id": 5}, session=object(),
    ))

    assert len(result) >= 7
    assert result[-1].value == 32.45
    assert result[-1].timestamp == live_time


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


@pytest.mark.parametrize("indicator", [
    "rsi", "ma_50", "ma_200", "ema_20_gap_pct", "ema_50_gap_pct",
    "macd_hist_pct", "atr_pct", "adx",
])
def test_daily_technical_history_uses_previous_dated_reading_for_every_indicator(indicator):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    current = SimpleNamespace(value=1.5, source_observed_at=now - timedelta(hours=2))
    previous = SimpleNamespace(value=1.0, source_observed_at=now - timedelta(hours=27))

    class _Result:
        def __init__(self, rows):
            self.rows = rows

        def scalars(self):
            return self

        def all(self):
            return self.rows

        def first(self):
            return self.rows[0] if self.rows else None

    class _Session:
        def __init__(self):
            self.statements = []

        async def execute(self, statement):
            self.statements.append(str(statement))
            return _Result([current] if len(self.statements) == 1 else [previous])

    session = _Session()
    rows = asyncio.run(TechnicalDataRepository(session).get_indicator_history(
        indicator, 5, symbol="BTC", market_id=71, hours=24,
    ))

    assert rows == [previous, current]
    assert len(session.statements) == 2
    assert all("technical_indicators.user_id" in query and
               "technical_indicators.market_id" in query and
               "technical_indicators.source_observed_at" in query
               for query in session.statements)
    assert "technical_indicators.source_observed_at <" in session.statements[1]


def test_daily_technical_history_never_shows_old_only_trend():
    class _Result:
        def scalars(self):
            return self

        def all(self):
            return []

    session = SimpleNamespace(execute=AsyncMock(return_value=_Result()))
    rows = asyncio.run(TechnicalDataRepository(session).get_indicator_history(
        "macd_hist_pct", 5, symbol="BTC", market_id=71, hours=24,
    ))

    assert rows == []
    session.execute.assert_awaited_once()


def test_daily_technical_comparison_keeps_owner_pair_and_indicator_scope():
    engine = create_engine("sqlite:///:memory:")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with engine.begin() as connection:
        connection.execute(text("""CREATE TABLE technical_indicators (
            id INTEGER PRIMARY KEY, indicator TEXT, value REAL, score REAL,
            advies TEXT, uitleg TEXT, symbol TEXT, market_id INTEGER,
            user_id INTEGER, timestamp DATETIME, source_observed_at DATETIME
        )"""))
        connection.execute(text("""INSERT INTO technical_indicators
            (id, indicator, value, symbol, market_id, user_id, timestamp, source_observed_at)
            VALUES (:id, :indicator, :value, :symbol, :market_id, :user_id, :stamp, :stamp)
        """), [
            {"id": 1, "indicator": "macd_hist_pct", "value": 0.4, "symbol": "BTC", "market_id": 71,
             "user_id": 5, "stamp": now - timedelta(hours=2)},
            {"id": 2, "indicator": "macd_hist_pct", "value": -0.5, "symbol": "BTC", "market_id": 71,
             "user_id": 5, "stamp": now - timedelta(hours=27)},
            {"id": 3, "indicator": "macd_hist_pct", "value": 2, "symbol": "BTC", "market_id": 71,
             "user_id": 6, "stamp": now - timedelta(hours=26)},
            {"id": 4, "indicator": "macd_hist_pct", "value": 3, "symbol": "ETH", "market_id": 71,
             "user_id": 5, "stamp": now - timedelta(hours=25)},
            {"id": 5, "indicator": "macd_hist_pct", "value": 4, "symbol": "BTC", "market_id": 72,
             "user_id": 5, "stamp": now - timedelta(hours=25)},
            {"id": 6, "indicator": "rsi", "value": 30, "symbol": "BTC", "market_id": 71,
             "user_id": 5, "stamp": now - timedelta(hours=25)},
        ])

    class _Session:
        async def execute(self, statement):
            with Session(engine) as db:
                return db.execute(statement).freeze()()

    rows = asyncio.run(TechnicalDataRepository(_Session()).get_indicator_history(
        "macd_hist_pct", 5, symbol="BTC", market_id=71, hours=24,
    ))
    assert [row.id for row in rows] == [2, 1]


def test_candle_history_query_is_scoped_to_pair_and_final_candles():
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
    asyncio.run(TechnicalDataRepository(session).get_completed_candles_for_history(
        71, "BTC", 168,
    ))

    statement = str(session.statement)
    assert "market_data.market_id" in statement
    assert "market_data.symbol" in statement
    assert "market_data.is_final_candle IS true" in statement


def test_macro_history_uses_owner_symbol_and_source_dates(monkeypatch):
    reading = {"value": 105.67, "timestamp": datetime(2026, 12, 12, 18, 0)}
    repository = SimpleNamespace(get_non_technical_history=AsyncMock(return_value=[reading]))
    monkeypatch.setattr(technical_data_api, "TechnicalDataRepository", lambda _session: repository)
    result = asyncio.run(technical_data_api.get_market_or_macro_indicator_history(
        "macro", "DXY", symbol="btc", market_id=71, hours=168, limit=500,
        current_user={"id": 5}, session=object(),
    ))
    repository.get_non_technical_history.assert_awaited_once_with(
        "macro", "dxy", 5, "BTC", 71, 168, 500,
    )
    assert result[0].value == 105.67
    assert result[0].timestamp == reading["timestamp"]


def test_market_and_macro_history_queries_keep_pair_and_owner_scope():
    class _Result:
        def all(self):
            return []

    class _Session:
        def __init__(self):
            self.statements = []

        async def execute(self, statement):
            self.statements.append(str(statement))
            return _Result()

    session = _Session()
    repository = TechnicalDataRepository(session)
    asyncio.run(repository.get_non_technical_history("market", "price", 5, "BTC", 71, 168, 500))
    assert "market_data_indicators.user_id" in session.statements[0]
    assert "market_data_indicators.market_id" in session.statements[0]
    assert "market_data_indicators.source_observed_at >=" in session.statements[0]
    assert "market_data.market_id" in session.statements[1]
    assert "market_data.is_final_candle IS true" in session.statements[1]
    session.statements.clear()
    asyncio.run(repository.get_non_technical_history("macro", "dxy", 5, "BTC", 71, 168, 500))
    assert "macro_data.user_id" in session.statements[0]
    assert "macro_data.symbol" in session.statements[0]
    assert "macro_data.source_observed_at >=" in session.statements[0]


def test_macro_history_deduplicates_before_limiting_old_days():
    engine = create_engine("sqlite:///:memory:")
    today = datetime.now(timezone.utc).date()
    dates = [datetime.combine(today - timedelta(days=offset), time(12)) for offset in (3, 2, 1)]
    with engine.begin() as connection:
        connection.execute(text("""CREATE TABLE macro_data (
            id INTEGER PRIMARY KEY, user_id INTEGER, symbol TEXT, name TEXT,
            value REAL, source_observed_at DATETIME
        )"""))
        connection.execute(text("""INSERT INTO macro_data
            (id, user_id, symbol, name, value, source_observed_at)
            VALUES (:id, 5, 'BTC', 'dxy', :value, :stamp)"""), [
                {"id": 1, "value": 100, "stamp": dates[0]},
                {"id": 2, "value": 101, "stamp": dates[1]},
                {"id": 3, "value": 102, "stamp": dates[2]},
                {"id": 4, "value": 103, "stamp": dates[2] + timedelta(hours=1)},
            ])

    class _Session:
        async def execute(self, statement):
            with engine.connect() as connection:
                return connection.execute(statement).freeze()()

    result = asyncio.run(TechnicalDataRepository(_Session()).get_non_technical_history(
        "macro", "dxy", 5, "BTC", None, 168, 3,
    ))
    assert [point["value"] for point in result] == [100, 101, 103]


def test_macro_day_history_uses_previous_real_source_reading_only_with_current_reading():
    engine = create_engine("sqlite:///:memory:")
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    with engine.begin() as connection:
        connection.execute(text("""CREATE TABLE macro_data (
            id INTEGER PRIMARY KEY, user_id INTEGER, symbol TEXT, name TEXT,
            value REAL, source_observed_at DATETIME
        )"""))
        connection.execute(text("""INSERT INTO macro_data
            (id, user_id, symbol, name, value, source_observed_at)
            VALUES (:id, 5, 'BTC', 'dxy', :value, :stamp)"""), [
                {"id": 1, "value": 104, "stamp": now - timedelta(days=2)},
                {"id": 2, "value": 105, "stamp": now - timedelta(hours=2)},
            ])

    class _Session:
        async def execute(self, statement):
            with engine.connect() as connection:
                return connection.execute(statement).freeze()()

    repository = TechnicalDataRepository(_Session())
    points = asyncio.run(repository.get_non_technical_history(
        "macro", "dxy", 5, "BTC", None, 24, 500,
    ))
    assert [point["value"] for point in points] == [104, 105]
    stale = asyncio.run(repository.get_non_technical_history(
        "macro", "dxy", 5, "BTC", None, 1, 500,
    ))
    assert stale == []


def test_market_change_history_uses_dated_quotes_and_one_point_per_day():
    engine = create_engine("sqlite:///:memory:")
    # Keep both synthetic intraday quotes on the same UTC date, including
    # when the suite runs shortly after midnight.
    now = datetime.now(timezone.utc).replace(
        hour=12, minute=0, second=0, microsecond=0, tzinfo=None,
    )
    yesterday = now - timedelta(days=2)
    with engine.begin() as connection:
        connection.execute(text("""CREATE TABLE market_data_indicators (
            id INTEGER PRIMARY KEY, user_id INTEGER, symbol TEXT, market_id INTEGER,
            name TEXT, value REAL, source_observed_at DATETIME
        )"""))
        connection.execute(text("""CREATE TABLE market_data (
            id INTEGER PRIMARY KEY, symbol TEXT, market_id INTEGER,
            change_24h REAL, source_observed_at DATETIME, is_final_candle BOOLEAN
        )"""))
        connection.execute(text("""INSERT INTO market_data_indicators
            (id, user_id, symbol, market_id, name, value, source_observed_at)
            VALUES (1, 5, 'BTC', 71, 'change_24h', -3, :stamp)"""),
            {"stamp": yesterday})
        connection.execute(text("""INSERT INTO market_data
            (id, symbol, market_id, change_24h, source_observed_at, is_final_candle)
            VALUES (:id, 'BTC', :market_id, :value, :stamp, 0)"""), [
                {"id": 1, "market_id": 71, "value": -2, "stamp": yesterday + timedelta(minutes=5)},
                {"id": 2, "market_id": 71, "value": 1, "stamp": now - timedelta(hours=2)},
                {"id": 3, "market_id": 71, "value": 2, "stamp": now - timedelta(hours=1)},
                {"id": 4, "market_id": 72, "value": 99, "stamp": now - timedelta(minutes=30)},
            ])

    class _Session:
        async def execute(self, statement):
            with engine.connect() as connection:
                return connection.execute(statement).freeze()()

    points = asyncio.run(TechnicalDataRepository(_Session()).get_non_technical_history(
        "market", "change_24h", 5, "BTC", 71, 168, 500,
    ))
    assert [point["value"] for point in points] == [-2, 2]
    intraday = asyncio.run(TechnicalDataRepository(_Session()).get_non_technical_history(
        "market", "change_24h", 5, "BTC", 71, 24, 500,
    ))
    assert [point["value"] for point in intraday] == [1, 2]
