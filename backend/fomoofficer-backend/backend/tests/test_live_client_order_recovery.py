import asyncio
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.services.bot_service import BotService
from backend.services.exchange_service import ExchangeService


def test_bitvavo_submission_uses_the_precommitted_client_order_id():
    order_id = str(uuid4())

    class Client:
        id = "bitvavo"
        calls = []
        closed = False

        async def create_order(self, *args):
            self.calls.append(args)
            return {"clientOrderId": order_id}

        async def close(self):
            self.closed = True

    client = Client()
    asyncio.run(ExchangeService.create_order(
        client, "BTC/EUR", "buy", 0.001, 50000, order_type="limit",
        client_order_id=order_id, operator_id=1_000_328,
    ))
    assert client.calls == [("BTC/EUR", "limit", "buy", 0.001, 50000,
                             {"clientOrderId": order_id, "operatorId": 1_000_328})]
    assert client.closed


def test_exact_bitvavo_submit_without_operator_id_never_reaches_exchange():
    class Client:
        id = "bitvavo"
        calls = 0
        async def create_order(self, *_args):
            self.calls += 1
        async def close(self):
            pass
    client = Client()
    with pytest.raises(ValueError, match="operator ID"):
        asyncio.run(ExchangeService.create_order(
            client, "BTC/EUR", "buy", 0.001, 50000, order_type="limit",
            client_order_id=str(uuid4()),
        ))
    assert client.calls == 0


@pytest.mark.parametrize("exchange,pair,kind,client_id", [
    ("bitvavo", "BTC/EUR", "limit", None),
    ("bybit", "BTC/EUR", "limit", str(uuid4())),
    ("bitvavo", "BTC", "limit", str(uuid4())),
    ("bitvavo", "ETH/EUR", "limit", str(uuid4())),
    ("bitvavo", "BTC/EUR", "market", str(uuid4())),
])
def test_unsupported_live_transport_cannot_submit(exchange, pair, kind, client_id):
    class Client:
        id = exchange
        closed = False

        async def create_order(self, *_args):
            pytest.fail("Unsupported transport reached exchange")

        async def close(self):
            self.closed = True

    client = Client()
    with pytest.raises(ValueError):
        asyncio.run(ExchangeService.create_order(
            client, pair, "buy", .001, 50000, order_type=kind,
            client_order_id=client_id, operator_id=1000009,
        ))
    assert client.closed


def test_read_only_lookup_uses_exact_market_and_client_order_id():
    order_id = str(uuid4())

    class Client:
        id = "bitvavo"
        calls = []
        closed = False

        async def private_get_order(self, params):
            self.calls.append(params)
            return {"orderId": "exchange-1"}

        async def close(self):
            self.closed = True

    client = Client()
    asyncio.run(ExchangeService.fetch_bitvavo_order_by_client_id(
        client, "BTC/EUR", order_id,
    ))
    assert client.calls == [{"market": "BTC-EUR", "clientOrderId": order_id}]
    assert client.closed


