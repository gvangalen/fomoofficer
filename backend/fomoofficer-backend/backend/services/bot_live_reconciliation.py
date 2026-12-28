"""Book confirmed exchange fills incrementally and finalize terminal orders.

Legacy orders without a market ID can settle Bitvavo EUR fills only with the
same complete fee evidence as exact-market orders. Unsupported filled orders
and legacy gross-only historical bookings require manual reconciliation.
"""

import asyncio
import json
import logging
import math
import time
from decimal import Decimal
from typing import Optional

from backend.domain.live_order_fee_policy import (
    LIVE_MAX_FEE_RATE,
    live_buy_cash_ceiling,
    live_sell_quantity_ceiling,
)
from backend.engine.trading_bot_execution import record_bot_ledger_entry
from backend.services.exchange_service import ExchangeService
from backend.utils.db import get_db_connection

logger = logging.getLogger(__name__)
TERMINAL_STATUSES = {"closed", "canceled", "cancelled", "expired", "rejected"}


def _exact_eur_net_fill_totals(order: dict, exchange_name: str, base_symbol: str,
                               side: str, filled_qty: Decimal,
                               gross_cost: Decimal, limit_price: Decimal) -> tuple[Decimal, Decimal, dict]:
    """Verify Bitvavo's complete identified fills before deriving net EUR/base totals."""
    if str(exchange_name or "").lower()=="bybit":
        from backend.services.bybit_eu_spot_adapter import verified_spot_fill_totals
        return verified_spot_fill_totals(order,base_symbol,side,filled_qty,gross_cost,limit_price)
    if str(exchange_name or "").lower() != "bitvavo":
        raise RuntimeError("Exact EUR fee provenance is unsupported for this exchange")
    info = order.get("info")
    fills = info.get("fills") if isinstance(info, dict) else None
    if not isinstance(fills, list) or not fills:
        raise RuntimeError("Exchange order has no complete identified fills")
    try:
        reported_filled = Decimal(str(info["filledAmount"]))
        reported_cost = Decimal(str(info["filledAmountQuote"]))
        reported_fee = Decimal(str(info["feePaid"]))
    except Exception as exc:
        raise RuntimeError("Exchange cumulative fill totals are incomplete") from exc
    if (not all(value.is_finite() for value in (reported_filled, reported_cost, reported_fee))
            or reported_filled != filled_qty
            or abs(reported_cost - gross_cost) > max(Decimal("0.00000001"), gross_cost * Decimal("0.000001"))):
        raise RuntimeError("Exchange cumulative fill totals differ")
    fee_eur = Decimal("0")
    fee_base = Decimal("0")
    base = str(base_symbol or "").upper()
    fee_currency = str(info.get("feeCurrency") or "").upper()
    seen_ids = set()
    verified_fills = []
    fill_amount = Decimal("0")
    fill_cost = Decimal("0")
    for fill in fills:
        if not isinstance(fill, dict) or not fill.get("id") or fill.get("settled") is not True:
            raise RuntimeError("Exchange fill identity or settlement is incomplete")
        fill_id = str(fill["id"])
        if fill_id in seen_ids:
            raise RuntimeError("Exchange fill identity is duplicated")
        seen_ids.add(fill_id)
        try:
            quantity = Decimal(str(fill["amount"]))
            price = Decimal(str(fill["price"]))
            amount = Decimal(str(fill["fee"]))
            timestamp = int(fill["timestamp"])
        except Exception as exc:
            raise RuntimeError("Exchange fill data is invalid") from exc
        if (not all(value.is_finite() for value in (quantity, price, amount))
                or quantity <= 0 or price <= 0 or timestamp < 1262304000000
                or timestamp > int(time.time() * 1000) + 60000):
            raise RuntimeError("Exchange fill fee is invalid")
        if ((side == "buy" and price > limit_price)
                or (side == "sell" and price < limit_price)):
            raise RuntimeError("Exchange fill price violates committed limit")
        fill_amount += quantity
        fill_cost += quantity * price
        currency = str(fill.get("feeCurrency") or "").upper()
        if currency != fee_currency:
            raise RuntimeError("Exchange fill fee currency differs from order total")
        verified_fills.append({
            "id": fill_id, "amount": str(quantity), "price": str(price),
            "fee": str(amount), "fee_currency": currency, "timestamp": timestamp,
        })
        if currency == "EUR":
            fee_eur += amount
        elif currency == base:
            fee_base += amount
        else:
            raise RuntimeError("Exchange fill fee currency is unsupported")
    tolerance = max(Decimal("0.00000001"), gross_cost * Decimal("0.000001"))
    if (fill_amount != filled_qty or abs(fill_cost - gross_cost) > tolerance
            or fee_eur + fee_base != reported_fee):
        raise RuntimeError("Exchange identified fills do not cover cumulative totals")
    if abs(fee_eur) > gross_cost * LIVE_MAX_FEE_RATE or abs(fee_base) > filled_qty * LIVE_MAX_FEE_RATE:
        raise RuntimeError("Exchange fill fee exceeds safety bound")
    if side == "buy":
        if max(gross_cost, reported_cost) > filled_qty * limit_price:
            raise RuntimeError("Exchange gross fill cost exceeds committed limit")
        net_cash = gross_cost + fee_eur
        net_qty = filled_qty - fee_base
    else:
        net_cash = gross_cost - fee_eur
        net_qty = -(filled_qty + fee_base)
    if net_cash <= 0 or (side == "buy" and net_qty <= 0) or (side == "sell" and net_qty >= 0):
        raise RuntimeError("Exchange fill net amount is invalid")
    return net_cash, net_qty, {"fee_eur": fee_eur, "fee_base": fee_base,
                               "fills": sorted(verified_fills, key=lambda item: item["id"])}


