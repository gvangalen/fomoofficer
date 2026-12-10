"""Persist the Bitvavo client order ID before an exact Live submission."""

SQL = """
ALTER TABLE bot_orders
ADD COLUMN IF NOT EXISTS exchange_client_order_id UUID;

CREATE UNIQUE INDEX IF NOT EXISTS ux_bot_orders_exchange_client_order_id
ON bot_orders(exchange_name, exchange_client_order_id)
WHERE exchange_client_order_id IS NOT NULL;
"""
