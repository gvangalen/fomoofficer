"""Operator-only recovery for a live order whose exchange submission is uncertain.

Run after inspecting the exchange account and recording the evidence in an
incident ticket. This script never submits an exchange order. The attach path
requires positive exact Bitvavo evidence and leaves fill booking to the
reconciler. An empty exchange snapshot cannot exclude delayed submission.
Never resend or clear an uncertain intent based on absence of evidence.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.services.bot_live_reconciliation import reconcile_live_orders
from backend.services.bot_service import BotService
from backend.services.exchange_service import ExchangeService
from backend.utils.db import get_db_connection

UNCERTAIN_STATUSES = ("sending", "unknown_exchange_state")


def _read_order(conn, user_id: int, order_id: int, *, lock: bool = False) -> dict:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT o.user_id, o.id, o.bot_id, o.decision_id, o.symbol, o.side,
                   o.estimated_qty, o.estimated_price_eur, o.exchange_name,
                   o.exchange_order_id, o.status, o.exchange_client_order_id,
                   o.exchange_symbol, p.exchange_key_hash
            FROM bot_orders o
            LEFT JOIN live_manual_order_preflights p
              ON p.id=o.exchange_client_order_id AND p.user_id=o.user_id
             AND p.bot_id=o.bot_id AND p.consumed_order_id=o.id
             AND p.consumed_at IS NOT NULL
            WHERE o.user_id=%s AND o.id=%s AND o.execution_environment='live'
        """ + (" FOR UPDATE OF o" if lock else ""), (user_id, order_id))
        row = cur.fetchone()
    if not row:
        raise ValueError("Live order not found for this user and order ID")
    keys = ("user_id", "id", "bot_id", "decision_id", "symbol", "side",
            "quantity", "price", "exchange_name", "exchange_order_id", "status",
            "exchange_client_order_id", "exchange_symbol", "exchange_key_hash")
    return dict(zip(keys, row))


def _fetch_verified_exchange_order(conn, row: dict, exchange_order_id: str) -> dict:
    exact_client_id = row.get("exchange_client_order_id")
    if not exact_client_id:
        raise ValueError("Legacy order lacks exact durable client identity; keep it pending")
    with conn.cursor() as cur:
        cur.execute("""
            SELECT id, exchange_name, api_key, api_secret, api_passphrase
            FROM exchange_keys
            WHERE user_id=%s AND exchange_name=%s AND is_active=TRUE
            LIMIT 1
        """, (row["user_id"], row["exchange_name"]))
        credentials = cur.fetchone()
    if not credentials:
        raise ValueError("The order's exchange connection is not active")

    if exact_client_id:
        if (str(row["exchange_name"]).lower() != "bitvavo"
                or not row.get("exchange_key_hash")
                or row.get("exchange_symbol") != f'{row["symbol"]}/EUR'):
            raise ValueError("Exact Live order binding is incomplete")
        key = SimpleNamespace(
            id=credentials[0], exchange_name=credentials[1],
            api_key=credentials[2], api_secret=credentials[3],
            api_passphrase=credentials[4],
        )
        if BotService._live_exchange_key_hash(key) != row["exchange_key_hash"]:
            raise ValueError("The original exchange connection has changed")

        async def fetch_by_client_id():
            client = await ExchangeService.get_client(credentials[1], *credentials[2:])
            return await ExchangeService.fetch_bitvavo_order_by_client_id(
                client, row["exchange_symbol"], str(exact_client_id),
            )

        found = asyncio.run(fetch_by_client_id())
        try:
            matched = (
                isinstance(found, dict)
                and str(found.get("clientOrderId") or "") == str(exact_client_id)
                and str(found.get("orderId") or "") == exchange_order_id
                and str(found.get("market") or "") == row["exchange_symbol"].replace("/", "-")
                and str(found.get("side") or "").lower() == str(row["side"]).lower()
                and str(found.get("orderType") or "").lower() == "limit"
                and Decimal(str(row["quantity"])).is_finite()
                and Decimal(str(row["price"])).is_finite()
                and Decimal(str(row["quantity"])) > 0
                and Decimal(str(row["price"])) > 0
                and Decimal(str(found.get("amount"))) == Decimal(str(row["quantity"]))
                and Decimal(str(found.get("price"))) == Decimal(str(row["price"]))
            )
        except (InvalidOperation, TypeError, ValueError):
            matched = False
        if not matched:
            raise ValueError("Bitvavo client order identity or intent differs")
        return {"id": exchange_order_id, "symbol": row["exchange_symbol"]}



