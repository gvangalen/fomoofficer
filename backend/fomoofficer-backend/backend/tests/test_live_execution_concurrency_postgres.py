"""Disposable PostgreSQL races. The exchange transport is always synthetic."""

import asyncio
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
import os
from pathlib import Path
import threading
import time
from uuid import uuid4

import psycopg2
import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine

from backend.engine import trading_bot_execution as engine
from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.scripts import recover_uncertain_bot_order as recovery
from backend.services import bot_live_reconciliation as reconciliation


@pytest.fixture
def local_database():
    dsn = os.getenv("LOCAL_POSTGRES_TEST_DSN")
    if not dsn:
        pytest.skip("Disposable PostgreSQL DSN required")
    url = make_url(dsn)
    if url.drivername != "postgresql+asyncpg" or not str(url.database).startswith("fomo_security_"):
        pytest.fail("Only a disposable local security database is permitted")
    if url.host is not None:
        if url.host not in ("127.0.0.1", "::1", "localhost") or url.query:
            pytest.fail("Only local connections without overrides are permitted")
        host, port = url.host, url.port or 5432
    else:
        host = url.query.get("host")
        port = url.query.get("port", "5432")
        if (not isinstance(host, str) or not str(port).isdigit()
                or not {"host"} <= set(url.query) <= {"host", "port"}
                or Path(host).resolve().parent != Path("/tmp").resolve()
                or not Path(host).name.startswith("fomo-security-gate-pg.")):
            pytest.fail("Only the isolated security test socket is permitted")
    schema = "live_race_" + uuid4().hex

    def connect():
        conn = psycopg2.connect(dbname=url.database, user=url.username,
                                password=url.password, host=host, port=int(port),
                                connect_timeout=5)
        with conn.cursor() as cur:
            cur.execute(f"SET search_path TO {schema}")
            cur.execute("SET statement_timeout='10s'")
        conn.commit()
        return conn

    admin = connect()
    try:
        with admin.cursor() as cur:
            cur.execute(f"CREATE SCHEMA {schema}")
            cur.execute("""
                CREATE TABLE bot_orders (
                    id BIGINT PRIMARY KEY, user_id INT, bot_id INT, decision_id BIGINT,
                    execution_environment TEXT, status TEXT, symbol TEXT, side TEXT,
                    exchange_name TEXT, exchange_order_id TEXT, exchange_symbol TEXT,
                    estimated_qty NUMERIC, quantity NUMERIC, estimated_price_eur NUMERIC,
                    executed_qty NUMERIC, executed_price_eur NUMERIC, market_id BIGINT,
                    quote_amount_eur NUMERIC, exchange_client_order_id UUID,
                    broker_connection_id BIGINT, broker_credential_version INT,
                    broker_credential_id BIGINT, broker_region TEXT,
                    updated_at TIMESTAMPTZ DEFAULT NOW(), created_at TIMESTAMPTZ DEFAULT NOW()
                );
                CREATE TABLE bot_ledger (
                    id BIGSERIAL PRIMARY KEY, user_id INT, bot_id INT, decision_id BIGINT,
                    order_id BIGINT, entry_type TEXT, symbol TEXT, market_id BIGINT,
                    cash_delta_eur NUMERIC, qty_delta NUMERIC, price_eur NUMERIC, note TEXT,
                    meta JSONB, fill_sequence INT, valuation_version INT, ts TIMESTAMPTZ
                );
                CREATE UNIQUE INDEX unique_fill ON bot_ledger
                    (user_id,order_id,entry_type,fill_sequence)
                    WHERE entry_type='execute' AND order_id IS NOT NULL;
                CREATE TABLE bot_portfolios (
                    user_id INT, bot_id INT, symbol TEXT, cash_eur NUMERIC,
                    position_qty NUMERIC, invested_eur NUMERIC, avg_entry NUMERIC,
                    realized_pnl_eur NUMERIC, updated_at TIMESTAMPTZ, UNIQUE(bot_id,symbol)
                );
                CREATE TABLE bot_executions (
                    user_id INT, bot_order_id BIGINT, status TEXT, filled_qty NUMERIC,
                    avg_fill_price NUMERIC, created_at TIMESTAMPTZ,updated_at TIMESTAMPTZ,
                    UNIQUE(user_id,bot_order_id)
                );
                CREATE TABLE live_manual_order_preflights (
                    id UUID, user_id INT, bot_id INT, consumed_order_id BIGINT,
                    consumed_at TIMESTAMPTZ, exchange_key_hash TEXT
                );
                CREATE TABLE bot_order_recovery_events (
                    user_id INT, order_id BIGINT, action TEXT, exchange_order_id TEXT,
                    operator_id TEXT, evidence_reference TEXT
                );
            """)
        admin.commit()
        yield dsn, schema, connect
    finally:
        admin.rollback()
        with admin.cursor() as cur:
            cur.execute(f"DROP SCHEMA {schema} CASCADE")
        admin.commit()
        admin.close()


