import asyncio
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.api import exchange_api
from backend.schemas.exchange_schema import ExchangeKeySchema
from backend.services.exchange_service import ExchangeService


class _Session:
    def __init__(self, pending=False):
        self.pending = pending
        self.queries = []

    async def execute(self, query, parameters):
        self.queries.append((str(query), parameters))
        return SimpleNamespace(first=lambda: (1,) if self.pending else None)


def test_legacy_key_write_requires_explicit_account_route_without_any_write(monkeypatch):
    async def no_provider(*_args, **_kwargs):
        pytest.fail("Legacy key writes must not contact a broker")
    monkeypatch.setattr(ExchangeService, "get_client", no_provider)
    payload = ExchangeKeySchema(exchange_name="bybit", api_key="test", api_secret="test")
    session = _Session()
    with pytest.raises(HTTPException) as exc:
        asyncio.run(exchange_api.save_exchange_keys(payload, {"id": 1}, session))
    assert exc.value.status_code == 409
    assert exc.value.detail["code"] == "BROKER_CONNECTION_ID_REQUIRED"
    assert session.queries == []


def test_pending_live_order_prevents_exchange_disconnection(monkeypatch):
    async def no_disconnect(*_args, **_kwargs):
        pytest.fail("Pending-order refusal must precede any account mutation")
    monkeypatch.setattr("backend.services.broker_connection_service.disconnect_broker", no_disconnect)
    session = _Session(pending=True)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(exchange_api.delete_exchange_keys("bitvavo", {"id": 1}, session))
    assert exc.value.status_code == 409
    pending_sql, parameters = next((sql, params) for sql, params in session.queries if "FROM bot_orders" in sql)
    assert "exchange_name IS NULL" in pending_sql
    assert "user_id=:user_id" in pending_sql
    assert parameters == {"user_id": 1, "exchange_name": "bitvavo"}
    assert not any(sql.lstrip().upper().startswith(("UPDATE", "DELETE", "INSERT")) for sql, _ in session.queries)


def test_exchange_valuation_requires_current_two_sided_quote():
    assert ExchangeService.verified_eur_ticker_price(
        {"symbol": "USDT/EUR", "last": 0.9, "bid": 0.899, "ask": 0.901}, "USDT"
    ) == 0.9
    with pytest.raises(ValueError, match="stale"):
        ExchangeService.verified_eur_ticker_price(
            {"symbol": "USDT/EUR", "last": 0.9, "bid": 0.899, "ask": 0.901, "timestamp": 1}, "USDT"
        )
    with pytest.raises(ValueError, match="wide"):
        ExchangeService.verified_eur_ticker_price(
            {"symbol": "USDT/EUR", "last": 0.9, "bid": 0.8, "ask": 1.0}, "USDT"
        )
    with pytest.raises(ValueError, match="spot EUR pair"):
        ExchangeService.verified_eur_ticker_price(
            {"symbol": "USDT/EUR:EUR", "last": 0.9, "bid": 0.899, "ask": 0.901}, "USDT"
        )


def test_exact_live_ticker_never_substitutes_another_quote_or_derivative():
    ticker = {"symbol": "BTC/USDT", "last": 90000, "bid": 89990, "ask": 90010}
    assert ExchangeService.verified_spot_ticker_price(ticker, "BTC", "USDT") == 90000
    with pytest.raises(ValueError, match="spot EUR pair"):
        ExchangeService.verified_spot_ticker_price(ticker, "BTC", "EUR")
    with pytest.raises(ValueError, match="spot USDT pair"):
        ExchangeService.verified_spot_ticker_price({**ticker, "symbol": "BTC/USDT:USDT"}, "BTC", "USDT")
    with pytest.raises(ValueError, match="timestamp is missing"):
        ExchangeService.verified_spot_ticker_price(ticker, "BTC", "USDT", require_timestamp=True)


@pytest.mark.parametrize("market_change,amount,price", [
    ({"spot": False, "contract": True}, 0.001, 50000),
    ({"active": False}, 0.001, 50000),
    ({"quote": "USDT"}, 0.001, 50000),
    ({"symbol": "BTC/EUR:EUR"}, 0.001, 50000),
    ({"limits": {"cost": {"min": 100}}}, 0.001, 50000),
    ({}, 0.00015, 50000),
    ({}, 0.001, 50000.005),
])
def test_exact_live_spot_order_market_fails_closed_on_exchange_mismatch(
    market_change, amount, price,
):
    class Client:
        async def load_markets(self):
            market = {"symbol": "BTC/EUR", "base": "BTC", "quote": "EUR",
                      "spot": True, "active": True, "contract": False,
                      "limits": {"cost": {"min": 10}}}
            market.update(market_change)
            return {"BTC/EUR": market}

        def amount_to_precision(self, _pair, value):
            return f"{value:.4f}"

        def price_to_precision(self, _pair, value):
            return f"{value:.2f}"

    with pytest.raises(ValueError):
        asyncio.run(ExchangeService.require_exact_spot_order_market(
            Client(), "BTC", "EUR", amount, price,
        ))


def test_exact_live_spot_order_market_accepts_verified_eur_pair():
    class Client:
        async def load_markets(self):
            return {"BTC/EUR": {"symbol": "BTC/EUR", "base": "BTC", "quote": "EUR",
                                "spot": True, "active": True, "contract": False,
                                "limits": {"amount": {"min": 0.0001},
                                           "cost": {"min": 10, "max": 500}}}}

        def amount_to_precision(self, _pair, value):
            return f"{value:.4f}"

        def price_to_precision(self, _pair, value):
            return f"{value:.2f}"

    assert asyncio.run(ExchangeService.require_exact_spot_order_market(
        Client(), "BTC", "EUR", 0.001, 50000,
    )) == "BTC/EUR"
