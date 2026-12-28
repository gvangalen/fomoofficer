import asyncio
import json
import os
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.schemas.bot_schema import BotManualOrderSchema
from backend.services.bot_service import BotService
from backend.domain.broker_account_identity import BrokerAccountIdentity
from backend.services.broker_account_resolver import BrokerCredentialSnapshot


def _binding():
    return {"broker_connection_id": 21, "broker_credential_version": 1,
            "broker_credential_id": 55, "broker_region": "eu"}


class _MappingResult:
    def __init__(self, value):
        self.value = value

    def mappings(self):
        return self

    def first(self):
        return self.value


class _ContextSession:
    def __init__(self, value):
        self.value = value
        self.calls = []

    async def execute(self, query, params):
        self.calls.append((str(query), params))
        return _MappingResult(self.value)


def test_exact_live_context_hash_is_owner_bound_and_changes_with_any_parent():
    base = {
        "bot": {"id": 9, "user_id": 7, "budget_max_order_eur": 100},
        "strategy": {"id": 12, "user_id": 7, "entry": {"price": 50}},
        "setup": {"id": 13, "user_id": 7, "condition": "confirmed"},
        "market": {"id": 14, "quote_currency": "EUR", "is_active": True},
    }
    first_session = _ContextSession(base)
    first = asyncio.run(BotRepository(first_session).exact_live_order_context_hash(7, 9))
    sql, params = first_session.calls[0]
    assert params == {"user_id": 7, "bot_id": 9}
    assert "s.user_id=b.user_id" in sql and "st.user_id=b.user_id" in sql
    assert "s.market_id=b.market_id" in sql and "st.market_id=b.market_id" in sql
    assert len(first) == 64

    for changed in (
        {**base, "bot": {**base["bot"], "budget_max_order_eur": 101}},
        {**base, "strategy": {**base["strategy"], "entry": {"price": 51}}},
        {**base, "setup": {**base["setup"], "condition": "revised"}},
        {**base, "market": {**base["market"], "is_active": False}},
    ):
        assert asyncio.run(BotRepository(_ContextSession(changed)).exact_live_order_context_hash(7, 9)) != first


def test_exact_live_context_without_all_owner_bound_parents_fails_closed():
    with pytest.raises(LookupError, match="exact_live_order_context_missing"):
        asyncio.run(BotRepository(_ContextSession(None)).exact_live_order_context_hash(7, 9))


def test_exact_live_decision_snapshot_locks_owner_row_and_changes_with_content():
    # bot_decisions.decision_ts is TIMESTAMP WITHOUT TIME ZONE in production.
    timestamp = datetime(2026, 12, 10, 12)
    row = {"decision": {"id": 3, "user_id": 7, "bot_id": 9,
                        "amount_eur": 50}, "decision_ts": timestamp}
    session = _ContextSession(row)
    first, source_timestamp = asyncio.run(
        BotRepository(session).exact_live_decision_snapshot(7, 9, 3))
    sql, params = session.calls[0]
    assert params == {"user_id": 7, "bot_id": 9, "decision_id": 3}
    assert "FOR SHARE OF d" in sql
    assert "d.user_id=:user_id AND d.bot_id=:bot_id" in sql
    assert source_timestamp == timestamp.replace(tzinfo=timezone.utc).isoformat()
    changed = {**row, "decision": {**row["decision"], "amount_eur": 60}}
    second, _ = asyncio.run(BotRepository(_ContextSession(changed)).exact_live_decision_snapshot(7, 9, 3))
    assert first != second
    with pytest.raises(LookupError, match="exact_live_decision_missing"):
        asyncio.run(BotRepository(_ContextSession(None)).exact_live_decision_snapshot(7, 9, 3))


def test_live_decision_snapshot_rejects_rewritten_decision_before_order():
    service = BotService.__new__(BotService)
    class Repo:
        async def exact_live_decision_snapshot(self, user_id, bot_id, decision_id):
            assert (user_id, bot_id, decision_id) == (7, 9, 3)
            return "d" * 64, "2026-12-10T12:01:00+00:00"
    service.repository = Repo()
    context = {"decision_freshness": {
        "decision_id": 3, "source_timestamp": "2026-12-10T12:00:00+00:00",
    }}
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service._bind_exact_live_decision_snapshot(7, 9, context))
    assert exc.value.detail["code"] == "LIVE_ORDER_DECISION_CHANGED"
    assert "decision_snapshot_hash" not in context


