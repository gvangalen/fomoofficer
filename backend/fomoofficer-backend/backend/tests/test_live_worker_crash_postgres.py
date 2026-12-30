"""Crash-window regression using only a disposable local PostgreSQL socket.

Run with LOCAL_POSTGRES_TEST_DSN. Exchange acceptance is a separate committed
fixture row, not an actual exchange request. No worker broker is involved.
"""

import asyncio
import json
import multiprocessing
import os
import re
import signal
from types import SimpleNamespace
from uuid import uuid4

import psycopg2
import pytest
from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine


def _guard(dsn):
    url = make_url(dsn)
    if dsn == "postgresql+asyncpg://securityqa:local-security-ci-only@127.0.0.1:5432/fomo_security_ci":
        return url
    host = url.query.get("host", "")
    port = url.query.get("port", "")
    if not (url.drivername == "postgresql+asyncpg" and url.host is None
            and url.port is None and url.username == "securityqa"
            and url.database == "fomo_security_sprint"
            and set(url.query) == {"host", "port"}
            and isinstance(host, str)
            and re.fullmatch(r"/(?:private/)?tmp/fomo-security-gate-pg\.[A-Za-z0-9]+", host)
            and isinstance(port, str) and port.isdecimal() and 1024 <= int(port) <= 65535):
        raise ValueError("Requires the disposable security sprint PostgreSQL socket")
    return url


def _connect(dsn, schema):
    url = _guard(dsn)
    assert re.fullmatch(r"crash_security_[a-f0-9]{32}", schema)
    return psycopg2.connect(dbname=url.database, user=url.username,
                            password=url.password, host=url.host or url.query["host"],
                            port=url.port or url.query["port"], options=f"-c search_path={schema}",
                            connect_timeout=5)


def _engine(dsn, schema):
    _guard(dsn)
    assert re.fullmatch(r"crash_security_[a-f0-9]{32}", schema)
    return create_async_engine(dsn, connect_args={"server_settings": {"search_path": schema}})


def _accept_and_die(dsn, schema, accepted, route):
    # A separate transaction proves the intent was visible before the simulated
    # exchange accepted the request. It cannot see uncommitted worker writes.
    with _connect(dsn, schema) as exchange:
        with exchange.cursor() as cur:
            cur.execute("SELECT status FROM bot_orders")
            assert cur.fetchall() == [("sending",)]
            if accepted:
                cur.execute("INSERT INTO simulated_acceptances(route) VALUES (%s)", (route,))
    os.kill(os.getpid(), signal.SIGKILL)


def _auto(dsn, schema, *, competing=False, side="sell"):
    from backend.engine import trading_bot_execution as worker

    def forbidden(*args, **kwargs):
        pytest.fail("unsupported or competing auto order reached exchange or intent mutation")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(worker, "_get_live_exchange_balance", forbidden)
        patch.setattr(worker, "_execute_on_exchange_sync", forbidden)
        patch.setattr(worker, "_claim_bot_decision_for_execution", forbidden)
        patch.setattr(worker, "increment_execution_safety_counter", lambda *_: None)
        with _connect(dsn, schema) as conn:
            worker._auto_execute_decision(
                conn=conn, user_id=7, bot_id=10, decision_id=5 if competing else 4,
                order={"symbol": "BTC", "side": side, "estimated_qty": .001,
                       "estimated_price": 50000}, is_live=True, mode="auto",
            )


