"""Prepare isolated admin passkey tables; no default migration runner registration."""

SQL = """
CREATE TABLE IF NOT EXISTS auth_admin_passkey_subjects (
    user_id INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    user_handle BYTEA NOT NULL UNIQUE CHECK (octet_length(user_handle) = 32),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS auth_admin_passkey_credentials (
    credential_id BYTEA PRIMARY KEY CHECK (octet_length(credential_id) BETWEEN 1 AND 1023),
    user_id INTEGER NOT NULL REFERENCES auth_admin_passkey_subjects(user_id) ON DELETE CASCADE,
    public_key BYTEA NOT NULL CHECK (octet_length(public_key) > 0),
    sign_count BIGINT NOT NULL CHECK (sign_count BETWEEN 0 AND 4294967295),
    device_type VARCHAR(16) NOT NULL CHECK (device_type IN ('single_device', 'multi_device')),
    backed_up BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    revoked_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_auth_admin_passkey_credentials_active
ON auth_admin_passkey_credentials (user_id) WHERE revoked_at IS NULL;
"""
