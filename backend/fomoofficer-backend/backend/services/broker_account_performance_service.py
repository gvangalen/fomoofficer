"""Owner-bound, read-only broker performance over a verified valuation period.

This never reinterprets bot ledgers or supplies FINN evidence. Account equity
already includes manual fills and fees: subtract only external capital flows.
Unsupported transfer valuation remains unknown, never zero or current FX.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from dataclasses import dataclass, field

from sqlalchemy import text

from backend.services.exchange_service import ExchangeService
from backend.services.live_portfolio_history_service import verified_point, store_verified_account

PAGE_SIZE = 100
PAGES_PER_SYNC = 5
MAX_TRANSACTIONS = 20_000
REFRESH_SECONDS = 300
BOUNDARY_SECONDS = 60
IDENTIFIER = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
CURRENCY = re.compile(r"^[A-Z0-9]{2,20}$")
INTERNAL_TYPES = frozenset({"buy", "sell", "convert_buy", "convert_sell", "staking",
                            "affiliate", "distribution", "rebate"})
REASONS = frozenset({"history_unavailable", "history_invalid", "history_limit",
                     "transfer_valuation_missing", "transfer_fee_basis_unknown",
                     "unsupported_movement", "account_changed", "valuation_unavailable",
                     "opening_unavailable", "unsupported_exchange", "busy", "boundary_uncertain", "staking_scope_unverified", "balance_changed"})


@dataclass(frozen=True)
class KeySnapshot:
    id: int
    exchange_name: str
    api_key: str = field(repr=False)
    api_secret: str = field(repr=False)
    api_passphrase: str | None = field(repr=False)
    credential_id: int
    credential_version: int
    region: str


def number(value) -> Decimal:
    if value is None or isinstance(value, bool):
        raise ValueError("history_invalid")
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("history_invalid") from None
    if not result.is_finite() or result < 0 or result > Decimal("1e24"):
        raise ValueError("history_invalid")
    return result


def timestamp(value) -> datetime:
    try:
        result = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if result.tzinfo is None:
            raise ValueError()
        return result.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        raise ValueError("history_invalid") from None


def initial_state(opening: dict, closing: dict) -> dict:
    start, end = timestamp(opening["captured_at"]), timestamp(closing["captured_at"])
    if end <= start:
        raise ValueError("opening_unavailable")
    return {"start_at": start.isoformat(), "end_at": end.isoformat(),
            "opening_equity_eur": str(number(opening["equity_eur"])),
            "closing_equity_eur": str(number(closing["equity_eur"])),
            "closing_cash_eur": str(number(closing["cash_total_eur"])),
            "closing_positions": closing["positions"],
            "deposits_eur": "0", "withdrawals_eur": "0", "fees": {}, "fees_complete": True,
            "page": 1, "total_pages": None, "count": 0, "seen": [], "reason": None,
            "start_guard_at": (timestamp(opening["source_as_of"]) - timedelta(seconds=BOUNDARY_SECONDS)).isoformat(),
            "end_guard_at": (timestamp(closing["source_as_of"]) - timedelta(seconds=BOUNDARY_SECONDS)).isoformat()}


def consume_page(state: dict, response: dict) -> dict:
    """Pure Decimal projection; a bad/overlapping page never advances state."""
    next_state = json.loads(json.dumps(state))
    rows = response.get("items") if isinstance(response, dict) else None
    page = response.get("currentPage") if isinstance(response, dict) else None
    total = response.get("totalPages") if isinstance(response, dict) else None
    if (type(page) is not int or type(total) is not int or page != state["page"]
            or total < 0
            or (total and page > total) or not isinstance(rows, list) or len(rows) > PAGE_SIZE
            or (total == 0 and (page != 1 or rows))
            or (state["total_pages"] is not None and total != state["total_pages"])):
        raise ValueError("history_invalid")
    if total > MAX_TRANSACTIONS // PAGE_SIZE:
        raise ValueError("history_limit")
    if total > 1 and page == total and not rows:
        raise ValueError("history_invalid")
    if total > page and len(rows) != PAGE_SIZE:
        raise ValueError("history_invalid")
    next_state["total_pages"] = total
    seen = set(state["seen"])
    start, end = timestamp(state["start_at"]), timestamp(state["end_at"])
    deposits, withdrawals = number(state["deposits_eur"]), number(state["withdrawals_eur"])
    fees = {key: Decimal(value) for key, value in state["fees"].items()}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("transactionId"), str) or not IDENTIFIER.fullmatch(row["transactionId"]):
            raise ValueError("history_invalid")
        digest = hashlib.sha256(row["transactionId"].encode()).hexdigest()
        if digest in seen:
            raise ValueError("history_invalid")
        seen.add(digest)
        at = timestamp(row.get("executedAt"))
        if not timestamp(state["start_guard_at"]) <= at <= end + timedelta(seconds=BOUNDARY_SECONDS):
            raise ValueError("history_invalid")
        if at <= start + timedelta(seconds=BOUNDARY_SECONDS) or at >= timestamp(state["end_guard_at"]):
            next_state["reason"] = next_state["reason"] or "boundary_uncertain"
            if at <= start + timedelta(seconds=BOUNDARY_SECONDS):
                next_state["opening_boundary_after"] = max(next_state.get("opening_boundary_after", ""), start.isoformat(),
                    (at + timedelta(seconds=BOUNDARY_SECONDS)).isoformat())
            continue
        kind = row.get("type")
        if not isinstance(kind, str):
            raise ValueError("history_invalid")
        # Never fold margin/subaccount assets into a spot main-account total.
        if "subAccountId" in row or kind not in INTERNAL_TYPES | {"deposit", "withdrawal"}:
            next_state["reason"] = next_state["reason"] or "unsupported_movement"
        if kind in {"buy", "sell"}:
            for leg in ("sent", "received"):
                currency = row.get(leg + "Currency")
                if not isinstance(currency, str) or not CURRENCY.fullmatch(currency) or number(row.get(leg + "Amount")) <= 0:
                    raise ValueError("history_invalid")
            if row["sentCurrency"] == row["receivedCurrency"]:
                raise ValueError("history_invalid")
        fee_amount = row.get("feesAmount")
        fee_currency = row.get("feesCurrency")
        if fee_amount in (None, ""):
            fee = None
            next_state["fees_complete"] = False
        else:
            try:
                fee = Decimal(str(fee_amount))
                if isinstance(fee_amount, bool) or not fee.is_finite() or abs(fee) > Decimal("1e24"):
                    raise ValueError()
            except (InvalidOperation, ValueError, TypeError):
                raise ValueError("history_invalid") from None
        if fee is not None and fee != 0:
            if not isinstance(fee_currency, str) or not CURRENCY.fullmatch(fee_currency):
                raise ValueError("history_invalid")
            fees[fee_currency] = fees.get(fee_currency, Decimal(0)) + fee
        if kind in {"deposit", "withdrawal"}:
            key = "received" if kind == "deposit" else "sent"
            opposite = "sent" if key == "received" else "received"
            currency = row.get(key + "Currency")
            amount = number(row.get(key + "Amount"))
            if not isinstance(currency, str) or not CURRENCY.fullmatch(currency) or amount <= 0:
                raise ValueError("history_invalid")
            if row.get(opposite + "Currency") not in (None, "") or row.get(opposite + "Amount") not in (None, "", "0", 0):
                next_state["reason"] = next_state["reason"] or "unsupported_movement"
            if currency != "EUR":
                next_state["reason"] = next_state["reason"] or "transfer_valuation_missing"
            # Provider history does not attest whether external transfer fees
            # are netted in the leg. Do not invent a gross/net convention.
            if fee is None or fee != 0:
                next_state["reason"] = next_state["reason"] or "transfer_fee_basis_unknown"
            if currency == "EUR":
                if kind == "deposit":
                    deposits += amount
                else:
                    withdrawals += amount
    next_state.update(deposits_eur=str(deposits), withdrawals_eur=str(withdrawals),
                      fees={key: str(value) for key, value in fees.items()},
                      count=state["count"] + len(rows), seen=sorted(seen), page=page + 1)
    if next_state["count"] > MAX_TRANSACTIONS:
        raise ValueError("history_limit")
    next_state["complete"] = page >= total
    return next_state


def public_result(state: dict | None, *, status: str, reason: str | None = None) -> dict:
    state = state or {}
    result = None
    if status in {"ready", "stale"} and state.get("complete") and not state.get("reason"):
        result = (number(state["closing_equity_eur"]) - number(state["opening_equity_eur"])
                  - number(state["deposits_eur"]) + number(state["withdrawals_eur"]))
    return {"environment": "live", "currency": "EUR", "status": status,
            "reason": reason or state.get("reason"), "result_eur": float(result) if result is not None else None,
            "start_at": state.get("start_at"), "end_at": state.get("end_at"),
            "opening_equity_eur": float(number(state["opening_equity_eur"])) if "opening_equity_eur" in state else None,
            "closing_equity_eur": float(number(state["closing_equity_eur"])) if "closing_equity_eur" in state else None,
            "deposits_eur": float(number(state["deposits_eur"])) if state.get("complete") and not state.get("reason") else None,
            "withdrawals_eur": float(number(state["withdrawals_eur"])) if state.get("complete") and not state.get("reason") else None,
            "fees_by_currency": {key: float(Decimal(value)) for key, value in state.get("fees", {}).items()} if state.get("complete") and not state.get("reason") and state.get("fees_complete", True) else {},
            "fees_complete": bool(state.get("complete")) and not bool(state.get("reason")) and state.get("fees_complete", True),
            "transaction_count": state.get("count", 0), "history_complete": bool(state.get("complete")),
            "coverage_complete": bool(state.get("complete")) and not bool(state.get("reason")),
            "sync_required": status in {"not_started", "syncing", "retry"} or (bool(state.get("complete")) and
                (not state.get("completed_at") or (datetime.now(timezone.utc) - timestamp(state["completed_at"])).total_seconds() > REFRESH_SECONDS)),
            "account_binding": state.get("account_binding"), "exchange_name": state.get("exchange_name"),
            "basis": "cashflow_adjusted_equity", "scope": "broker_spot_account", "version": 1}


def fingerprint(key) -> str:
    from types import SimpleNamespace
    from backend.services.live_portfolio_allocation_service import account_epoch_fingerprint
    return account_epoch_fingerprint(key,SimpleNamespace(connection_id=key.id,
        credential_version=key.credential_version,region=key.region,broker_name=key.exchange_name))


async def _key(session,user_id,connection_id=None,credential_version=None):
    if (connection_id is None) != (credential_version is None):return None
    if connection_id is not None:
        from backend.domain.broker_account_identity import positive_id,BrokerIdentityError
        try:
            positive_id(connection_id);positive_id(credential_version)
        except BrokerIdentityError:return None
    result=await session.execute(text("""SELECT a.id,k.exchange_name,k.api_key,k.api_secret,
        k.api_passphrase,k.id AS credential_id,k.credential_version,a.region
        FROM exchange_keys k
        JOIN broker_accounts a ON a.id=k.broker_connection_id AND a.user_id=k.user_id
        WHERE k.user_id=:user_id AND k.is_active IS TRUE AND k.revoked_at IS NULL AND a.status='active'
          AND (CAST(:connection_id AS BIGINT) IS NULL OR a.id=:connection_id)
          AND (CAST(:credential_version AS INTEGER) IS NULL OR k.credential_version=:credential_version)
        ORDER BY a.id LIMIT 2"""),{'user_id':user_id,'connection_id':connection_id,'credential_version':credential_version})
    rows=result.fetchall()
    return KeySnapshot(**dict(rows[0]._mapping)) if len(rows)==1 else None


async def _valuation_for_key(session,user_id,key):
    from backend.services.multi_broker_portfolio_service import read_broker_account
    from backend.domain.broker_account_identity import BrokerIdentityError
    try:
        _,account=await read_broker_account(session,user_id=user_id,
            connection_id=key.id,credential_version=key.credential_version)
        return account
    except BrokerIdentityError:return None


async def _load(session, user_id, key, *, progress=True):
    projection = "state_json" if progress else "state_json - 'seen' - 'closing_positions' AS state_json"
    result = await session.execute(text(f"""SELECT {projection}, updated_at FROM broker_account_performance_cache
        WHERE user_id=:user_id AND connection_id=:connection_id AND connection_fingerprint=:fingerprint"""),
        {"user_id": user_id, "connection_id": key.id, "fingerprint": fingerprint(key)})
    row = result.first()
    return dict(row._mapping) if row else None


async def _lock(session, user_id):
    # Same lifecycle namespace as exchange save/unlink. No rotation can race
    # the current epoch selection, provider reads or publication/commit.
    result = await session.execute(text("SELECT pg_try_advisory_xact_lock(:user_id, 0)"), {"user_id": user_id})
    return bool(result.scalar())


async def read_performance(session,user_id: int,*,connection_id=None,credential_version=None) -> dict:
    if not await _lock(session, user_id):
        return public_result(None, status="retry", reason="busy")
    key = await _key(session,user_id,connection_id,credential_version)
    if key is None:
        return public_result(None, status="unavailable", reason="account_changed")
    if key.exchange_name.lower() != "bitvavo" or key.region != "eu":
        return public_result(None, status="unavailable", reason="unsupported_exchange")
    row = await _load(session, user_id, key, progress=False)
    if not row:
        return public_result(None, status="not_started")
    state = row["state_json"]
    return public_result(state, status=_status(state))


def _status(state):
    if not state.get("complete"):
        return "syncing"
    if state.get("reason"):
        return "unavailable"
    return "stale" if (datetime.now(timezone.utc) - timestamp(state["end_at"])).total_seconds() > REFRESH_SECONDS else "ready"


async def sync_performance(session,user_id: int,*,connection_id=None,credential_version=None) -> dict:
    lock = await session.execute(text("SELECT pg_try_advisory_xact_lock(:user_id, 741083)"), {"user_id": user_id})
    if not lock.scalar():
        return public_result(None, status="retry", reason="busy")
    key = await _key(session,user_id,connection_id,credential_version)
    if key is None:
        return public_result(None, status="unavailable", reason="account_changed")
    if key.exchange_name.lower() != "bitvavo" or key.region != "eu":
        return public_result(None, status="unavailable", reason="unsupported_exchange")
    row = await _load(session, user_id, key)
    state = row["state_json"] if row else None
    if state and state.get("complete") and (datetime.now(timezone.utc) - timestamp(state.get("completed_at", state["end_at"]))).total_seconds() <= REFRESH_SECONDS:
        if not await _lock(session, user_id):
            return public_result(None, status="retry", reason="busy")
        current = await _key(session,user_id,connection_id,credential_version)
        if current is None or current.id != key.id or fingerprint(current) != fingerprint(key):
            return public_result(None, status="unavailable", reason="account_changed")
        return public_result(state, status=_status(state))
    if not state or state.get("complete"):
        opening_min_at = max((state or {}).get("opening_min_at", "1970-01-01T00:00:00+00:00"),
                             (state or {}).get("opening_boundary_after", "1970-01-01T00:00:00+00:00"))
        account = await _valuation_for_key(session,user_id,key)
        closing = verified_point(account)
        if closing is None or account.get("connection_id") != key.id or account.get("connection_fingerprint") != fingerprint(key):
            return public_result(None, status="unavailable", reason="valuation_unavailable")
        opening_result = await session.execute(text("""SELECT captured_at, source_as_of, equity_eur FROM live_portfolio_value_snapshots
            WHERE user_id=:user_id AND connection_id=:connection_id AND connection_fingerprint=:fingerprint
              AND captured_at < :end_at AND captured_at > :opening_min_at ORDER BY captured_at LIMIT 1"""),
            {"user_id": user_id, "connection_id": key.id, "fingerprint": fingerprint(key), "end_at": closing["captured_at"], "opening_min_at": timestamp(opening_min_at)})
        opening = opening_result.first()
        if opening is None:
            if not await _lock(session, user_id):
                return public_result(None, status="retry", reason="busy")
            current = await _key(session,user_id,connection_id,credential_version)
            if current is None or current.id != key.id or fingerprint(current) != fingerprint(key):
                return public_result(None, status="unavailable", reason="account_changed")
            await store_verified_account(session, user_id, account)
            return public_result(None, status="retry", reason="opening_unavailable")
        closing["positions"] = account["positions"]
        state = initial_state(dict(opening._mapping), closing)
        state["opening_min_at"] = opening_min_at
        state["account_binding"] = hashlib.sha256(f"pnl-v1:{user_id}:{key.id}:{fingerprint(key)}".encode()).hexdigest()
        state["exchange_name"] = key.exchange_name.lower()
    # Allow the frozen end boundary to settle before looking for overlapping
    # bookings. No result is published during this observation interval.
    if datetime.now(timezone.utc) < timestamp(state["end_at"]) + timedelta(seconds=BOUNDARY_SECONDS):
        if not await _lock(session, user_id):
            return public_result(None, status="retry", reason="busy")
        current = await _key(session,user_id,connection_id,credential_version)
        if current is None or current.id != key.id or fingerprint(current) != fingerprint(key):
            return public_result(None, status="unavailable", reason="account_changed")
        await _save(session, user_id, key, state)
        return public_result(state, status="syncing")
    client = None
    try:
        client = await ExchangeService.get_client(key.exchange_name, key.api_key, key.api_secret, key.api_passphrase)
        async def batch():
            nonlocal state
            for _ in range(PAGES_PER_SYNC):
                response = await client.request("account/history", ["private"], "GET", {
                    "fromDate": int(timestamp(state["start_guard_at"]).timestamp() * 1000),
                    "toDate": int((timestamp(state["end_at"]) + timedelta(seconds=BOUNDARY_SECONDS)).timestamp() * 1000),
                    "page": state["page"], "maxItems": PAGE_SIZE})
                state = consume_page(state, response)
                if state.get("complete"):
                    break
        await asyncio.wait_for(batch(), timeout=10)
        if state.get("complete"):
            staking = await asyncio.wait_for(client.request("stakingBalance", ["private"], "GET", {}), timeout=3)
            if not isinstance(staking, list) or len(staking) > 40:
                raise ValueError("staking_scope_unverified")
            for position in staking:
                if not isinstance(position, dict) or number(position.get("amount")) != 0:
                    raise ValueError("staking_scope_unverified")
            # A fresh, uncached balance check catches trading/funding during
            # a multi-page history scan. Values always belong to its frozen end.
            balance = await asyncio.wait_for(client.fetch_balance(), timeout=5)
            totals = balance.get("total") if isinstance(balance, dict) else None
            expected = {"EUR": number(state["closing_cash_eur"]),
                        **{code: number(qty) for code, qty in state["closing_positions"].items()}}
            if not isinstance(totals, dict):
                raise ValueError("account_changed")
            actual = {code: number(qty) for code, qty in totals.items() if number(qty) != 0}
            if actual != {code: qty for code, qty in expected.items() if qty != 0}:
                raise ValueError("balance_changed")
            state["seen"] = []
            state["completed_at"] = datetime.now(timezone.utc).isoformat()
        # Lifecycle lock is acquired only for the short recheck/commit, never
        # around broker RPC (the same lock also serializes live order writes).
        if not await _lock(session, user_id):
            raise ValueError("account_changed")
        current = await _key(session,user_id,connection_id,credential_version)
        if current is None or current.id != key.id or fingerprint(current) != fingerprint(key):
            raise ValueError("account_changed")
        await _save(session, user_id, key, state)
        return public_result(state, status=_status(state))
    except Exception as exc:
        await session.rollback()
        reason = str(exc) if isinstance(exc, ValueError) and str(exc) in REASONS else "history_unavailable"
        if reason == "balance_changed" and await _lock(session, user_id):
            current = await _key(session,user_id,connection_id,credential_version)
            if current is not None and current.id == key.id and fingerprint(current) == fingerprint(key):
                await session.execute(text("""DELETE FROM broker_account_performance_cache
                    WHERE user_id=:user_id AND connection_id=:connection_id
                      AND connection_fingerprint=:fingerprint AND state_json->>'end_at'=:end_at"""),
                    {"user_id":user_id,"connection_id":key.id,"fingerprint":fingerprint(key),"end_at":state["end_at"]})
                await session.commit()
            return public_result(None, status="retry", reason=reason)
        # No private provider errors or partial totals cross the response.
        return public_result(None, status="unavailable", reason=reason)
    finally:
        if client is not None:
            try:
                await asyncio.wait_for(client.close(), timeout=2)
            except Exception:
                pass


async def _save(session, user_id, key, state):
    encoded = json.dumps(state)
    if len(encoded.encode()) > 1_500_000:
        raise ValueError("history_limit")
    await session.execute(text("""INSERT INTO broker_account_performance_cache
        (user_id, connection_id, connection_fingerprint, state_json, updated_at)
        VALUES (:user_id, :connection_id, :fingerprint, CAST(:state AS JSONB), NOW())
        ON CONFLICT (user_id,connection_id,connection_fingerprint)
        DO UPDATE SET state_json=EXCLUDED.state_json,updated_at=NOW()"""),
        {"user_id": user_id, "connection_id": key.id, "fingerprint": fingerprint(key), "state": encoded})
    await session.commit()
