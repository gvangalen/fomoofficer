"""Verified hourly valuations of a single connected Live broker account."""

SQL = """
CREATE TABLE IF NOT EXISTS live_portfolio_value_snapshots (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    connection_id INTEGER NOT NULL,
    connection_fingerprint TEXT NOT NULL CHECK (length(connection_fingerprint) = 64),
    bucket_ts TIMESTAMPTZ NOT NULL,
    captured_at TIMESTAMPTZ NOT NULL,
    source_as_of TIMESTAMPTZ NOT NULL,
    balance_time_basis TEXT NOT NULL CHECK (balance_time_basis IN ('provider', 'retrieval')),
    exchange_name TEXT NOT NULL,
    equity_eur NUMERIC NOT NULL CHECK (equity_eur >= 0),
    cash_total_eur NUMERIC NOT NULL CHECK (cash_total_eur >= 0),
    cash_free_eur NUMERIC NOT NULL CHECK (cash_free_eur >= 0),
    position_value_eur NUMERIC NOT NULL CHECK (position_value_eur >= 0),
    asset_count INTEGER NOT NULL CHECK (asset_count BETWEEN 0 AND 40),
    valuation_version SMALLINT NOT NULL DEFAULT 3 CHECK (valuation_version = 3),
    CHECK (cash_free_eur <= cash_total_eur),
    PRIMARY KEY (user_id, connection_fingerprint, bucket_ts)
);
CREATE INDEX IF NOT EXISTS idx_live_portfolio_value_owner_history
    ON live_portfolio_value_snapshots(user_id, connection_fingerprint, bucket_ts DESC);
"""

ROLLBACK_SQL = "DROP TABLE IF EXISTS live_portfolio_value_snapshots;"