async def _manual(dsn, schema, record_id, *, crash=None, competing=False):
    from backend.infrastructure.repositories.bot_repository import BotRepository
    from backend.schemas.bot_schema import BotManualOrderSchema
    from backend.services.bot_service import BotService, ExchangeService

    engine = _engine(dsn, schema)
    from backend.domain.broker_account_identity import BrokerAccountIdentity
    from backend.services.broker_account_resolver import BrokerCredentialSnapshot
    key = BrokerCredentialSnapshot(BrokerAccountIdentity(7, 21, 55, 1, "bitvavo", "eu"),
                                   "fixture", "fixture")
    bot = dict(id=9, is_live=True, is_active=True, market_id=44, strategy_market_id=44,
               setup_market_id=44, market_asset_symbol="BTC", symbol="BTC",
               quote_currency="EUR", market_active=True, setup_id=None,
               broker_connection_id=21, broker_credential_version=1)
    # This decimal previously failed the exact NUMERIC preflight comparison.
    payload = BotManualOrderSchema(bot_id=9, symbol="BTC", side="buy", quantity=.001,
                                  price=50000, price_currency="EUR", risk_acknowledged=True,
                                  idempotency_key="competing-key" if competing else "original-key",
                                  live_preflight_record_id=record_id)
    freshness = {"decision_id": 3, "source_timestamp": "2026-12-10T12:00:00+00:00"}
    context = dict(decision_freshness=freshness, exchange_pair="BTC/EUR", exchange_key_id=55,
                   exchange_key_hash=BotService._live_exchange_key_hash(key), decision_snapshot_hash="d" * 64,
                   **key.identity.persisted_binding())

    async def fixed(value, *args, **kwargs):
        return value

    class Client:
        id = "bitvavo"

        async def close(self):
            pass

    async def submit(*args, **kwargs):
        assert kwargs["client_order_id"] == str(record_id)
        if crash is None:
            pytest.fail("replay or competing manual order reached submission")
        _accept_and_die(dsn, schema, crash, "manual")

    try:
        async with engine.connect() as session:
            service = BotService(session)
            repo = BotRepository(session)
            service.repository = repo
            # Stub unrelated configuration, quote and risk inputs; retain the
            # actual transaction, consumed preflight, SQL and replay guards.
            repo.get_bot_config = lambda *_: fixed(bot)
            repo.lock_exact_live_order_parents = lambda *_: fixed(None)
            repo.exact_live_order_context_hash = lambda *_: fixed("c" * 64)
            repo.exact_live_decision_snapshot = lambda *_: fixed(("d" * 64, freshness["source_timestamp"]))
            repo.get_bot_ledger_stats = lambda *_: fixed({})
            async def resolve(_session, *, user_id, connection_id, credential_version, credential_id=None):
                assert (user_id, connection_id, credential_version) == (7, 21, 1)
                assert credential_id in (None, 55)
                return key
            service._paper_manual_buy_match = lambda *_: fixed({"allowed": True})
            service._live_missing_indicator_buy_ack = lambda *_: fixed({"allowed": True})
            service.require_live_manual_order_preflight_context = lambda *_: fixed(context)
            service.require_fresh_live_decision_context = lambda *_: fixed(freshness)
            service._actual_cash_for_order = lambda *_: fixed(1000)
            service._validate_manual_order_budget_context = lambda *_: None
            if crash is not None:
                await session.execute(text("""INSERT INTO live_manual_order_preflights
                    (id,user_id,bot_id,decision_id,idempotency_key,intent,context_hash,exchange_key_hash,expires_at,
                     broker_connection_id,broker_credential_version,broker_credential_id,broker_region)
                    VALUES (CAST(:id AS UUID),7,9,3,'original-key',CAST(:intent AS JSONB),:ch,:kh,
                            NOW()+INTERVAL '5 minutes',21,1,55,'eu')"""),
                    dict(id=str(record_id), intent=json.dumps(service._exact_live_order_intent(bot, payload, context)),
                         ch="c" * 64, kh=context["exchange_key_hash"]))
                await session.commit()
            with pytest.MonkeyPatch.context() as patch:
                patch.setattr(service, "_exact_live_manual_order_enabled", lambda *_: True)
                patch.setattr("backend.services.broker_account_resolver.resolve_broker_credential", resolve)
                patch.setattr(ExchangeService, "get_client", lambda *_: fixed(Client()))
                patch.setattr(ExchangeService, "require_exact_spot_order_market", lambda *_: fixed("BTC/EUR"))
                patch.setattr(ExchangeService, "create_order", submit)
                return await service.create_manual_order(payload, user_id=7)
    finally:
        await engine.dispose()


def _child(dsn, schema, accepted, record_id):
    asyncio.run(_manual(dsn, schema, record_id, crash=accepted))
    raise AssertionError("worker returned without reaching crash point")