@pytest.mark.parametrize("bot_id,decision_id,status", [
    (9, None, "sending"), (9, None, "sent"), (9, None, "unknown_exchange_state"),
    (10, 4, "sending"), (9, 3, "sending"),
])
def test_auto_waits_for_manual_account_lock_and_refuses_unresolved(
        local_database, monkeypatch, bot_id, decision_id, status):
    dsn, schema, connect = local_database
    monkeypatch.setattr(engine, "_execute_on_exchange_sync",
                        lambda *args: pytest.fail("No exchange submission allowed"))
    entered = threading.Event()
    pids = []

    def auto():
        conn = connect()
        try:
            pids.append(conn.get_backend_pid())
            entered.set()
            with pytest.raises(RuntimeError, match="unresolved"):
                engine._auto_execute_decision(
                    conn=conn, user_id=7, bot_id=9, decision_id=3,
                    order={"symbol": "BTC", "side": "buy", "estimated_qty": 0.001,
                           "estimated_price": 50000}, is_live=True, mode="auto")
        finally:
            conn.rollback()
            conn.close()

    async def verify():
        db = create_async_engine(dsn)
        try:
            async with db.begin() as manual:
                await manual.execute(text(f"SET LOCAL search_path TO {schema}"))
                await BotRepository(manual).lock_live_account(7)
                await manual.execute(text("""
                    INSERT INTO bot_orders (id,user_id,bot_id,decision_id,execution_environment,status)
                    VALUES (1,7,:bot,:decision,'live',:status)
                """), {"bot": bot_id, "decision": decision_id, "status": status})
                task = asyncio.create_task(asyncio.to_thread(auto))
                assert await asyncio.to_thread(entered.wait, 5)
                observed = False
                for _ in range(100):
                    async with db.connect() as observer:
                        observed = bool((await observer.execute(text("""
                            SELECT EXISTS (SELECT 1 FROM pg_locks WHERE pid=:pid
                                           AND locktype='advisory' AND NOT granted)
                        """), {"pid": pids[0]})).scalar())
                    if observed:
                        break
                    await asyncio.sleep(.02)
                assert observed, "Automatic worker did not wait on manual lock"
                assert not task.done()
            await asyncio.wait_for(task, 10)
        finally:
            await db.dispose()

    asyncio.run(verify())


