"""Store short-lived, owner-bound exact EUR Live order preflight intents."""

SQL = """
CREATE TABLE IF NOT EXISTS live_manual_order_preflights (
    id UUID PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    bot_id INTEGER NOT NULL REFERENCES bot_configs(id) ON DELETE CASCADE,
    decision_id BIGINT NOT NULL,
    idempotency_key TEXT NOT NULL CHECK (char_length(idempotency_key) BETWEEN 8 AND 120),
    intent JSONB NOT NULL,
    context_hash CHAR(64) NOT NULL,
    exchange_key_hash CHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    consumed_at TIMESTAMPTZ NULL,
    consumed_order_id BIGINT NULL,
    CHECK (expires_at > created_at),
    CHECK ((consumed_at IS NULL) = (consumed_order_id IS NULL))
);
CREATE INDEX IF NOT EXISTS ix_live_manual_preflight_owner_bot_expiry
ON live_manual_order_preflights(user_id, bot_id, expires_at DESC);
CREATE UNIQUE INDEX IF NOT EXISTS ux_live_manual_preflight_consumed_order
ON live_manual_order_preflights(consumed_order_id)
WHERE consumed_order_id IS NOT NULL;
"""
