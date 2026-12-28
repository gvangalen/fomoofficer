"""Verify late acknowledgements cannot change recovered or reconciled orders."""

import asyncio

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.tests.test_live_execution_concurrency_postgres import local_database


@pytest.mark.parametrize("original_status", ["sent", "filled", "unknown_exchange_state", "sending"])
@pytest.mark.parametrize("ack_status,ack_id", [("sent", "late-id"), ("unknown_exchange_state", None)])
def test_original_ack_compare_and_set(local_database, original_status, ack_status, ack_id):
    dsn, schema, _ = local_database

    async def verify():
        db = create_async_engine(dsn)
        try:
            async with db.begin() as conn:
                await conn.execute(text(f"SET LOCAL search_path TO {schema}"))
                expected_id = None if original_status == "sending" else "verified-id"
                await conn.execute(text("""
                    INSERT INTO bot_orders (id,user_id,bot_id,execution_environment,status,
                        exchange_name,exchange_order_id,exchange_symbol)
                    VALUES (1,7,9,'live',:status,'bitvavo',:exchange_id,'BTC/EUR')
                """), {"status": original_status, "exchange_id": expected_id})
                await BotRepository(conn).set_exchange_order_details(
                    7, 1, "bitvavo", ack_id, "BTC/USDT", ack_status,
                )
                row = (await conn.execute(text("""
                    SELECT status,exchange_order_id,exchange_symbol FROM bot_orders WHERE id=1
                """))).one()
                if original_status == "sending":
                    assert tuple(row) == (ack_status, ack_id, "BTC/EUR")
                else:
                    assert tuple(row) == (original_status, expected_id, "BTC/EUR")
        finally:
            await db.dispose()

    asyncio.run(verify())