def test_auto_daily_budget_counts_same_bot_pending_manual_order(local_database, monkeypatch):
    from backend.services import bot_service
    _, _, connect = local_database
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO bot_orders (id,user_id,bot_id,decision_id,execution_environment,status,
                    symbol,side,quote_amount_eur)
                VALUES (1,7,9,NULL,'live','ready','BTC','buy',75),
                       (2,7,9,3,'live','ready','BTC','buy',30),
                       (3,8,9,NULL,'live','ready','BTC','buy',999)
            """)
        conn.commit()
        monkeypatch.setattr(bot_service, "LIVE_PORTFOLIO_DAILY_LIMIT_EUR", 100)
        with pytest.raises(RuntimeError, match="daily limit"):
            engine._validate_live_auto_order_risk(
                conn, 7, "BTC", 30, {"total": {"EUR": 1000}}, 100, 9, 3)
    finally:
        conn.rollback()
        conn.close()


def test_recovery_cannot_clear_sending_intent_while_submitter_is_paused(
        local_database, monkeypatch):
    """Safety contract: the submitter may be paused after commit but before I/O."""
    _, _, connect = local_database
    ready = threading.Event()
    release = threading.Event()
    simulated_submissions = []

    def paused_submitter():
        conn = connect()
        try:
            with conn.cursor() as cur:
                cur.execute("SELECT pg_advisory_xact_lock(%s,0)", (7,))
                cur.execute("""
                    INSERT INTO bot_orders (id,user_id,bot_id,execution_environment,status,
                        symbol,side,exchange_name,exchange_symbol,estimated_qty,estimated_price_eur)
                    VALUES (1,7,9,'live','sending','BTC','buy','bitvavo','BTC/EUR',.001,50000)
                """)
            conn.commit()
            ready.set()
            assert release.wait(5)
            simulated_submissions.append("original-intent")
        finally:
            conn.close()

    monkeypatch.setattr(recovery, "get_db_connection", connect)
    with ThreadPoolExecutor(max_workers=1) as pool:
        worker = pool.submit(paused_submitter)
        try:
            assert ready.wait(5)
            try:
                recovery.recover_order(
                    user_id=7, order_id=1, action="verified_no_order",
                    exchange_order_id=None, operator_id="synthetic-review",
                    evidence_reference="synthetic empty exchange snapshot",
                    confirmation="I VERIFIED NO EXCHANGE ORDER")
            except ValueError:
                pass  # A fail-closed recovery is permitted.
            conn = connect()
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT status FROM bot_orders WHERE id=1")
                    status = cur.fetchone()[0]
            finally:
                conn.close()
        finally:
            release.set()
            worker.result(timeout=10)
    assert simulated_submissions == ["original-intent"]
    assert status in ("sending", "unknown_exchange_state"), (
        "Recovery cleared a live intent although the paused submitter could still submit")


@pytest.mark.parametrize("exact", [False, True])
def test_concurrent_reconciliation_books_each_partial_and_terminal_fill_once(
        local_database, monkeypatch, exact):
    _, _, connect = local_database
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO bot_orders (id,user_id,bot_id,execution_environment,status,
                    symbol,side,exchange_name,exchange_order_id,exchange_symbol,
                    estimated_qty,estimated_price_eur,market_id)
                VALUES (1,7,9,'live','sent','BTC','buy','bitvavo','synthetic-1',
                        'BTC/EUR',.001,50000,%s)
            """, (123 if exact else None,))
        conn.commit()
        monkeypatch.setattr(reconciliation, "get_db_connection", connect)
        timestamp = int(time.time() * 1000)
        for status, filled in (("open", .0004), ("canceled", .0008)):
            barrier = threading.Barrier(2)
            fill_count = 1 if status == "open" else 2
            fee = Decimal(".04") * fill_count
            gross = Decimal(str(filled)) * 50000
            cash = -(gross + fee)

            def simulated_fetch(*_):
                barrier.wait(timeout=5)
                result = {"id": "synthetic-1", "symbol": "BTC/EUR", "side": "buy",
                        "amount": .001, "status": status, "filled": filled,
                        "average": 50000, "cost": filled * 50000}
                result["info"] = {
                    "filledAmount": str(filled), "filledAmountQuote": str(gross),
                    "feePaid": str(fee), "feeCurrency": "EUR",
                    "fills": [{"id": f"fill-{index}", "amount": ".0004",
                               "price": "50000", "fee": ".04", "feeCurrency": "EUR",
                               "settled": True, "timestamp": timestamp}
                              for index in range(fill_count)]
                }
                return result

            monkeypatch.setattr(reconciliation, "_fetch_exchange_order", simulated_fetch)
            with ThreadPoolExecutor(max_workers=2) as pool:
                jobs = [pool.submit(reconciliation.reconcile_live_orders, user_id=7, order_id=1)
                        for _ in range(2)]
                results = [job.result(timeout=15) for job in jobs]
            assert sum(r["processed"] for r in results) == 2
            assert sum(r["errors"] for r in results) == 0
            assert sum(r["settled"] for r in results) == (status == "canceled")
            with conn.cursor() as cur:
                cur.execute("SELECT status,executed_qty FROM bot_orders WHERE id=1")
                assert cur.fetchone() == ("sent" if status == "open" else "partial",
                                          Decimal(str(filled)))
                cur.execute("SELECT COUNT(*),SUM(qty_delta),SUM(cash_delta_eur) FROM bot_ledger")
                assert cur.fetchone() == (fill_count, Decimal(str(filled)), cash)
                cur.execute("SELECT SUM((meta->>'fee_eur')::numeric) FROM bot_ledger")
                assert cur.fetchone() == (fee,)
                cur.execute("SELECT position_qty,cash_eur FROM bot_portfolios WHERE bot_id=9")
                assert cur.fetchone() == (Decimal(str(filled)), cash)
            conn.commit()
        assert reconciliation.reconcile_live_orders(user_id=8, order_id=1)["processed"] == 0
        assert reconciliation.reconcile_live_orders(user_id=7, order_id=1)["processed"] == 0
    finally:
        conn.close()


