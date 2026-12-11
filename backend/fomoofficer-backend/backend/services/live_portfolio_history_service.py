"""Complete broker-account readings for the Live value chart."""

from __future__ import annotations

import hashlib
import math
from datetime import datetime, timezone

from sqlalchemy import text

from backend.infrastructure.repositories.exchange_repository import ExchangeRepository
from backend.services.live_portfolio_allocation_service import read_live_account


def verified_point(account: dict | None) -> dict | None:
    """Never turn missing quotes or a partial broker balance into a chart point."""
    if not account or not isinstance(account.get("connection_id"), int) or not isinstance(account.get("connection_fingerprint"), str) or len(account["connection_fingerprint"]) != 64:
        return None
    captured_at = account.get("observed_at")
    source_as_of = account.get("as_of")
    if not isinstance(captured_at, datetime) or captured_at.tzinfo is None:
        return None
    if not isinstance(source_as_of, datetime) or source_as_of.tzinfo is None:
        return None
    age = (captured_at - source_as_of).total_seconds()
    if not math.isfinite(age) or age < -60 or age > 300:
        return None
    positions = account.get("positions")
    prices = account.get("prices_eur")
    if not isinstance(positions, dict) or not isinstance(prices, dict) or set(positions) != set(prices):
        return None
    if len(positions) > 40 or account.get("balance_time_basis") not in ("provider", "retrieval"):
        return None
    try:
        cash_total = float(account["total_eur"])
        cash_free = float(account["cash_eur"])
        position_value = float(account["position_value_eur"])
        if not all(math.isfinite(value) and value >= 0 for value in (cash_total, cash_free, position_value)):
            return None
        if cash_free > cash_total + 0.005:
            return None
        if any(not math.isfinite(float(qty)) or float(qty) <= 0 or
               not math.isfinite(float(prices[asset])) or float(prices[asset]) <= 0
               for asset, qty in positions.items()):
            return None
        expected = sum(float(qty) * float(prices[asset]) for asset, qty in positions.items())
        if abs(position_value - expected) > max(0.01, expected * 1e-8):
            return None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return {
        "connection_id": account["connection_id"],
        "connection_fingerprint": account["connection_fingerprint"],
        "bucket_ts": captured_at.astimezone(timezone.utc).replace(minute=0, second=0, microsecond=0),
        "captured_at": captured_at,
        "source_as_of": source_as_of,
        "balance_time_basis": account["balance_time_basis"],
        "exchange_name": account["exchange_name"],
        "equity_eur": cash_total + position_value,
        "cash_total_eur": cash_total,
        "cash_free_eur": cash_free,
        "position_value_eur": position_value,
        "asset_count": len(positions),
    }


async def store_verified_account(session, user_id: int, account: dict | None) -> bool:
    point = verified_point(account)
    if point is None:
        return False
    await session.execute(text("""
        INSERT INTO live_portfolio_value_snapshots
          (user_id, connection_id, connection_fingerprint, bucket_ts, captured_at, source_as_of,
           balance_time_basis, exchange_name, equity_eur, cash_total_eur,
           cash_free_eur, position_value_eur, asset_count)
        VALUES (:user_id, :connection_id, :connection_fingerprint, :bucket_ts, :captured_at, :source_as_of,
                :balance_time_basis, :exchange_name, :equity_eur, :cash_total_eur,
                :cash_free_eur, :position_value_eur, :asset_count)
        ON CONFLICT (user_id, connection_fingerprint, bucket_ts) DO UPDATE SET
          captured_at=EXCLUDED.captured_at,
          source_as_of=EXCLUDED.source_as_of,
          balance_time_basis=EXCLUDED.balance_time_basis,
          equity_eur=EXCLUDED.equity_eur,
          cash_total_eur=EXCLUDED.cash_total_eur,
          cash_free_eur=EXCLUDED.cash_free_eur,
          position_value_eur=EXCLUDED.position_value_eur,
          asset_count=EXCLUDED.asset_count
        WHERE live_portfolio_value_snapshots.captured_at < EXCLUDED.captured_at
    """), {"user_id": user_id, **point})
    await session.commit()
    return True


async def capture_if_due(session, user_id: int) -> bool:
    """Hourly worker path, serialized per owner across worker processes."""
    keys = await ExchangeRepository(session).get_active_keys(user_id)
    if len(keys) != 1:
        return False
    locked = await session.execute(text("SELECT pg_try_advisory_xact_lock(:user_id, 41)"), {"user_id": user_id})
    if not locked.scalar():
        await session.rollback()
        return False
    existing = await session.execute(text("""
        SELECT 1 FROM live_portfolio_value_snapshots
        WHERE user_id=:user_id AND connection_fingerprint=:connection_fingerprint
          AND bucket_ts=date_trunc('hour', NOW())
    """), {"user_id": user_id, "connection_fingerprint": _fingerprint(keys[0])})
    if existing.first():
        await session.rollback()
        return False
    account = await read_live_account(session, user_id)
    if not await store_verified_account(session, user_id, account):
        await session.rollback()
        return False
    return True


async def read_history(session, user_id: int, bucket: str, limit: int) -> dict:
    keys = await ExchangeRepository(session).get_active_keys(user_id)
    if len(keys) != 1:
        return {"environment": "live", "currency": "EUR", "points": [],
                "status": "no_verified_history", "valuation_version": 3}
    result = await session.execute(text("""
        SELECT ts, equity_eur, cash_eur, position_value_eur, source_min_at
        FROM (
            SELECT DISTINCT ON (period) captured_at AS ts, equity_eur,
                   cash_total_eur AS cash_eur, position_value_eur,
                   source_as_of AS source_min_at, period
            FROM (
                SELECT *, CASE WHEN :bucket='1d' THEN date_trunc('day', bucket_ts)
                               ELSE bucket_ts END AS period
                FROM live_portfolio_value_snapshots
                WHERE user_id=:user_id AND connection_fingerprint=:connection_fingerprint
            ) snapshots
            ORDER BY period DESC, captured_at DESC
            LIMIT :limit
        ) recent ORDER BY ts ASC
    """), {"user_id": user_id, "connection_fingerprint": _fingerprint(keys[0]), "bucket": bucket, "limit": limit})
    points = [dict(row._mapping) for row in result.fetchall()]
    return {"environment": "live", "currency": "EUR", "points": points,
            "status": "available" if points else "no_verified_history", "valuation_version": 3}


def _fingerprint(key) -> str:
    return hashlib.sha256(f"{key.exchange_name}\0{key.api_key}".encode()).hexdigest()