def test_unknown_order_lookup_is_owner_bound_read_only_and_fails_closed(monkeypatch):
    client_order_id = str(uuid4())
    key = SimpleNamespace(id=5, exchange_name="bitvavo", api_key="a",
                          api_secret="b", api_passphrase=None)
    order = {
        "id": 12, "symbol": "BTC", "side": "buy", "quantity": 0.001,
        "limit_price": 50000, "exchange_symbol": "BTC/EUR",
        "exchange_client_order_id": client_order_id, "exchange_key_hash": "same-key",
        "user_id": 7, "execution_environment": "live", "exchange_name": "bitvavo",
        "broker_connection_id": 301, "broker_credential_version": 2,
        "broker_credential_id": 55, "broker_region": "eu",
    }
    class Repo:
        def __init__(self):
            self.calls = []

        async def get_unknown_exact_live_order(self, user_id, order_id):
            self.calls.append((user_id, order_id))
            return order if (user_id, order_id) == (7, 12) else None

    class EpochSession:
        async def execute(self, query, params):
            assert "JOIN exchange_keys" in str(query)
            assert params == {"user_id": 7, "connection_id": 301,
                              "credential_version": 2, "credential_id": 55}
            row = {"user_id": 7, "broker_connection_id": 301, "credential_id": 55,
                   "credential_version": 2, "broker_name": "bitvavo", "region": "eu",
                   "account_scope": "spot", "status": "active", "is_active": True,
                   "revoked_at": None, "api_key": "synthetic", "api_secret": "synthetic",
                   "api_passphrase": None}
            return SimpleNamespace(mappings=lambda: SimpleNamespace(all=lambda: [row]))

    service = BotService(EpochSession())
    service.repository = Repo()
    monkeypatch.setattr(BotService, "_live_exchange_key_hash", staticmethod(lambda _: "same-key"))
    monkeypatch.setattr(ExchangeService, "get_client", staticmethod(lambda *args: _return_client()))

    async def _return_client():
        async def close():
            pass
        return SimpleNamespace(id="bitvavo", close=close)

    found = {"orderId": "exchange-12", "clientOrderId": client_order_id,
             "market": "BTC-EUR", "side": "buy", "orderType": "limit",
             "amount": "0.001", "price": "50000"}
    async def lookup(_client, pair, lookup_id):
        assert pair == "BTC/EUR" and lookup_id == client_order_id
        return found
    monkeypatch.setattr(ExchangeService, "fetch_bitvavo_order_by_client_id", staticmethod(lookup))
    assert asyncio.run(service.inspect_unknown_exact_live_order(7, 12)) == {
        "order_id": 12, "state": "matched_unreconciled",
    }
    assert service.repository.calls == [(7, 12)]
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.inspect_unknown_exact_live_order(8, 12))
    assert exc.value.status_code == 404
    monkeypatch.setattr(BotService, "_live_exchange_key_hash", staticmethod(lambda _: "different-key"))
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.inspect_unknown_exact_live_order(7, 12))
    assert exc.value.status_code == 409
    monkeypatch.setattr(BotService, "_live_exchange_key_hash", staticmethod(lambda _: "same-key"))
    for changed in ({"clientOrderId": str(uuid4())}, {"market": "BTC-USDT"},
                    {"amount": "0.002"}, {"orderId": ""}):
        found = {**found, **changed}
        assert asyncio.run(service.inspect_unknown_exact_live_order(7, 12))["state"] == "unresolved"
    order["exchange_order_id"] = "different-exchange-id"
    found = {**found, "orderId": "exchange-12"}
    assert asyncio.run(service.inspect_unknown_exact_live_order(7, 12))["state"] == "unresolved"
    async def unavailable(*_args):
        raise TimeoutError()
    monkeypatch.setattr(ExchangeService, "fetch_bitvavo_order_by_client_id", staticmethod(unavailable))
    assert asyncio.run(service.inspect_unknown_exact_live_order(7, 12))["state"] == "unresolved"


def test_unknown_order_with_exchange_id_remains_available_for_lookup():
    class Result:
        def mappings(self):
            return self

        def first(self):
            return {"id": 12, "exchange_order_id": "exchange-12"}

    class Session:
        async def execute(self, query, params):
            sql = str(query)
            assert params == {"user_id": 7, "order_id": 12}
            assert "o.user_id=:user_id" in sql
            assert "o.status='unknown_exchange_state'" in sql
            assert "o.exchange_order_id IS NULL" not in sql
            return Result()

    row = asyncio.run(BotRepository(Session()).get_unknown_exact_live_order(7, 12))
    assert row["exchange_order_id"] == "exchange-12"


def test_bitvavo_order_history_check_reads_one_exact_pair_order_without_sending():
    calls = []
    class Client:
        id = "bitvavo"
        async def private_get_orders(self, params):
            calls.append(params)
            return []

    asyncio.run(ExchangeService.require_bitvavo_order_history_access(Client(), "BTC/EUR"))
    assert calls == [{"market": "BTC-EUR", "limit": 1}]
    with pytest.raises(ValueError):
        asyncio.run(ExchangeService.require_bitvavo_order_history_access(Client(), "BTC/USDT"))
    assert len(calls) == 1