def test_concurrent_legacy_reconciliation_missing_fee_preserves_sent(local_database, monkeypatch):
    _, _, connect = local_database
    conn = connect()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO bot_orders (id,user_id,bot_id,execution_environment,status,
                    symbol,side,exchange_name,exchange_order_id,exchange_symbol,
                    estimated_qty,estimated_price_eur)
                VALUES (1,7,9,'live','sent','BTC','buy','bitvavo','synthetic-1',
                        'BTC/EUR',.001,50000)
            """)
        conn.commit()
        barrier = threading.Barrier(2)

        def simulated_fetch(*_):
            barrier.wait(timeout=5)
            return {"id": "synthetic-1", "symbol": "BTC/EUR", "side": "buy",
                    "amount": .001, "status": "closed", "filled": .001,
                    "average": 50000, "cost": 50}

        monkeypatch.setattr(reconciliation, "get_db_connection", connect)
        monkeypatch.setattr(reconciliation, "_fetch_exchange_order", simulated_fetch)
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(reconciliation.reconcile_live_orders, user_id=7, order_id=1)
                    for _ in range(2)]
            assert [job.result(timeout=15) for job in jobs] == [
                {"processed": 1, "settled": 0, "errors": 1},
                {"processed": 1, "settled": 0, "errors": 1},
            ]
        with conn.cursor() as cur:
            cur.execute("SELECT status,executed_qty FROM bot_orders WHERE id=1")
            assert cur.fetchone() == ("sent", None)
            for table in ("bot_ledger", "bot_portfolios", "bot_executions"):
                cur.execute(f"SELECT COUNT(*) FROM {table}")
                assert cur.fetchone() == (0,)
    finally:
        conn.close()


@pytest.mark.parametrize("market_id", [None, 123])
def test_reconciliation_waits_for_account_admission_before_settlement(
        local_database, monkeypatch, market_id):
    _, _, connect = local_database
    admission = connect()
    observer = connect()
    worker_pids = []
    fetched = threading.Event()
    try:
        with admission.cursor() as cur:
            cur.execute("""
                INSERT INTO bot_orders (id,user_id,bot_id,execution_environment,status,
                    symbol,side,exchange_name,exchange_order_id,exchange_symbol,
                    estimated_qty,estimated_price_eur,market_id)
                VALUES (1,7,9,'live','sent','BTC','buy','bitvavo','synthetic-1',
                        'BTC/EUR',.001,50000,%s)
            """, (market_id,))
        admission.commit()

        def worker_connect():
            conn = connect()
            worker_pids.append(conn.get_backend_pid())
            return conn

        def simulated_fetch(*_):
            fetched.set()
            return {"id": "synthetic-1", "symbol": "BTC/EUR", "side": "buy",
                    "amount": .001, "status": "closed", "filled": .001,
                    "average": 50000, "cost": 50,
                    "info": {"filledAmount": ".001", "filledAmountQuote": "50",
                             "feePaid": ".1", "feeCurrency": "EUR",
                             "fills": [{"id": "fill-1", "amount": ".001", "price": "50000",
                                        "fee": ".1", "feeCurrency": "EUR", "settled": True,
                                        "timestamp": int(time.time() * 1000)}]}}

        monkeypatch.setattr(reconciliation, "get_db_connection", worker_connect)
        monkeypatch.setattr(reconciliation, "_fetch_exchange_order", simulated_fetch)
        with admission.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s, 0)", (7,))
            cur.execute("SELECT COALESCE(SUM(ABS(cash_delta_eur)),0) FROM bot_ledger")
            assert cur.fetchone() == (Decimal("0"),)
        with ThreadPoolExecutor(max_workers=1) as pool:
            job = pool.submit(reconciliation.reconcile_live_orders, user_id=7, order_id=1)
            try:
                assert fetched.wait(5), "Exchange read must happen before the account lock"
                deadline = time.monotonic() + 5
                waiting = False
                while time.monotonic() < deadline:
                    with observer.cursor() as cur:
                        cur.execute("""
                            SELECT EXISTS (SELECT 1 FROM pg_locks WHERE pid=%s
                                           AND locktype='advisory' AND NOT granted)
                        """, (worker_pids[0],))
                        waiting = cur.fetchone()[0]
                    observer.commit()
                    if waiting:
                        break
                    time.sleep(.02)
                assert waiting, "Reconciliation must wait on account admission lock"
                assert not job.done()
                with admission.cursor() as cur:
                    # The order still counts as pending after the settled-spend read.
                    # NOWAIT also establishes that reconciliation took no row lock first.
                    cur.execute("SELECT status,executed_qty FROM bot_orders WHERE id=1 FOR UPDATE NOWAIT")
                    assert cur.fetchone() == ("sent", None)
                    for table in ("bot_ledger", "bot_portfolios", "bot_executions"):
                        cur.execute(f"SELECT COUNT(*) FROM {table}")
                        assert cur.fetchone() == (0,)
            finally:
                admission.commit()
            assert job.result(timeout=10) == {"processed": 1, "settled": 1, "errors": 0}
        with observer.cursor() as cur:
            cur.execute("SELECT status,executed_qty FROM bot_orders WHERE id=1")
            assert cur.fetchone() == ("filled", Decimal(".001"))
            cur.execute("SELECT COUNT(*),SUM(cash_delta_eur),SUM(qty_delta) FROM bot_ledger")
            assert cur.fetchone() == (1, Decimal("-50.1"), Decimal(".001"))
    finally:
        admission.close()
        observer.close()
