"""Equivalent selected-broker negative coverage; historical policy assertions stay unchanged."""
import asyncio
from datetime import datetime, timedelta, timezone

import pytest
from fastapi import HTTPException

from backend.schemas.bot_schema import BotManualOrderSchema
from backend.services.bot_service import BotService
from backend.tests.test_bot_service import (
    _FakeSession, _BoundManualOrderRepo, _install_bound_live_contract,
)


@pytest.mark.parametrize("problem", ["stale", "undated", "wrong_pair", "nonfinite"])
def test_selected_broker_quote_failure_never_falls_back_to_other_market_data(monkeypatch, problem):
    _install_bound_live_contract(monkeypatch)
    session = _FakeSession()
    service = BotService(session)
    repo = _BoundManualOrderRepo()
    service.repository = repo
    reads = []

    class Client:
        id = "bitvavo"
        closed = 0

        async def load_markets(self):
            return {"BTC/EUR": {"symbol": "BTC/EUR", "base": "BTC", "quote": "EUR",
                                "spot": True, "active": True}}

        def amount_to_precision(self, pair, value):
            assert pair == "BTC/EUR"
            return str(value)

        def price_to_precision(self, pair, value):
            assert pair == "BTC/EUR"
            return str(value)

        async def fetch_ticker(self, pair):
            assert pair == "BTC/EUR"
            reads.append(pair)
            result = {"symbol": pair, "last": 50000, "bid": 49999, "ask": 50001,
                      "timestamp": int(datetime.now(timezone.utc).timestamp() * 1000)}
            if problem == "stale":
                result["timestamp"] = int((datetime.now(timezone.utc) - timedelta(minutes=10)).timestamp() * 1000)
            elif problem == "undated":
                result.pop("timestamp")
            elif problem == "wrong_pair":
                result["symbol"] = "BTC/USDT"
            else:
                result["last"] = float("inf")
            return result

        async def close(self):
            self.closed += 1

    client = Client()

    async def open_selected(adapter, api_key, api_secret, passphrase):
        assert (adapter, api_key, api_secret, passphrase) == (
            "bitvavo", "synthetic-bound-key", "synthetic-bound-secret", None)
        return client

    async def no_venue_fallback(*args):
        pytest.fail("Exact Live checks must not substitute a generic market-data quote")

    async def preflight(user_id, bot_id, token):
        assert (user_id, bot_id, token) == (1, 9, "synthetic-preflight")
        return {"decision_id": 1}

    service.require_fresh_live_market_price = no_venue_fallback
    service.require_recent_live_preflight = preflight
    monkeypatch.setattr("backend.services.bot_service.ExchangeService.get_client", open_selected)
    bot = asyncio.run(repo.get_bot_config(1, 9))
    payload = BotManualOrderSchema(bot_id=9, symbol="BTC", side="buy", quantity=0.001,
        price=50000, price_currency="EUR", idempotency_key="selected-broker-negative",
        risk_acknowledged=True, live_preflight_token="synthetic-preflight")
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.require_live_manual_order_preflight_context(1, bot, payload, 50))
    assert exc.value.detail["code"] == "LIVE_EXCHANGE_SPOT_MARKET_UNVERIFIED"
    assert reads == ["BTC/EUR"] and client.closed == 1
    assert repo.created_orders == 0 and session.executed == [] and session.commits == 0


def test_missing_bound_epoch_fails_before_client_or_order_read(monkeypatch):
    service = BotService(_FakeSession())
    async def unexpected_client(*args):
        pytest.fail("Unbound epoch must not select a default client")
    monkeypatch.setattr("backend.services.bot_service.ExchangeService.get_client", unexpected_client)
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service._bound_live_exchange_key(1, {"user_id": 1, "is_live": True,
            "broker_connection_id": 301, "broker_credential_version": None}))
    assert exc.value.detail["code"] == "LIVE_BROKER_BINDING_REQUIRED"
    assert service.session.executed == []
