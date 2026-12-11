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
    class Repo:
        def __init__(self, _session): pass
        async def get_active_keys(self, user_id):
            assert user_id == 8
            return [SimpleNamespace(id=12, exchange_name="bitvavo", api_key="stored-key")]

    class Session:
        async def execute(self, query, parameters):
            sql = str(query)
            assert "user_id=:user_id AND connection_fingerprint=:connection_fingerprint" in sql
            assert parameters == {"user_id": 8, "connection_fingerprint": hashlib.sha256(b"bitvavo\0stored-key").hexdigest(), "bucket": "1h", "limit": 40}
            return self
        def fetchall(self):
            return [SimpleNamespace(_mapping={"ts": datetime.now(timezone.utc), "equity_eur": 10010})]

    monkeypatch.setattr(service, "ExchangeRepository", Repo)
    result = asyncio.run(service.read_history(Session(), 8, "1h", 40))
    assert result["status"] == "available" and len(result["points"]) == 1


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
