"""Bounded per-owner broker result scan cache, separate from trading ledgers."""
SQL = """
CREATE TABLE IF NOT EXISTS broker_account_performance_cache (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    connection_id INTEGER NOT NULL,
    connection_fingerprint TEXT NOT NULL CHECK (length(connection_fingerprint) = 64),
    state_json JSONB NOT NULL CHECK (jsonb_typeof(state_json) = 'object'),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CHECK (octet_length(state_json::text) <= 1500000)
);
"""
ROLLBACK_SQL = "DROP TABLE IF EXISTS broker_account_performance_cache;"
