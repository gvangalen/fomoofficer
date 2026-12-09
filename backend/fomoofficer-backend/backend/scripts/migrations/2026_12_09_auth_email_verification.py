"""Require email ownership for new public registrations; preserve existing users."""

SQL = """
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'users' AND column_name = 'email_verified_at'
    ) THEN
        -- Old backend remains online during migration. Its new rows receive this
        -- default until cutover; the new registration path explicitly inserts NULL.
        ALTER TABLE users ADD COLUMN email_verified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;
    END IF;
END $$;

ALTER TABLE users ADD COLUMN IF NOT EXISTS email_verification_blocked_at TIMESTAMP;

CREATE TABLE IF NOT EXISTS auth_email_verification_tokens (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token_hash VARCHAR NOT NULL UNIQUE,
    expires_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    used_at TIMESTAMP,
    revoked_at TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_auth_email_verification_tokens_user_id
ON auth_email_verification_tokens (user_id);
"""