def is_expected_spot_pair(exchange_symbol: str, base_symbol: str, quote_currency: str) -> bool:
    quote = str(quote_currency or "").strip().upper()
    if quote not in {"EUR", "USD", "USDT"}:
        return False
    pair = str(exchange_symbol or "").strip().upper().replace("-", "/")
    return pair == f"{str(base_symbol or '').strip().upper()}/{quote}"


def is_expected_eur_pair(exchange_symbol: str, base_symbol: str) -> bool:
    return is_expected_spot_pair(exchange_symbol, base_symbol, "EUR")


def _fetch_exchange_order(conn, row: dict) -> dict:
    from backend.services.broker_account_resolver import resolve_broker_credential_sync
    credential=resolve_broker_credential_sync(conn,user_id=row["user_id"],
        connection_id=row.get("broker_connection_id"),
        credential_version=row.get("broker_credential_version"),
        credential_id=row.get("broker_credential_id"))
    credential.identity.require_order(row)

    async def fetch():
        client=await credential.open_client()
        try:
            order=await client.fetch_order(row["exchange_order_id"],row["exchange_symbol"])
            if credential.exchange_name == "bybit" and isinstance(order,dict):
                if (not row.get("exchange_client_order_id") or
                        str(order.get("clientOrderId"))!=str(row["exchange_client_order_id"])):
                    raise RuntimeError("Bybit EU original client order identity unavailable")
                # Fees must be verified per execution. Missing/truncated fills
                # remain unresolved; never manufacture a fee or settle twice.
                trades=await client.fetch_my_trades(row["exchange_symbol"],None,200,
                    {"category":"spot","orderId":row["exchange_order_id"]})
                if not isinstance(trades,list) or len(trades)>=200:
                    raise RuntimeError("Bybit EU execution coverage unavailable")
                if any(str(trade.get("order") or "")!=str(row["exchange_order_id"])
                       or trade.get("symbol")!=row["exchange_symbol"] for trade in trades):
                    raise RuntimeError("Bybit EU execution identity mismatch")
                order={**order,"trades":trades}
            return order
        finally:await client.close()

    return asyncio.run(fetch())