def test_preflight_table_is_migrated_before_backend_start():
    root = Path(__file__).resolve().parents[4]
    migration_name = "2026_12_11_live_manual_order_preflight.py"
    migration = (root / "backend/fomoofficer-backend/backend/scripts/migrations" / migration_name).read_text()
    deploy = (root / "ops/deploy/deploy_env.sh").read_text()
    assert "CREATE TABLE IF NOT EXISTS live_manual_order_preflights" in migration
    assert "user_id INTEGER NOT NULL REFERENCES users(id)" in migration
    assert "expires_at TIMESTAMPTZ NOT NULL" in migration
    assert deploy.index(f"run_migration backend/scripts/migrations/{migration_name}") < deploy.index(
        "advance_deploy_step 'schema_health'"
    )


def test_client_order_identity_migrates_before_backend_start():
    root = Path(__file__).resolve().parents[4]
    migration_name = "2026_12_12_live_client_order_identity.py"
    migration = (root / "backend/fomoofficer-backend/backend/scripts/migrations" / migration_name).read_text()
    deploy = (root / "ops/deploy/deploy_env.sh").read_text()
    assert "exchange_client_order_id UUID" in migration
    assert "CREATE UNIQUE INDEX IF NOT EXISTS ux_bot_orders_exchange_client_order_id" in migration
    assert deploy.index("2026_12_11_live_manual_order_preflight.py") < deploy.index(migration_name)
    assert deploy.index(migration_name) < deploy.index("advance_deploy_step 'schema_health'")


def test_exact_live_claim_requires_one_matching_sending_order_and_consumes_once():
    class ClaimSession:
        def __init__(self):
            self.claims = []
            self.consumed = False

        async def execute(self, query, params):
            sql = str(query)
            self.claims.append((sql, params))
            expected = json.loads(params["expected_intent"])
            valid = (
                params["user_id"] == 7 and params["bot_id"] == 9
                and params["decision_id"] == 3 and params["order_id"] == 12
                and expected["exchange_pair"] == "BTC/EUR"
                and params["broker_name"] == expected["exchange"] == "bitvavo"
                and all(params[name] == expected[name] == value for name, value in _binding().items())
                and params["context_hash"] == "c" * 64
                and not self.consumed
            )
            if valid:
                self.consumed = True
            return SimpleNamespace(first=lambda: (params["record_id"],) if valid else None)

    session = ClaimSession()
    repository = BotRepository(session)
    fields = dict(
        record_id=str(uuid4()), user_id=7, bot_id=9, order_id=12,
        decision_id=3, idempotency_key="one-exact-order", context_hash="c" * 64,
        exchange_key_hash="k" * 64,
        expected_intent={"market_id": 44, "base": "BTC", "side": "buy", "exchange": "bitvavo", **_binding(),
                         "exchange_pair": "BTC/EUR", "quantity": "0.001", "price_eur": "50000"},
    )
    assert asyncio.run(repository.claim_exact_live_manual_order_preflight(**fields)) is True
    assert asyncio.run(repository.claim_exact_live_manual_order_preflight(**fields)) is False
    sql, params = session.claims[0]
    assert params["order_id"] == 12 and params["decision_id"] == 3
    for constraint in (
        "p.user_id=:user_id", "p.bot_id=:bot_id", "p.expires_at>NOW()",
        "p.consumed_at IS NULL", "p.context_hash=:context_hash",
        "p.exchange_key_hash=:exchange_key_hash", "p.intent @>",
        "o.status='sending'", "o.execution_environment='live'",
        "o.exchange_symbol=:exchange_pair", "o.market_id=:market_id",
        "o.exchange_name=:broker_name", "o.broker_connection_id=p.broker_connection_id",
        "o.broker_credential_version=p.broker_credential_version", "o.broker_credential_id=p.broker_credential_id",
        "o.broker_region=p.broker_region", "p.broker_connection_id=:broker_connection_id",
        "o.estimated_qty=", "o.estimated_price_eur=",
    ):
        assert constraint in sql


