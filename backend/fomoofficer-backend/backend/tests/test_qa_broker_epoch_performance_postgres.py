"""Independent local PostgreSQL account-epoch regression; no provider network."""
import asyncio
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
from backend.services import broker_account_performance_service as performance
from backend.services import live_portfolio_allocation_service as valuation
from backend.services.broker_account_resolver import BrokerCredentialSnapshot
from backend.services.live_portfolio_history_service import store_verified_account
from backend.services.multi_broker_portfolio_service import read_broker_account
from backend.tests.test_broker_account_identity_postgres import lab


def test_v2_real_bound_valuation_initializes_result_without_overwriting_v1_or_other_account(lab, monkeypatch):
    _, schema, dsn, _ = lab
    end = datetime.now(timezone.utc) - timedelta(seconds=120)
    start = end - timedelta(days=2)
    phase = {"at": start, "cash": 900}
    history_calls = []

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return phase["at"] if tz else phase["at"].replace(tzinfo=None)

    class ReadOnlyBroker:
        has = {}

        async def fetch_balance(self):
            return {"total": {"EUR": phase["cash"]}, "free": {"EUR": phase["cash"]},
                    "timestamp": int(phase["at"].timestamp() * 1000)}

        async def request(self, path, api, method, params):
            assert api == ["private"] and method == "GET"
            history_calls.append(path)
            if path == "stakingBalance":
                return []
            assert path == "account/history" and params["page"] == 1
            return {"currentPage": 1, "totalPages": 1, "items": [
                {"transactionId": "qa-bank-in", "executedAt": (start + timedelta(hours=2)).isoformat(),
                 "type": "deposit", "receivedCurrency": "EUR", "receivedAmount": "500",
                 "feesCurrency": "EUR", "feesAmount": "0"},
                {"transactionId": "qa-bank-out", "executedAt": (start + timedelta(hours=3)).isoformat(),
                 "type": "withdrawal", "sentCurrency": "EUR", "sentAmount": "100",
                 "feesCurrency": "EUR", "feesAmount": "0"},
            ]}

        async def close(self):
            pass

    async def open_bound(snapshot):
        assert snapshot.identity.user_id == 11
        assert snapshot.identity.connection_id == 1
        return ReadOnlyBroker()

    async def open_history(*args):
        return ReadOnlyBroker()

    monkeypatch.setattr(valuation, "datetime", Clock)
    monkeypatch.setattr(valuation, "_read_limiter", type(valuation._read_limiter)(requests_limit=4, window_seconds=60))
    monkeypatch.setattr(BrokerCredentialSnapshot, "open_client", open_bound)
    monkeypatch.setattr(performance.ExchangeService, "get_client", open_history)
    valuation._account_cache.clear()

    async def run():
        engine = create_async_engine(dsn.replace("postgresql://", "postgresql+asyncpg://"),
            connect_args={"server_settings": {"search_path": schema}})
        try:
            async with async_sessionmaker(engine, expire_on_commit=False)() as session:
                key_v1 = await performance._key(session, 11, 1, 1)
                _, first_opening = await read_broker_account(session, user_id=11, connection_id=1, credential_version=1)
                assert await store_verified_account(session, 11, first_opening)
                old_state = {"start_at": (start - timedelta(days=1)).isoformat(), "end_at": start.isoformat(),
                    "opening_equity_eur": "1000", "closing_equity_eur": "1200", "deposits_eur": "100",
                    "withdrawals_eur": "20", "fees": {}, "fees_complete": True, "complete": True,
                    "completed_at": datetime.now(timezone.utc).isoformat(), "reason": None, "count": 2,
                    "account_binding": performance.fingerprint(key_v1), "exchange_name": "bitvavo"}
                await performance._save(session, 11, key_v1, old_state)

                other = await BrokerAccountRepository(session).create(user_id=11, broker_name="bybit", region="eu",
                    display_label="Synthetic EU account", api_key="synthetic-other-key", api_secret="synthetic-other-secret")
                await session.commit()
                other_key = await performance._key(session, 11, other["broker_connection_id"], 1)
                other_state = {"complete": False, "reason": "history_unavailable"}
                await performance._save(session, 11, other_key, other_state)

                await session.execute(text("UPDATE exchange_keys SET is_active=FALSE,revoked_at=NOW() WHERE user_id=11 AND id=1"))
                # Reuse the encrypted key field deliberately: only the immutable epoch changes.
                await session.execute(text("""INSERT INTO exchange_keys(user_id,exchange_name,api_key,api_secret,
                    is_active,broker_connection_id,credential_version)
                    SELECT user_id,exchange_name,api_key,'synthetic-rotated-secret',TRUE,broker_connection_id,2
                    FROM exchange_keys WHERE user_id=11 AND id=1"""))
                await session.commit()
                key_v2 = await performance._key(session, 11, 1, 2)
                assert key_v2.credential_id != key_v1.credential_id
                phase["cash"] = 1000
                _, second_opening = await read_broker_account(session, user_id=11, connection_id=1, credential_version=2)
                assert await store_verified_account(session, 11, second_opening)
                valuation._account_cache.clear()
                phase.update(at=end, cash=1600)
                result = await performance.sync_performance(session, 11, connection_id=1, credential_version=2)
                assert result["status"] == "ready", result
                assert result["coverage_complete"] is True and result["result_eur"] == 200
                assert result["opening_equity_eur"] == 1000  # Never borrows the v1 opening of900.
                assert result["closing_equity_eur"] == 1600
                assert result["deposits_eur"] == 500 and result["withdrawals_eur"] == 100
                assert result["start_at"] == start.isoformat() and result["end_at"] == end.isoformat()
                reread = await performance.read_performance(session, 11, connection_id=1, credential_version=2)
                assert reread == result
                foreign = await performance.read_performance(session, 12, connection_id=1, credential_version=2)
                assert foreign["result_eur"] is None
                rows = (await session.execute(text("SELECT connection_id,connection_fingerprint,state_json FROM broker_account_performance_cache WHERE user_id=11"))).all()
                assert len(rows) == 3
                states = {(row[0], row[1]): row[2] for row in rows}
                assert states[(1, performance.fingerprint(key_v1))] == old_state
                assert states[(other["broker_connection_id"], performance.fingerprint(other_key))] == other_state
                assert Decimal(states[(1, performance.fingerprint(key_v2))]["opening_equity_eur"]) == Decimal("1000")
                assert performance.fingerprint(key_v1) != performance.fingerprint(key_v2)
                assert history_calls == ["account/history", "stakingBalance"]
        finally:
            await engine.dispose()
            valuation._account_cache.clear()

    asyncio.run(run())
