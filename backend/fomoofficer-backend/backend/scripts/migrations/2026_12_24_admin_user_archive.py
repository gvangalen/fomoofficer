"""Reversible admin list archival; never delete account or trading/audit records."""

SQL = """
ALTER TABLE users ADD COLUMN IF NOT EXISTS admin_archived_at TIMESTAMP;
ALTER TABLE users ADD COLUMN IF NOT EXISTS admin_archived_by INTEGER;
CREATE INDEX IF NOT EXISTS ix_users_admin_archived_at ON users (admin_archived_at);
"""