def test_exact_live_replay_requires_same_consumed_order_and_market():
    service = BotService(SimpleNamespace())
    payload = BotManualOrderSchema(
        bot_id=9, symbol="BTC", side="buy", quantity=0.001, price=50000,
        price_currency="EUR", idempotency_key="one-exact-order",
        live_preflight_record_id=uuid4(),
    )
    existing = {
        "id": 12, "bot_id": 9, "execution_environment": "live", "exchange_name": "bitvavo", **_binding(),
        "exchange_symbol": "BTC/EUR", "market_id": 44, "decision_id": 3,
        "exchange_client_order_id": str(payload.live_preflight_record_id),
        "symbol": "BTC", "side": "buy", "quantity": 0.001, "limit_price": 50000,
    }
    class Repo:
        order_id = 12
        async def exact_live_preflight_consumed_order(self, **kwargs):
            assert kwargs["record_id"] == str(payload.live_preflight_record_id)
            return self.order_id
    service.repository = Repo()
    context = {"exchange_pair": "BTC/EUR", "decision_freshness": {"decision_id": 3}, "broker_name": "bitvavo", **_binding()}
    asyncio.run(service._verify_exact_live_replay(7, {"market_id": 44, **_binding()}, payload, context, existing))
    for change in ({"exchange_symbol": "BTC/USDT"}, {"market_id": 45}, {"decision_id": 4},
                   {"broker_connection_id": 22}, {"broker_credential_id": 56}, {"broker_credential_version": 2},
                   {"broker_region": "global"}):
        with pytest.raises(HTTPException) as exc:
            asyncio.run(service._verify_exact_live_replay(
                7, {"market_id": 44, **_binding()}, payload, context, {**existing, **change},
            ))
        assert exc.value.status_code == 409
    service.repository.order_id = 13
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service._verify_exact_live_replay(7, {"market_id": 44, **_binding()}, payload, context, existing))
    assert exc.value.status_code == 409


def test_exact_live_retry_reads_bound_order_without_new_exchange_call(monkeypatch):
    monkeypatch.setattr(BotService, "_exact_live_manual_order_enabled", staticmethod(lambda *_: True))
    payload = BotManualOrderSchema(
        bot_id=9, symbol="BTC", side="buy", quantity=0.001, price=50000,
        price_currency="EUR", idempotency_key="one-exact-order",
        live_preflight_record_id=uuid4(),
    )
    class Repo:
        async def lock_live_account(self, user_id):
            assert user_id == 7
        async def lock_bot_config(self, user_id, bot_id):
            assert (user_id, bot_id) == (7, 9)
        async def lock_exact_live_order_parents(self, user_id, bot_id):
            assert (user_id, bot_id) == (7, 9)
        async def get_bot_config(self, user_id, bot_id):
            return {
                # History-bearing bots keep their account/environment. A pause
                # and inactive market must still allow an idempotent frozen read.
                "id": 9, "is_live": True, "is_active": False, "market_id": 44, **_binding(),
                "strategy_market_id": 44, "setup_market_id": 44,
                "market_asset_symbol": "BTC", "symbol": "BTC",
                "quote_currency": "EUR", "market_active": False,
            }
        async def get_manual_order_by_idempotency_key(self, user_id, key):
            assert (user_id, key) == (7, "one-exact-order")
            return {
                "id": 12, "bot_id": 9, "symbol": "BTC", "side": "buy",
                "quantity": 0.001, "limit_price": 50000, "quote_amount_eur": 50,
                "execution_environment": "live", "exchange_name": "bitvavo", **_binding(),
                "exchange_symbol": "BTC/EUR", "market_id": 44, "decision_id": 3,
                "exchange_client_order_id": str(payload.live_preflight_record_id),
                "status": "unknown_exchange_state",
            }
        async def exact_live_preflight_consumed_order(self, **kwargs):
            return 12
    service = BotService(SimpleNamespace())
    service.repository = Repo()
    async def no_exchange(*args, **kwargs):
        raise AssertionError("A retry must never contact Bitvavo")
    monkeypatch.setattr("backend.services.bot_service.ExchangeService.get_client", no_exchange)
    result = asyncio.run(service.create_manual_order(payload, user_id=7))
    assert result["duplicate"] is True
    assert result["order_id"] == 12
    assert result["status"] == "unknown_exchange_state"


