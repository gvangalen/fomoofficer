"""Synthetic account-aware read/feed boundaries, no provider network or real database."""
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from backend.services.finn_coach_feed_service import FinnCoachFeedService
from backend.tests.test_finn_live_portfolio_feed import Rows
from backend.tests.test_finn_bitvavo_deposit_feed import ActiveSession, _install_deposit_account
from backend.tests.test_live_portfolio_allocation_service import Session
from backend.services import live_portfolio_allocation_service as allocation
from backend.engine.trading_bot_execution import _get_live_exchange_balance, _execute_on_exchange_sync


def _feed_context(count, *, free_unknown=False):
    from backend.domain.broker_account_identity import BrokerAccountIdentity
    from backend.services.broker_account_aggregation import account_reading, aggregate_accounts
    now = datetime.now(timezone.utc)
    identities = [BrokerAccountIdentity(7, 12 + i, 45 + i, 2 + i,
                                      "bitvavo" if i == 0 else "bybit", "eu") for i in range(count)]
    raw = {}
    for identity in identities:
        raw[identity.connection_id] = {"connection_id": identity.connection_id,
            "connection_fingerprint": "a" * 64, "broker_credential_version": identity.credential_version,
            "broker_name": identity.broker_name, "broker_region": identity.region,
            "exchange_name": identity.broker_name, "balance_time_basis": "provider",
            "observed_at": now, "as_of": now, "total_eur": 100,
            "cash_eur": None if free_unknown else 90, "position_value_eur": 400,
            "positions": {"BTC": 0.01}, "prices_eur": {"BTC": 40000}}
    readings = [account_reading(identity, raw[identity.connection_id], now=now) for identity in identities]
    return {"accounts": readings, "combined": aggregate_accounts(user_id=7, identities=identities,
                                                                 readings=readings), "_raw_accounts": raw}


async def _feed_read_sql(sql, params):
    query = str(sql)
    assert params == {"user_id": 7}
    if "FROM users" in query:
        return Rows(first={"cash_limit": "25"})
    if "FROM bot_configs" in query:
        return Rows(first=0)
    if "FROM bot_orders" in query:
        return Rows(all=[])
    if "FROM finn_coach_feed_items" in query:
        return Rows(first=None)
    if "UPDATE finn_live_balance_observations" in query:
        return Rows()
    pytest.fail("Unexpected feed SQL: " + query)


@pytest.mark.parametrize("count", [1, 2])
def test_low_cash_publication_has_truthful_combined_membership(monkeypatch, count):
    context = _feed_context(count)
    async def read(session, *, user_id, include_context):
        assert user_id == 7 and include_context is True
        return context
    monkeypatch.setattr("backend.services.multi_broker_portfolio_service.read_multi_broker_portfolio", read)
    feed = FinnCoachFeedService(SimpleNamespace(execute=_feed_read_sql))
    feed.publish = AsyncMock(return_value="low-cash")
    feed.resolve = AsyncMock()
    assert asyncio.run(feed.reconcile_live_portfolio_events(user_id=7)) == ["low-cash"]
    event = feed.publish.await_args.kwargs
    assert event["event_key"] == "portfolio-cash:live" and event["event_type"] == "live_portfolio_cash_low"
    facts = event["evidence"]
    assert facts["cash_pct"] == 20 and facts["limit_pct"] == 25
    assert facts["cash_eur"] == f"{100 * count}.00" and facts["equity_eur"] == f"{500 * count}.00"
    assert facts["broker_scope"] == "combined_live_spot_accounts"
    assert facts["broker_accounts"] == [{name: account[name] for name in (
        "broker_connection_id", "broker_credential_version", "broker_name", "broker_region")}
        for account in context["accounts"]]
    assert "exchange_name" not in facts  # A combined value is not a fabricated first broker.
    assert event["source_observed_at"] == context["combined"]["as_of"]


def test_unknown_free_cash_remains_incomplete_and_never_publishes_cash_alert(monkeypatch):
    context = _feed_context(1, free_unknown=True)
    assert context["combined"]["status"] == "incomplete"
    assert context["combined"]["total_equity"] is None
    async def read(session, *, user_id, include_context):
        assert user_id == 7 and include_context is True
        return context
    monkeypatch.setattr("backend.services.multi_broker_portfolio_service.read_multi_broker_portfolio", read)
    now = datetime.now(timezone.utc)
    async def with_proven_fill(sql, params):
        if "JOIN bot_executions" in str(sql):
            assert params == {"user_id": 7}
            return Rows(all=[{"id": 19, "bot_id": 3, "symbol": "BTC", "side": "buy",
                "status": "filled", "updated_at": now, "executed_qty": 0.01,
                "ledger_amount_eur": 500, "bot_name": "Synthetic Live"}])
        return await _feed_read_sql(sql, params)
    feed = FinnCoachFeedService(SimpleNamespace(execute=with_proven_fill))
    feed.publish = AsyncMock(return_value="proven-fill")
    feed.resolve = AsyncMock()
    assert asyncio.run(feed.reconcile_live_portfolio_events(user_id=7)) == ["proven-fill"]
    feed.publish.assert_awaited_once()
    event = feed.publish.await_args.kwargs
    assert event["event_type"] == "live_trade_filled" and event["event_key"] == "live-order:19"
    assert event["evidence"]["amount_eur"] == "500.00"
    assert "portfolio_cash_pct" not in event["evidence"]


