"""Private support inbox, single mailbox cursor and guarded send state."""
SQL = """
CREATE TABLE IF NOT EXISTS support_inbox_cursor (
    mailbox_key text PRIMARY KEY,
    validity bigint NOT NULL CHECK (validity > 0),
    last_uid bigint NOT NULL CHECK (last_uid >= 0),
    checked_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS support_messages (
    id uuid PRIMARY KEY,
    owner_id integer NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    mailbox_key text NOT NULL REFERENCES support_inbox_cursor(mailbox_key),
    validity bigint NOT NULL,
    uid bigint NOT NULL CHECK (uid > 0),
    received_at timestamptz NOT NULL,
    imported_at timestamptz NOT NULL DEFAULT now(),
    payload bytea NOT NULL,
    phase text NOT NULL CHECK (phase IN ('new','draft','approved','sending','sent','uncertain','blocked')),
    version integer NOT NULL DEFAULT 1 CHECK (version > 0),
    approved_at timestamptz,
    claimed_at timestamptz,
    sent_at timestamptz,
    UNIQUE (mailbox_key, validity, uid),
    CHECK ((phase IN ('approved','sending','sent','uncertain')) = (approved_at IS NOT NULL)),
    CHECK ((phase IN ('sending','sent','uncertain')) = (claimed_at IS NOT NULL)),
    CHECK ((phase = 'sent') = (sent_at IS NOT NULL))
);
CREATE INDEX IF NOT EXISTS ix_support_inbox ON support_messages(owner_id,mailbox_key,received_at DESC,id DESC);
CREATE INDEX IF NOT EXISTS ix_support_expiry ON support_messages(imported_at);
"""