@pytest.mark.parametrize("latest_id, expected_code", [
    (3, "LIVE_ORDER_PREFLIGHT_BINDING_MISMATCH"),
    (4, "LIVE_ORDER_DECISION_CHANGED"),
])
def test_failed_exact_live_claim_stops_before_commit_and_exchange(monkeypatch, latest_id, expected_code):
    monkeypatch.setattr(BotService, "_exact_live_manual_order_enabled", staticmethod(lambda *_: True))
    payload = BotManualOrderSchema(
        bot_id=9, symbol="BTC", side="buy", quantity=0.001, price=50000,
        price_currency="EUR", idempotency_key="one-exact-order",
        risk_acknowledged=True, live_preflight_record_id=uuid4(),
    )
    class Session:
        rollbacks=0
        async def rollback(self):
            self.rollbacks+=1
        async def commit(self):
            raise AssertionError("An unbound order must not commit")
    class Repo:
        created = False
        claimed = False
        async def lock_live_account(self, user_id):
            pass
        async def lock_bot_config(self, user_id, bot_id):
            pass
        async def lock_exact_live_order_parents(self, user_id, bot_id):
            pass
        async def get_bot_config(self, user_id, bot_id):
            return {
                "id": 9, "user_id": 7, "is_live": True, "is_active": True, "market_id": 44, **_binding(),
                "strategy_market_id": 44, "setup_market_id": 44,
                "market_asset_symbol": "BTC", "symbol": "BTC",
                "quote_currency": "EUR", "market_active": True,
                "setup_id": None,
            }
        async def get_manual_order_by_idempotency_key(self, user_id, key):
            return None
        async def get_unresolved_live_orders(self, user_id):
            return []
        async def get_bot_ledger_stats(self, user_id, bot_id, day):
            return {}
        async def create_manual_order(self, *args, **kwargs):
            self.created = True
            assert kwargs["decision_id"] == 3
            assert kwargs["exchange_symbol"] == "BTC/EUR"
            return 12, True
        async def exact_live_order_context_hash(self, user_id, bot_id):
            return "c" * 64
        async def exact_live_decision_snapshot(self, user_id, bot_id, decision_id):
            assert (user_id, bot_id, decision_id) == (7, 9, 3)
            return "d" * 64, "2026-12-10T12:00:00+00:00"
        async def claim_exact_live_manual_order_preflight(self, **kwargs):
            self.claimed = True
            assert self.created
            assert kwargs["order_id"] == 12
            assert kwargs["expected_intent"]["exchange_pair"] == "BTC/EUR"
            assert kwargs["expected_intent"]["decision_snapshot_hash"] == "d" * 64
            return False
    key = BrokerCredentialSnapshot(BrokerAccountIdentity(7, 21, 55, 1, "bitvavo", "eu"),
                                   "test", "test", None)
    async def resolve(_session, *, user_id, connection_id, credential_version, credential_id=None):
        assert (user_id, connection_id, credential_version, credential_id) == (7, 21, 1, None)
        return key
    monkeypatch.setattr("backend.services.broker_account_resolver.resolve_broker_credential", resolve)
    class Client:
        id = "bitvavo"
        async def close(self):
            pass
    async def get_client(*args):
        return Client()
    async def spot_market(*args):
        return "BTC/EUR"
    async def no_order(*args, **kwargs):
        raise AssertionError("An unbound order must not reach Bitvavo")
    monkeypatch.setattr("backend.services.bot_service.ExchangeService.get_client", get_client)
    monkeypatch.setattr("backend.services.bot_service.ExchangeService.require_exact_spot_order_market", spot_market)
    monkeypatch.setattr("backend.services.bot_service.ExchangeService.create_order", no_order)
    service = BotService(Session())
    service.repository = Repo()
    async def paper_match(*args):
        return {"allowed": True}
    async def indicator_gate(*args):
        return {"allowed": True}
    async def live_context(*args):
        return {
            "decision_freshness": {"decision_id": 3, "source_timestamp": "2026-12-10T12:00:00+00:00"}, "exchange_pair": "BTC/EUR",
            "exchange_key_id": 55, "exchange_key_hash": service._live_exchange_key_hash(key),
            **key.identity.persisted_binding(),
        }
    async def cash(*args):
        return 1000
    service._paper_manual_buy_match = paper_match
    service._live_missing_indicator_buy_ack = indicator_gate
    service.require_live_manual_order_preflight_context = live_context
    async def latest_decision(*args):
        return {"decision_id": latest_id, "source_timestamp": "2026-12-10T12:00:00+00:00"}
    service.require_fresh_live_decision_context = latest_decision
    service._actual_cash_for_order = cash
    service._validate_manual_order_budget_context = lambda *args: None
    with pytest.raises(HTTPException) as exc:
        asyncio.run(service.create_manual_order(payload, user_id=7))
    assert exc.value.detail["code"] == expected_code
    assert service.repository.created
    assert service.repository.claimed is (latest_id == 3)
    assert service.session.rollbacks == 1