def recover_order(*, user_id: int, order_id: int, action: str,
                  exchange_order_id: str | None, operator_id: str,
                  evidence_reference: str, confirmation: str) -> dict:
    if not operator_id.strip() or not evidence_reference.strip():
        raise ValueError("Operator ID and evidence reference are required")
    if len(operator_id) > 128 or len(evidence_reference) > 512:
        raise ValueError("Operator ID or evidence reference is too long")
    if action == "attach_exchange_order":
        if not exchange_order_id or confirmation != "I VERIFIED THIS EXCHANGE ORDER":
            raise ValueError("Verified exchange order ID and confirmation are required")
    elif action == "verified_no_order":
        raise ValueError("Negative exchange evidence cannot exclude late submission; keep the intent pending and never resend")
    else:
        raise ValueError("Unknown recovery action")

    conn = get_db_connection()
    if conn is None:
        raise RuntimeError("Database connection unavailable")
    try:
        row = _read_order(conn, user_id, order_id)
        if row["status"] not in UNCERTAIN_STATUSES:
            raise ValueError("Order is no longer an uncertain submission")
        if row["exchange_order_id"] and exchange_order_id != str(row["exchange_order_id"]):
            raise ValueError("An existing exchange ID may only be verified, never replaced or cleared")
        exchange_order = _fetch_verified_exchange_order(conn, row, exchange_order_id)
        conn.rollback()

        with conn.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s, 0)", (user_id,))
            locked = _read_order(conn, user_id, order_id, lock=True)
            if locked != row:
                raise ValueError("Order changed during exchange verification; review it again")
            cur.execute("""
                    SELECT id FROM bot_orders
                    WHERE user_id=%s AND exchange_name=%s AND exchange_order_id=%s AND id<>%s
                    LIMIT 1
                """, (user_id, row["exchange_name"], exchange_order_id, order_id))
            if cur.fetchone():
                raise ValueError("Exchange order ID is already linked to another local order")
            cur.execute("""
                    UPDATE bot_orders SET exchange_order_id=%s, exchange_symbol=%s,
                        status='sent', updated_at=NOW()
                    WHERE user_id=%s AND id=%s
                """, (exchange_order_id, exchange_order["symbol"], user_id, order_id))
            if locked["decision_id"]:
                cur.execute("""
                        UPDATE bot_decisions SET status='awaiting_exchange', updated_at=NOW()
                        WHERE user_id=%s AND id=%s AND bot_id=%s
                    """, (user_id, locked["decision_id"], row["bot_id"]))
            cur.execute("""
                INSERT INTO bot_order_recovery_events
                    (user_id, order_id, action, exchange_order_id, operator_id, evidence_reference)
                VALUES (%s,%s,%s,%s,%s,%s)
            """, (user_id, order_id, action, exchange_order_id,
                  operator_id.strip(), evidence_reference.strip()))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    result = {"order_id": order_id, "action": action, "status": "sent"}
    result["reconciliation"] = reconcile_live_orders(user_id=user_id, order_id=order_id)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", type=int, required=True)
    parser.add_argument("--order-id", type=int, required=True)
    parser.add_argument("--action", choices=("attach_exchange_order", "verified_no_order"), required=True)
    parser.add_argument("--exchange-order-id")
    parser.add_argument("--operator-id", required=True)
    parser.add_argument("--evidence-reference", required=True)
    parser.add_argument("--confirmation", required=True)
    args = parser.parse_args()
    if args.user_id <= 0 or args.order_id <= 0:
        parser.error("User and order IDs must be positive")
    print(recover_order(**vars(args)))


if __name__ == "__main__":
    main()