@pytest.mark.parametrize("status,rejects", [("disabled", False), ("binding_required", False), ("active", True)])
def test_deposit_missing_disabled_or_unresolvable_epoch_never_opens_client(monkeypatch, status, rejects):
    _install_deposit_account(monkeypatch, status=status, resolver_rejects=rejects)
    async def no_client(*args):
        pytest.fail("Unavailable deposit epoch may not select a default or foreign account")
    monkeypatch.setattr("backend.services.exchange_service.ExchangeService.get_client", no_client)
    feed = FinnCoachFeedService(ActiveSession())
    feed.publish = AsyncMock()
    assert asyncio.run(feed.reconcile_bitvavo_deposits(user_id=7)) == []
    feed.publish.assert_not_awaited()


def test_cash_allocation_replacement_preserves_other_account_rows():
    class RetainedSession(Session):
        def __init__(self):
            super().__init__({1})
            self.rows = {(7, 12, 1): 10, (7, 13, 3): 70}
        async def execute(self, statement, params):
            sql = str(statement)
            if "DELETE FROM live_portfolio_cash_allocations" in sql:
                assert "broker_connection_id=:connection_id" in sql
                self.rows = {k: v for k, v in self.rows.items()
                             if (k[0], k[1]) != (params["user_id"], params["connection_id"])}
            if "INSERT INTO live_portfolio_cash_allocations" in sql:
                self.rows[(params["user_id"], params["connection_id"], params["bot_id"])] = params["amount_eur"]
            return await super().execute(statement, params)
    session = RetainedSession()
    account = {"exchange_name": "bitvavo", "cash_eur": 100,
               "broker_connection_id": 12, "broker_credential_version": 2}
    assert asyncio.run(allocation.replace_allocations(session, 7, account,
        [{"bot_id": 1, "amount_eur": "20.00"}])) == {1: 20}
    assert session.rows == {(7, 12, 1): 20, (7, 13, 3): 70}
    assert not any("bot_orders" in sql or "bot_ledger" in sql for sql, _ in session.calls)


def test_two_accounts_balance_read_resolves_only_the_bots_original_epoch(monkeypatch):
    calls = []
    names = ["user_id", "broker_connection_id", "broker_name", "region", "account_scope", "status",
             "credential_id", "credential_version", "is_active", "revoked_at", "api_key", "api_secret", "api_passphrase"]
    # Account B exists, but cannot be selected through ordering or a default.
    accounts = {12: (7, 12, "bitvavo", "eu", "spot", "active", 45, 2, True, None, "selected-key", "selected-secret", None),
                13: (7, 13, "bybit", "eu", "spot", "active", 46, 3, True, None, "other-key", "other-secret", None)}
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, sql, params):
            calls.append((sql, params))
            if "FROM bot_configs" in sql:
                assert params == (7, 77)
                self.rows = [(7, True, 12, 2)]
            else:
                assert "a.user_id=%s AND a.id=%s" in sql
                assert params == (7, 12, 2, None, None)
                self.rows = [accounts[params[1]]]
                self.description = [(name,) for name in names]
        def fetchall(self): return self.rows
    class Connection:
        def cursor(self): return Cursor()
    client = SimpleNamespace(id="bitvavo", fetch_balance=AsyncMock(return_value={"total": {"EUR": 100}}),
                             close=AsyncMock())
    async def selected(adapter, key, secret, passphrase):
        assert (adapter, key, secret, passphrase) == ("bitvavo", "selected-key", "selected-secret", None)
        return client
    monkeypatch.setattr("backend.services.exchange_service.ExchangeService.get_client", selected)
    assert _get_live_exchange_balance(Connection(), 7, bot_id=77) == ("bitvavo", {"total": {"EUR": 100}})
    assert len(calls) == 2
    client.close.assert_awaited_once()


def test_legacy_automatic_sender_remains_closed_before_any_client():
    with pytest.raises(RuntimeError, match="confirmed account-bound preflight"):
        _execute_on_exchange_sync(None, 7, "bitvavo", "BTC", "buy", 0.001, 50000, order_id=12)


@pytest.mark.parametrize("state", ["foreign_bot", "unbound_bot", "retired_epoch"])
def test_balance_helper_never_opens_client_for_unavailable_bot_epoch(monkeypatch, state):
    from backend.domain.broker_account_identity import BrokerIdentityError
    class Cursor:
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def execute(self, sql, params):
            if "FROM bot_configs" in sql:
                assert "user_id=%s AND id=%s" in sql and params == (7, 77)
                self.rows = [] if state == "foreign_bot" else [(7, True, None, None)] if state == "unbound_bot" else [(7, True, 12, 2)]
            else:
                assert "a.user_id=%s AND a.id=%s" in sql
                assert params == (7, 12, 2, None, None)
                assert "k.is_active IS TRUE AND k.revoked_at IS NULL" in sql
                self.rows = []  # The persisted epoch was retired, not replaced by today's default.
        def fetchall(self): return self.rows
    class Connection:
        def cursor(self): return Cursor()
    async def no_client(*args):
        pytest.fail("Unavailable owner/bot/epoch must not fall back to another client")
    monkeypatch.setattr("backend.services.exchange_service.ExchangeService.get_client", no_client)
    with pytest.raises(BrokerIdentityError):
        _get_live_exchange_balance(Connection(), 7, bot_id=77)