@pytest.mark.parametrize(("route", "accepted"), [
    ("auto", False), ("manual", False), ("manual", True),
], ids=["auto-rejected-before-intent", "manual-before-acceptance", "manual-after-acceptance"])
def test_live_worker_submission_boundary(route, accepted):
    dsn = os.getenv("LOCAL_POSTGRES_TEST_DSN")
    if not dsn:
        pytest.skip("requires explicitly supplied disposable local PostgreSQL DSN")
    _guard(dsn)
    schema = "crash_security_" + uuid4().hex
    record_id = uuid4()
    conn = _connect(dsn, schema)
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(f"CREATE SCHEMA {schema}")
                cur.execute("""
                    CREATE TABLE plan_link_review (user_id INT NOT NULL, strategy_id INT PRIMARY KEY);
                    CREATE TABLE bot_configs (id INT PRIMARY KEY, user_id INT, market_id INT,
                        mode TEXT, is_live BOOL, is_active BOOL, max_asset_exposure_pct NUMERIC,
                        budget_total_eur NUMERIC, budget_daily_limit_eur NUMERIC,
                        budget_min_order_eur NUMERIC, budget_max_order_eur NUMERIC);
                    INSERT INTO bot_configs VALUES (9,7,44,'manual',true,true,100,1000,100,1,100),
                        (10,7,NULL,'auto',true,true,100,1000,100,1,100);
                    ALTER TABLE bot_configs ADD COLUMN strategy_id INT;
                    UPDATE bot_configs SET strategy_id=id+100;
                    CREATE TABLE bot_decisions (id INT PRIMARY KEY,user_id INT,bot_id INT,
                        status TEXT,executed_by TEXT,updated_at TIMESTAMPTZ);
                    INSERT INTO bot_decisions VALUES (4,7,10,'planned',NULL,NOW()),(5,7,10,'planned',NULL,NOW());
                    CREATE TABLE bot_orders (id BIGSERIAL PRIMARY KEY,user_id INT,bot_id INT,
                        decision_id INT,symbol TEXT,market_id INT,side TEXT,order_type TEXT,
                        estimated_qty NUMERIC,estimated_price_eur NUMERIC,quote_amount_eur NUMERIC,
                        executed_qty NUMERIC,executed_price_eur NUMERIC,status TEXT,idempotency_key TEXT,
                        execution_environment TEXT,exchange_name TEXT,exchange_symbol TEXT,
                        exchange_order_id TEXT,exchange_client_order_id UUID,created_at TIMESTAMPTZ,updated_at TIMESTAMPTZ,
                        broker_connection_id BIGINT,broker_credential_version INT,broker_credential_id BIGINT,broker_region TEXT);
                    CREATE UNIQUE INDEX manual_key ON bot_orders(user_id,idempotency_key) WHERE idempotency_key IS NOT NULL;
                    CREATE TABLE live_manual_order_preflights (id UUID PRIMARY KEY,user_id INT,bot_id INT,
                        decision_id INT,idempotency_key TEXT,intent JSONB,context_hash CHAR(64),
                        exchange_key_hash CHAR(64),expires_at TIMESTAMPTZ,consumed_at TIMESTAMPTZ,consumed_order_id BIGINT,
                        broker_connection_id BIGINT,broker_credential_version INT,broker_credential_id BIGINT,broker_region TEXT);
                    CREATE TABLE bot_ledger (user_id INT,bot_id INT,symbol TEXT,qty_delta NUMERIC);
                    INSERT INTO bot_ledger VALUES(7,10,'BTC',1);
                    CREATE TABLE simulated_acceptances (route TEXT NOT NULL);
                """)
                if route == "auto":
                    cur.execute("""INSERT INTO bot_orders(user_id,bot_id,decision_id,symbol,side,status,execution_environment)
                        VALUES(7,10,4,'BTC','sell','ready','live')""")
        if route == "auto":
            from backend.engine.trading_bot_execution import BotSafetyBlock

            for side in ("buy", "sell"):
                with pytest.raises(BotSafetyBlock, match="Automatische Live-uitvoering"):
                    _auto(dsn, schema, side=side)
            with conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT status,exchange_order_id FROM bot_orders")
                    assert cur.fetchall() == [("ready", None)]
                    cur.execute("SELECT status,executed_by FROM bot_decisions ORDER BY id")
                    assert cur.fetchall() == [("planned", None), ("planned", None)]
                    cur.execute("SELECT count(*) FROM simulated_acceptances")
                    assert cur.fetchone() == (0,)
                    cur.execute("SELECT count(*) FROM bot_ledger")
                    assert cur.fetchone() == (1,)
            return
        child = multiprocessing.get_context("spawn").Process(target=_child, args=(dsn, schema, accepted, record_id))
        child.start()
        try:
            child.join(45)
            assert child.exitcode == -signal.SIGKILL, f"unexpected worker exit: {child.exitcode}"
        finally:
            if child.is_alive():
                child.kill()
                child.join(10)

        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id,status,exchange_order_id FROM bot_orders")
                order_id, status, exchange_id = cur.fetchone()
                assert (status, exchange_id) == ("sending", None)
                cur.execute("SELECT consumed_order_id,consumed_at IS NOT NULL FROM live_manual_order_preflights")
                assert cur.fetchone() == (order_id, True)

        replay = asyncio.run(_manual(dsn, schema, record_id))
        assert (replay["duplicate"], replay["order_id"], replay["status"]) == (True, order_id, "sending")
        with pytest.raises(RuntimeError, match="Another live exchange order is unresolved"):
            _auto(dsn, schema, competing=True)
        with pytest.raises(HTTPException) as blocked:
            asyncio.run(_manual(dsn, schema, uuid4(), competing=True))
        assert blocked.value.status_code == 409
        assert "live-order open" in blocked.value.detail
        with conn:
            with conn.cursor() as cur:
                cur.execute("SELECT route FROM simulated_acceptances")
                assert cur.fetchall() == ([(route,)] if accepted else [])
                cur.execute("SELECT id,status FROM bot_orders")
                assert cur.fetchall() == [(order_id, "sending")]
                cur.execute("SELECT count(*) FROM bot_ledger")
                assert cur.fetchone() == (1,)
    finally:
        with conn:
            with conn.cursor() as cur:
                cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        conn.close()
