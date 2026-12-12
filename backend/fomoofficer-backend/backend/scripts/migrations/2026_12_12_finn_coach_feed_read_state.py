"""Keep user read receipts separate from a feed item's lifecycle."""

SQL = """
ALTER TABLE finn_coach_feed_items
ADD COLUMN IF NOT EXISTS read_state TEXT;

-- A historical resolved row does not reveal whether it was read first.
UPDATE finn_coach_feed_items
SET read_state = CASE
    WHEN status = 'unread' THEN 'unread'
    WHEN status IN ('read', 'handled', 'archived') THEN 'read'
    ELSE 'unknown'
END
WHERE read_state IS NULL;

ALTER TABLE finn_coach_feed_items
ALTER COLUMN read_state SET DEFAULT 'unread',
ALTER COLUMN read_state SET NOT NULL;

DO $$ BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'finn_coach_feed_items_read_state_check'
    ) THEN
        ALTER TABLE finn_coach_feed_items
        ADD CONSTRAINT finn_coach_feed_items_read_state_check
        CHECK (read_state IN ('unread', 'read', 'unknown'));
    END IF;
END $$;
"""

ROLLBACK_SQL = """
ALTER TABLE finn_coach_feed_items
DROP COLUMN IF EXISTS read_state;
"""
