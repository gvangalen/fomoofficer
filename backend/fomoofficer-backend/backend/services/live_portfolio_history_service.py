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


async def store_verified_account(session,user_id: int,account: dict | None,*,commit=True) -> bool:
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
    if commit:await session.commit()
    return True


async def capture_if_due(session, user_id: int) -> bool:
    """Read accounts independently, then publish under owner0 → capture41 locks."""
    from backend.services.multi_broker_portfolio_service import read_multi_broker_portfolio
    from backend.services.broker_account_resolver import resolve_broker_credential
    from backend.domain.broker_account_identity import BrokerIdentityError
    context=await read_multi_broker_portfolio(session,user_id=user_id,include_context=True)
    raw_accounts=context.get("_raw_accounts",{})
    if not raw_accounts:
        await session.rollback();return False
    await session.execute(text("SELECT pg_advisory_xact_lock(:user_id,0)"),{"user_id":user_id})
    locked=await session.execute(text("SELECT pg_try_advisory_xact_lock(:user_id,41)"),{"user_id":user_id})
    if not locked.scalar():
        await session.rollback();return False
    stored=False
    try:
        for connection_id,account in raw_accounts.items():
            if verified_point(account) is None:continue
            await resolve_broker_credential(session,user_id=user_id,connection_id=connection_id,
                credential_version=account["broker_credential_version"])
            existing=await session.execute(text("""SELECT 1 FROM live_portfolio_value_snapshots
                WHERE user_id=:user_id AND connection_id=:connection_id
                  AND connection_fingerprint=:fingerprint AND bucket_ts=date_trunc('hour',NOW())"""),
                {"user_id":user_id,"connection_id":connection_id,"fingerprint":account["connection_fingerprint"]})
            if existing.first():continue
            stored=await store_verified_account(session,user_id,account,commit=False) or stored
    except BrokerIdentityError:
        await session.rollback();return False
    if stored:await session.commit()
    else:await session.rollback()
    return stored


async def read_history(session, user_id: int, bucket: str, limit: int) -> dict:
    return await read_combined_history(session,user_id=user_id,bucket=bucket,limit=limit)


def _fingerprint(key) -> str:
    return hashlib.sha256(f"{key.exchange_name}\0{key.api_key}".encode()).hexdigest()


async def read_broker_history(session,*,user_id,connection_id,credential_version,bucket="1h",limit=500):
    from backend.services.broker_account_resolver import resolve_broker_credential
    from backend.services.live_portfolio_allocation_service import account_epoch_fingerprint
    if bucket not in {"1h","1d"} or type(limit) is not int or not 1<=limit<=1000:
        raise ValueError("unsupported_history_window")
    credential=await resolve_broker_credential(session,user_id=user_id,
        connection_id=connection_id,credential_version=credential_version)
    fingerprint=account_epoch_fingerprint(credential,credential.identity)
    result=await session.execute(text("""
        SELECT ts,equity_eur,cash_eur,position_value_eur,source_min_at,period AS bucket_ts
        FROM (
          SELECT DISTINCT ON (period) captured_at AS ts,equity_eur,
                 cash_total_eur AS cash_eur,position_value_eur,source_as_of AS source_min_at,period
          FROM (
            SELECT *,CASE WHEN :bucket='1d' THEN date_trunc('day',bucket_ts)
                          ELSE bucket_ts END AS period
            FROM live_portfolio_value_snapshots
            WHERE user_id=:user_id AND connection_id=:connection_id
              AND connection_fingerprint=:fingerprint
          ) snapshots
          ORDER BY period DESC,captured_at DESC LIMIT :limit
        ) recent ORDER BY ts ASC
    """),{"user_id":user_id,"connection_id":connection_id,"fingerprint":fingerprint,"bucket":bucket,"limit":limit})
    points=[];invalid=False
    for row in result.fetchall():
        point=dict(row._mapping)
        moments=[point[name] for name in ("ts","source_min_at","bucket_ts")]
        if any(not isinstance(value,datetime) or value.tzinfo is None for value in moments):
            invalid=True;continue
        age=(point["ts"]-point["source_min_at"]).total_seconds()
        values={name:float(point[name]) for name in ("equity_eur","cash_eur","position_value_eur")}
        if (not -60<=age<=300 or any(not math.isfinite(value) or value<0 for value in values.values())
                or abs(values["equity_eur"]-values["cash_eur"]-values["position_value_eur"])>0.01):
            invalid=True;continue
        points.append({**point,**values})
    current=await resolve_broker_credential(session,user_id=user_id,connection_id=connection_id,
        credential_version=credential_version,credential_id=credential.identity.credential_id)
    if current.identity!=credential.identity:
        from backend.domain.broker_account_identity import BrokerIdentityError
        raise BrokerIdentityError("broker_binding_changed")
    return {**credential.identity.public_binding(),"environment":"live","currency":"EUR",
            "points":points,"status":"incomplete_history" if invalid else "available" if points else "no_verified_history","valuation_version":3}


async def read_combined_history(session,*,user_id,bucket="1h",limit=500):
    from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
    from backend.domain.broker_account_identity import BrokerIdentityError
    accounts=await BrokerAccountRepository(session).list_accounts(user_id)
    members=[a for a in accounts if a["status"]!="disabled"]
    empty={"environment":"live","currency":"EUR","points":[],"status":"incomplete_history","valuation_version":3,"membership_basis":"current_accounts",
        "broker_accounts":[{"broker_connection_id":a["broker_connection_id"],"broker_credential_version":a["broker_credential_version"],
                            "broker_name":a["broker_name"],"broker_region":a["broker_region"]} for a in members]}
    if not members or len(members)>2:return empty
    histories=[];complete=True
    for account in members:
        if account["status"]!="active" or account["broker_credential_version"] is None:return empty
        try:
            history=await read_broker_history(session,user_id=user_id,
                connection_id=account["broker_connection_id"],credential_version=account["broker_credential_version"],
                bucket=bucket,limit=limit)
        except BrokerIdentityError:return empty
        complete=complete and history["status"]=="available"
        histories.append({p["bucket_ts"]:p for p in history["points"]})
    current=await BrokerAccountRepository(session).list_accounts(user_id)
    identity=lambda rows:{(a["broker_connection_id"],a["broker_credential_version"],a["status"])
                          for a in rows if a["status"]!="disabled"}
    if identity(current)!=identity(accounts):return empty
    common=set.intersection(*(set(history) for history in histories))
    points=[]
    for period in sorted(common):
        selected=[history[period] for history in histories]
        latest=max(p["ts"] for p in selected)
        earliest_source=min(p["source_min_at"] for p in selected)
        if not -60<=(latest-earliest_source).total_seconds()<=300:
            continue
        point={"ts":latest,"bucket_ts":period,"source_min_at":earliest_source}
        for name in ("equity_eur","cash_eur","position_value_eur"):
            value=sum(float(p[name]) for p in selected)
            if not math.isfinite(value) or value<0:return empty
            point[name]=value
        points.append(point)
    return {**empty,"points":points,"status":"available" if points and complete else "incomplete_history"}
