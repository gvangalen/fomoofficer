import asyncio
import hashlib
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from backend.services import live_portfolio_history_service as service


def account(**changes):
    now = datetime.now(timezone.utc)
    result = {
        "connection_id": 12, "connection_fingerprint": "a" * 64, "observed_at": now, "as_of": now,
        "balance_time_basis": "retrieval", "exchange_name": "bitvavo",
        "total_eur": 10.0, "cash_eur": 6.0,
        "positions": {"BTC": 0.25}, "prices_eur": {"BTC": 40000.0},
        "position_value_eur": 10000.0,
    }
    result.update(changes)
    return result


def test_live_point_counts_reserved_cash_once_and_never_invents_missing_prices():
    point = service.verified_point(account())
    assert point["equity_eur"] == 10010.0
    assert point["cash_total_eur"] == 10.0
    assert point["cash_free_eur"] == 6.0
    assert service.verified_point(account(position_value_eur=None)) is None
    assert service.verified_point(account(prices_eur={})) is None
    assert service.verified_point(account(position_value_eur=9999.0)) is None
    assert service.verified_point(account(as_of=datetime.now(timezone.utc) - timedelta(minutes=6))) is None


def test_live_history_reads_only_current_owners_connection(monkeypatch):
    from backend.domain.broker_account_identity import BrokerAccountIdentity
    from backend.services.broker_account_resolver import BrokerCredentialSnapshot
    from backend.services.live_portfolio_allocation_service import account_epoch_fingerprint
    credential = BrokerCredentialSnapshot(BrokerAccountIdentity(8, 12, 45, 2, "bitvavo", "eu"),
                                           "synthetic-history-key", "synthetic-history-secret")
    resolves = []
    async def resolve(session, *, user_id, connection_id, credential_version, credential_id=None):
        assert (user_id, connection_id, credential_version) == (8, 12, 2)
        assert credential_id in (None, 45)
        resolves.append(credential_id)
        return credential
    class Session:
        async def execute(self, query, parameters):
            sql = str(query)
            assert "user_id=:user_id AND connection_id=:connection_id" in sql
            assert "connection_fingerprint=:fingerprint" in sql
            assert parameters == {"user_id": 8, "connection_id": 12,
                "fingerprint": account_epoch_fingerprint(credential, credential.identity),
                "bucket": "1h", "limit": 40}
            return self
        def fetchall(self):
            now = datetime.now(timezone.utc)
            return [SimpleNamespace(_mapping={"ts": now, "equity_eur": 10010,
                "cash_eur": 10, "position_value_eur": 10000,
                "source_min_at": now, "bucket_ts": now.replace(minute=0, second=0, microsecond=0)})]
    monkeypatch.setattr("backend.services.broker_account_resolver.resolve_broker_credential", resolve)
    result = asyncio.run(service.read_broker_history(Session(), user_id=8,
        connection_id=12, credential_version=2, bucket="1h", limit=40))
    assert result["status"] == "available" and len(result["points"]) == 1
    assert resolves == [None, 45]
    assert result["points"][0]["equity_eur"] == 10010
    assert result["broker_connection_id"] == 12 and result["broker_credential_version"] == 2


def test_snapshot_worker_reports_live_failure_without_losing_paper_result(monkeypatch):
    from backend.celery_task import portfolio_snapshot_task

    monkeypatch.setattr(portfolio_snapshot_task, "snapshot_all_for_user", lambda *_args, **_kwargs: None)

    def fail(coroutine):
        coroutine.close()
        raise RuntimeError("broker failed")

    monkeypatch.setattr("backend.infrastructure.database.run_celery_coroutine", fail)
    result = portfolio_snapshot_task.run_portfolio_snapshot(17)
    assert result["status"] == "partial"
    assert result["live_error"] == "capture_failed"
    assert "broker failed" not in str(result)