def test_exact_live_claim_is_atomic_in_postgres_when_local_dsn_is_supplied():
    dsn = os.getenv("LOCAL_POSTGRES_TEST_DSN")
    if not dsn:
        pytest.skip("Set LOCAL_POSTGRES_TEST_DSN for local PostgreSQL transaction verification")
    from sqlalchemy.engine import make_url
    parsed = make_url(dsn)
    if (parsed.drivername != "postgresql+asyncpg"
            or parsed.host not in ("localhost", "127.0.0.1", "::1", None)
            or not str(parsed.database).startswith("fomo_security_")
            or (parsed.host is not None and parsed.query)
            or (parsed.host is None and (not {"host"} <= set(parsed.query) <= {"host", "port"}
                or not isinstance(parsed.query.get("host"), str)
                or not str(parsed.query.get("host", "")).startswith(("/tmp/fomo-security-gate-pg.", "/private/tmp/fomo-security-gate-pg."))
                or not str(parsed.query.get("port", "5432")).isdigit()))):
        pytest.fail("Use a disposable local fomo_security_ PostgreSQL database")

    async def verify():
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(dsn)
        schema = "preflight_security_" + uuid4().hex
        try:
            async with engine.begin() as connection:
                await connection.execute(text(f"CREATE SCHEMA {schema}"))
            async with engine.connect() as connection:
                async with connection.begin():
                    await connection.execute(text(f"SET LOCAL search_path TO {schema}"))
                    await connection.execute(text("""
                        CREATE TABLE live_manual_order_preflights (
                            id UUID PRIMARY KEY, user_id INTEGER, bot_id INTEGER,
                            decision_id BIGINT, idempotency_key TEXT, intent JSONB,
                            context_hash CHAR(64), exchange_key_hash CHAR(64),
                            expires_at TIMESTAMPTZ, consumed_at TIMESTAMPTZ,
                            consumed_order_id BIGINT, broker_connection_id BIGINT, broker_credential_version INTEGER,
                            broker_credential_id INTEGER, broker_region TEXT
                        )
                    """))
                    await connection.execute(text("""
                        CREATE TABLE bot_orders (
                            id BIGSERIAL PRIMARY KEY, user_id INTEGER, bot_id INTEGER,
                            decision_id BIGINT, idempotency_key TEXT,
                            execution_environment TEXT, status TEXT, exchange_name TEXT,
                            exchange_symbol TEXT, exchange_client_order_id UUID,
                            market_id BIGINT, symbol TEXT, side TEXT,
                            estimated_qty NUMERIC, estimated_price_eur NUMERIC,
                            order_type TEXT, quote_amount_eur NUMERIC,
                            executed_qty NUMERIC, executed_price_eur NUMERIC,
                            created_at TIMESTAMPTZ, updated_at TIMESTAMPTZ,
                            broker_connection_id BIGINT, broker_credential_version INTEGER,
                            broker_credential_id INTEGER, broker_region TEXT
                        )
                    """))
                    await connection.execute(text("""
                        CREATE UNIQUE INDEX manual_order_owner_key
                        ON bot_orders(user_id, idempotency_key)
                        WHERE idempotency_key IS NOT NULL
                    """))
                    await connection.execute(text("""
                        CREATE TABLE bot_configs (id INTEGER, user_id INTEGER, market_id BIGINT)
                    """))
                    await connection.execute(text("INSERT INTO bot_configs VALUES (9,7,44)"))
                    record_id = str(uuid4())
                    fields = dict(
                        record_id=record_id, user_id=7, bot_id=9, order_id=12,
                        decision_id=3, idempotency_key="one-exact-order",
                        context_hash="c" * 64, exchange_key_hash="k" * 64,
                        expected_intent={
                            "market_id": 44, "base": "BTC", "quote": "EUR",
                            "exchange": "bitvavo", "exchange_key_id": 55, **_binding(),
                            "exchange_pair": "BTC/EUR", "side": "buy",
                            "quantity": "0.001", "price_eur": "50000.01",
                            "risk_acknowledged": True,
                            "setup_block_acknowledged": False,
                            "missing_indicator_acknowledged": False,
                        },
                    )
                    await connection.execute(text("""
                        INSERT INTO live_manual_order_preflights
                            (id,user_id,bot_id,decision_id,idempotency_key,intent,
                             context_hash,exchange_key_hash,expires_at,broker_connection_id,broker_credential_version,broker_credential_id,broker_region)
                        VALUES (CAST(:id AS UUID),7,9,3,'one-exact-order',
                                CAST(:intent AS JSONB),:context_hash,:exchange_key_hash,
                                NOW()+INTERVAL '5 minutes',21,1,55,'eu')
                    """), {"id": record_id,
                            "intent": json.dumps(fields["expected_intent"]),
                            "context_hash": fields["context_hash"],
                            "exchange_key_hash": fields["exchange_key_hash"]})
                    repo = BotRepository(connection)
                    order_id, created = await repo.create_manual_order(
                        7, 9, "BTC", "buy", 0.001, 50000.01,
                        idempotency_key=fields["idempotency_key"], status="sending",
                        is_live=True, exchange_name="bitvavo", exchange_symbol="BTC/EUR",
                        decision_id=3, exchange_client_order_id=record_id, broker_binding=_binding(),
                    )
                    assert created
                    fields["order_id"] = order_id
                    stored = (await connection.execute(text("""
                        SELECT estimated_qty, estimated_price_eur FROM bot_orders WHERE id=:id
                    """), {"id": order_id})).one()
                    assert tuple(stored) == (Decimal("0.001"), Decimal("50000.01"))
                    for column, changed in (("estimated_qty", Decimal("0.001000000000000001")),
                                            ("estimated_price_eur", Decimal("50000.010000000001"))):
                        savepoint = await connection.begin_nested()
                        await connection.execute(text(f"UPDATE bot_orders SET {column}=:value WHERE id=:id"),
                                                 {"value": changed, "id": order_id})
                        assert not await repo.claim_exact_live_manual_order_preflight(**fields)
                        await savepoint.rollback()
                    assert not await repo.claim_exact_live_manual_order_preflight(
                        **{**fields, "context_hash": "wrong" * 12 + "xxxx"},
                    )
                    savepoint = await connection.begin_nested()
                    assert await repo.claim_exact_live_manual_order_preflight(**fields)
                    await savepoint.rollback()
                    assert not await repo.claim_exact_live_manual_order_preflight(
                        **{**fields, "user_id": 8},
                    )

            # Two independent transactions race on the same persisted record.
            # The losing transaction must not obtain permission to submit.
            ready = [asyncio.Event(), asyncio.Event()]
            release = asyncio.Event()

            async def claim(index):
                async with engine.begin() as connection:
                    await connection.execute(text(f"SET LOCAL search_path TO {schema}"))
                    ready[index].set()
                    await release.wait()
                    return await BotRepository(connection).claim_exact_live_manual_order_preflight(**fields)

            tasks = [asyncio.create_task(claim(index)) for index in range(2)]
            try:
                await asyncio.wait_for(asyncio.gather(*(event.wait() for event in ready)), 5)
                release.set()
                outcomes = await asyncio.wait_for(asyncio.gather(*tasks), 10)
            finally:
                release.set()
                for task in tasks:
                    if not task.done():
                        task.cancel()
                await asyncio.gather(*tasks, return_exceptions=True)
            assert sorted(outcomes) == [False, True]
            async with engine.begin() as connection:
                    await connection.execute(text(f"SET LOCAL search_path TO {schema}"))
                    assert not await BotRepository(connection).claim_exact_live_manual_order_preflight(**fields)
                    row = (await connection.execute(text("""
                        SELECT consumed_order_id FROM live_manual_order_preflights
                        WHERE id=CAST(:id AS UUID)
                    """), {"id": record_id})).first()
                    assert row[0] == order_id
        finally:
            async with engine.begin() as connection:
                await connection.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
            await engine.dispose()

    asyncio.run(verify())