def _require_consistent_zero_execution(order: dict, info: dict) -> None:
    """No fee or execution evidence may contradict a terminal zero."""
    if order.get("trades") or info.get("fills"):
        raise RuntimeError("Exchange executions contradict zero fill")
    totals = [order.get("cost"), order.get("average"), info.get("filledAmount"),
              info.get("filledAmountQuote"), info.get("cumExecQty"), info.get("cumExecValue"),
              info.get("feePaid"), info.get("cumExecFee"), info.get("avgPrice")]
    if "cumFeeDetail" in info:
        if not isinstance(info["cumFeeDetail"], dict):
            raise RuntimeError("Invalid cumulative fee evidence")
        for value in info["cumFeeDetail"].values():
            if value is None:
                raise RuntimeError("Missing cumulative fee amount")
            totals.append(value)
    fees = order.get("fees")
    if fees is not None and not isinstance(fees, list):
        raise RuntimeError("Invalid exchange fees")
    entries = list(fees or [])
    if order.get("fee") is not None:
        entries.append(order["fee"])
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("cost") is None:
            raise RuntimeError("Incomplete exchange fee")
        totals.append(entry["cost"])
    for raw in totals:
        if raw is None:
            continue
        value = Decimal(str(raw))
        if not value.is_finite() or value != 0:
            raise RuntimeError("Exchange totals contradict zero fill")


def reconcile_live_orders(*, user_id: Optional[int] = None, order_id: Optional[int] = None, limit: int = 100) -> dict:
    conn = get_db_connection()
    processed = 0
    settled = 0
    errors = 0
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT o.id, o.user_id, o.bot_id, o.decision_id, o.symbol, o.side, o.exchange_name,
                       o.exchange_order_id, o.exchange_symbol, o.estimated_qty AS submitted_qty,
                       o.estimated_price_eur, o.executed_qty, o.executed_price_eur,
                       o.market_id,o.broker_connection_id,o.broker_credential_version,
                       o.broker_credential_id,o.broker_region,o.execution_environment,o.exchange_client_order_id
                FROM bot_orders o
                WHERE o.execution_environment='live' AND o.status='sent'
                  AND o.exchange_order_id IS NOT NULL
                  AND (%s IS NULL OR o.user_id=%s)
                  AND (%s IS NULL OR o.id=%s)
                ORDER BY COALESCE(o.updated_at, o.created_at) ASC, o.id ASC LIMIT %s
            """, (user_id, user_id, order_id, order_id, max(1, min(limit, 200))))
            rows = [dict(zip(
                ("id", "user_id", "bot_id", "decision_id", "symbol", "side", "exchange_name",
                 "exchange_order_id", "exchange_symbol", "submitted_qty", "estimated_price_eur",
                 "executed_qty", "executed_price_eur", "market_id","broker_connection_id",
                 "broker_credential_version","broker_credential_id","broker_region","execution_environment","exchange_client_order_id"), value
            )) for value in cur.fetchall()]
        conn.commit()

        for row in rows:
            processed += 1
            try:
                exchange_order = _fetch_exchange_order(conn, row)
                # Settle from the exchange identity stored on the order. The
                # exact-market submit path must persist it before exchange I/O;
                # a later catalog edit must never prevent settlement of a fill.
                if (str(exchange_order.get("id") or "") != str(row["exchange_order_id"])
                        or str(exchange_order.get("side") or "").lower() != str(row["side"] or "").lower()
                        or not is_expected_eur_pair(exchange_order.get("symbol"), row["symbol"])
                        or not is_expected_eur_pair(row["exchange_symbol"], row["symbol"])):
                    raise RuntimeError("Exchange order identity or EUR pair differs from local order")
                info = exchange_order.get("info") or {}
                if not isinstance(info, dict):
                    raise RuntimeError("Exchange order metadata is invalid")
                if "orderId" in info and str(info["orderId"]) != str(row["exchange_order_id"]):
                    raise RuntimeError("Exchange raw order identity differs from local order")
                # Never override conflicting native identity with parsed SDK data.
                for field in ("market", "symbol"):
                    if field in info:
                        native_pair = str(info[field]).replace("-", "/").upper()
                        if native_pair not in {f'{row["symbol"]}/EUR', f'{row["symbol"]}EUR'}:
                            raise RuntimeError("Native exchange market differs from committed pair")
                if "side" in info and str(info["side"]).lower() != str(row["side"]).lower():
                    raise RuntimeError("Native exchange side differs from committed side")
                client_ids = [exchange_order.get("clientOrderId"), info.get("clientOrderId")]
                if row["exchange_name"] == "bybit":
                    client_ids.append(info.get("orderLinkId"))
                expected_id = row.get("exchange_client_order_id")
                if expected_id is not None and any(
                    str(value) != str(expected_id) for value in client_ids if value is not None
                ):
                    raise RuntimeError("Exchange client identity differs from committed intent")
                submitted_qty = Decimal(str(row["submitted_qty"] or 0))
                exchange_amount = Decimal(str(exchange_order.get("amount")))
                if (not exchange_amount.is_finite() or not submitted_qty.is_finite()
                        or submitted_qty <= 0
                        or abs(exchange_amount - submitted_qty) > max(Decimal("1e-10"), submitted_qty * Decimal("1e-6"))):
                    raise RuntimeError("Exchange order amount differs from local order")
                status = str(exchange_order.get("status") or "").lower()
                terminal = status in TERMINAL_STATUSES
                if status not in TERMINAL_STATUSES and status not in {"open", "partial"}:
                    conn.rollback()
                    with conn.cursor() as cur:
                        cur.execute("""
                            UPDATE bot_orders SET updated_at=NOW()
                            WHERE id=%s AND user_id=%s AND status='sent'
                        """, (row["id"], row["user_id"]))
                    conn.commit()
                    continue
                raw_filled = exchange_order.get("filled")
                if raw_filled is None:
                    raise RuntimeError("Exchange returned order without filled quantity")
                filled_qty = Decimal(str(raw_filled))
                if not filled_qty.is_finite() or filled_qty < 0:
                    raise RuntimeError("Exchange returned invalid filled quantity")
                if filled_qty > submitted_qty:
                    raise RuntimeError("Exchange filled quantity exceeds submitted order")
                # A terminal zero must not release admission while either the
                # native or normalized snapshot still reports execution.
                if filled_qty == 0:
                    _require_consistent_zero_execution(exchange_order, info)
                if status == "closed" and filled_qty == 0:
                    raise RuntimeError("Exchange returned closed order without a fill")
                avg_price = None
                if filled_qty > 0:
                    average = exchange_order.get("average")
                    cost = exchange_order.get("cost")
                    avg_price = float(average) if average is not None else (
                        float(Decimal(str(cost)) / filled_qty) if cost is not None else None
                    )
                    if avg_price is None or not math.isfinite(avg_price) or avg_price <= 0:
                        raise RuntimeError("Exchange returned fill without an actual average or cost")
                with conn.cursor() as cur:
                    # Serialize the pending-to-settled transition with account
                    # admission, which reads settled spend and pending orders separately.
                    cur.execute("SELECT pg_advisory_xact_lock(%s, 0)", (row["user_id"],))
                    cur.execute("""
                        SELECT status, COALESCE(executed_qty, 0), executed_price_eur, estimated_price_eur,
                               estimated_qty
                        FROM bot_orders
                        WHERE id=%s AND user_id=%s AND bot_id=%s FOR UPDATE
                    """, (row["id"], row["user_id"], row["bot_id"]))
                    locked = cur.fetchone()
                    if not locked or locked[0] != "sent":
                        conn.rollback()
                        continue
                    try:
                        limit_price = Decimal(str(locked[3]))
                    except Exception as exc:
                        raise RuntimeError("Committed order limit is missing or invalid") from exc
                    if not limit_price.is_finite() or limit_price <= 0:
                        raise RuntimeError("Committed order limit is missing or invalid")
                    locked_qty = Decimal(str(locked[4]))
                    if not locked_qty.is_finite() or locked_qty <= 0 or locked_qty != submitted_qty or filled_qty > locked_qty:
                        raise RuntimeError("Committed order quantity changed or was exceeded")
                    if str(row["side"] or "").lower() not in {"buy", "sell"}:
                        raise RuntimeError("Committed order side is invalid")
                    prior_qty = Decimal(str(locked[1] or 0))
                    if not prior_qty.is_finite() or prior_qty < 0 or filled_qty < prior_qty:
                        raise RuntimeError("Exchange cumulative fill decreased")
                    new_qty = filled_qty - prior_qty
                    fee_meta = {}
                    ledger_qty_delta = new_qty if str(row["side"] or "buy").lower() == "buy" else -new_qty
                    # Legacy EUR orders require the same identified fee evidence.
                    # Unsupported exchanges and older gross-only ledger entries
                    # remain sent for manual reconciliation; never assume zero fees.
                    if filled_qty > 0:
                        exchange_cost = exchange_order.get("cost")
                        gross_cost = (
                            Decimal(str(exchange_cost)) if exchange_cost is not None else
                            filled_qty * Decimal(str(avg_price))
                        )
                        if not gross_cost.is_finite() or gross_cost <= 0:
                            raise RuntimeError("Exchange returned invalid cumulative fill cost")
                        net_cash, net_qty, fee_meta = _exact_eur_net_fill_totals(
                            exchange_order, row["exchange_name"], row["symbol"],
                            str(row["side"] or "").lower(),
                            filled_qty, gross_cost, limit_price,
                        )
                        if row["side"].lower() == "buy" and net_cash > live_buy_cash_ceiling(locked_qty, limit_price):
                            raise RuntimeError("Exchange net cash exceeds committed buy reserve")
                        if row["side"].lower() == "sell" and abs(net_qty) > live_sell_quantity_ceiling(locked_qty):
                            raise RuntimeError("Exchange net quantity exceeds committed sell reserve")
                        cur.execute("""
                            SELECT meta->'booked_fills' FROM bot_ledger
                            WHERE user_id=%s AND order_id=%s AND entry_type='execute'
                            ORDER BY fill_sequence
                        """, (row["user_id"], row["id"]))
                        prior_fills = {}
                        for (raw_fills,) in cur.fetchall():
                            stored = json.loads(raw_fills) if isinstance(raw_fills, str) else raw_fills
                            if not isinstance(stored, list):
                                raise RuntimeError("Earlier exchange fill provenance is missing")
                            for fill in stored:
                                if not isinstance(fill, dict) or not fill.get("id") or fill["id"] in prior_fills:
                                    raise RuntimeError("Earlier exchange fill provenance is invalid")
                                prior_fills[fill["id"]] = fill
                        current_fills = {fill["id"]: fill for fill in fee_meta["fills"]}
                        if any(current_fills.get(fill_id) != prior for fill_id, prior in prior_fills.items()):
                            raise RuntimeError("Earlier exchange fill disappeared or changed")
                        new_fills = [fill for fill in fee_meta["fills"] if fill["id"] not in prior_fills]
                        if (new_qty > 0) != bool(new_fills):
                            raise RuntimeError("Exchange fill quantity and identity delta differ")
                        if new_fills and sum(Decimal(fill["amount"]) for fill in new_fills) != new_qty:
                            raise RuntimeError("Exchange new fill amounts differ from cumulative quantity")
                    if new_qty > 0:
                        cur.execute("""
                                SELECT COALESCE(SUM(ABS(cash_delta_eur)), 0),
                                       COALESCE(SUM(qty_delta), 0),
                                       COALESCE(SUM(COALESCE((meta->>'fee_eur')::numeric, 0)), 0),
                                       COALESCE(SUM(COALESCE((meta->>'fee_base')::numeric, 0)), 0)
                                FROM bot_ledger
                                WHERE user_id=%s AND order_id=%s AND entry_type='execute'
                        """, (row["user_id"], row["id"]))
                        prior_cash_raw, prior_qty_raw, prior_fee_eur_raw, prior_fee_base_raw = cur.fetchone()
                        prior_cash = Decimal(str(prior_cash_raw))
                        ledger_qty_delta = net_qty - Decimal(str(prior_qty_raw))
                        cumulative_cash = net_cash
                        fee_delta_eur = fee_meta["fee_eur"] - Decimal(str(prior_fee_eur_raw))
                        fee_delta_base = fee_meta["fee_base"] - Decimal(str(prior_fee_base_raw))
                        fee_meta = {
                            "fee_eur": str(fee_delta_eur), "fee_base": str(fee_delta_base),
                            "cumulative_fee_eur": str(fee_meta["fee_eur"]),
                            "cumulative_fee_base": str(fee_meta["fee_base"]),
                            "booked_fills": new_fills,
                        }
                        cash = cumulative_cash - prior_cash
                        if cash <= 0:
                            raise RuntimeError("Exchange cumulative fill cost did not increase")
                        if (
                            (str(row["side"] or "").lower() == "buy" and ledger_qty_delta <= 0)
                            or (str(row["side"] or "").lower() == "sell" and ledger_qty_delta >= 0)
                        ):
                            raise RuntimeError("Exchange net filled quantity did not increase")
                        cur.execute("""
                            SELECT COALESCE(MAX(fill_sequence), -1) + 1
                            FROM bot_ledger
                            WHERE user_id=%s AND order_id=%s AND entry_type='execute'
                        """, (row["user_id"], row["id"]))
                        fill_sequence = int(cur.fetchone()[0])
                        side = str(row["side"] or "buy").lower()
                        record_bot_ledger_entry(
                            conn=conn, user_id=row["user_id"], bot_id=row["bot_id"],
                            decision_id=row["decision_id"], order_id=row["id"],
                            entry_type="execute", symbol=row["symbol"],
                            cash_delta_eur=-cash if side == "buy" else cash,
                            qty_delta=ledger_qty_delta,
                            price_eur=cash / abs(Decimal(str(ledger_qty_delta))), note="Exchange confirmed fill",
                            market_id=row["market_id"],
                            fill_sequence=fill_sequence,
                            meta={"exchange_order_id": row["exchange_order_id"], "exchange_status": status,
                                  "cumulative_filled_qty": float(filled_qty), **fee_meta},
                        )
                    elif filled_qty > 0:
                        cur.execute("""
                            SELECT COALESCE(SUM(ABS(cash_delta_eur)), 0),
                                   COALESCE(SUM(qty_delta), 0)
                            FROM bot_ledger
                            WHERE user_id=%s AND order_id=%s AND entry_type='execute'
                        """, (row["user_id"], row["id"]))
                        booked_cash, booked_qty = cur.fetchone()
                        if (net_cash != Decimal(str(booked_cash))
                                or net_qty != Decimal(str(booked_qty))):
                            raise RuntimeError("Exchange fee changed without a new fill; manual reconciliation required")
                    if not terminal and new_qty == 0:
                        conn.rollback()
                        with conn.cursor() as cur:
                            cur.execute("""
                                UPDATE bot_orders SET updated_at=NOW()
                                WHERE id=%s AND user_id=%s AND status='sent'
                            """, (row["id"], row["user_id"]))
                        conn.commit()
                        continue
                    final_status = (
                        "filled" if status == "closed" and filled_qty > 0 else
                        "partial" if terminal and filled_qty > 0 else
                        "cancelled" if terminal else "sent"
                    )
                    cur.execute("""
                        UPDATE bot_orders SET status=%s, executed_qty=%s, executed_price_eur=%s,
                          updated_at=NOW() WHERE id=%s AND user_id=%s
                    """, (final_status, filled_qty, avg_price, row["id"], row["user_id"]))
                    cur.execute("""
                        INSERT INTO bot_executions
                          (user_id, bot_order_id, status, filled_qty, avg_fill_price, created_at, updated_at)
                        VALUES (%s,%s,%s,%s,%s,NOW(),NOW())
                        ON CONFLICT (user_id, bot_order_id) DO UPDATE SET
                          status=EXCLUDED.status, filled_qty=EXCLUDED.filled_qty,
                          avg_fill_price=EXCLUDED.avg_fill_price, updated_at=NOW()
                    """, (row["user_id"], row["id"],
                          "partial" if not terminal else final_status, filled_qty, avg_price))
                    if row["decision_id"] and terminal:
                        cur.execute("""
                            UPDATE bot_decisions SET status=%s,
                              executed_at=CASE WHEN %s > 0 THEN NOW() ELSE executed_at END,
                              updated_at=NOW()
                            WHERE id=%s AND user_id=%s AND bot_id=%s
                        """, ("executed" if filled_qty > 0 else "failed_execution", filled_qty,
                              row["decision_id"], row["user_id"], row["bot_id"]))
                conn.commit()
                if terminal:
                    settled += 1
            except Exception as exc:
                conn.rollback()
                errors += 1
                logger.error("Could not reconcile live bot order %s (%s)", row["id"], type(exc).__name__)
                try:
                    with conn.cursor() as cur:
                        cur.execute("""
                            UPDATE bot_orders SET updated_at=NOW()
                            WHERE id=%s AND user_id=%s AND status='sent'
                        """, (row["id"], row["user_id"]))
                    conn.commit()
                except Exception:
                    conn.rollback()
                    logger.exception("Could not advance reconciliation retry for live order %s", row["id"])
        return {"processed": processed, "settled": settled, "errors": errors}
    finally:
        conn.close()
