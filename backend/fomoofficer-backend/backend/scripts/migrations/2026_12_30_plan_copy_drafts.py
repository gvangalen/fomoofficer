"""An inert proposed plan cannot be selected by a strategy, worker or bot."""

SQL = """
CREATE TABLE IF NOT EXISTS plan_copy_drafts (
    user_id integer NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    draft_ref uuid NOT NULL,
    review_hash text NOT NULL,
    document jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    confirmed_plan_id integer,
    confirmed_strategy_id integer,
    confirmation_hash text,
    PRIMARY KEY (user_id, draft_ref),
    CHECK ((confirmed_plan_id IS NULL) = (confirmed_strategy_id IS NULL)),
    CHECK ((confirmed_plan_id IS NULL) = (confirmation_hash IS NULL))
);
ALTER TABLE plan_copy_drafts ADD COLUMN IF NOT EXISTS discarded_at timestamptz;
CREATE UNIQUE INDEX IF NOT EXISTS plan_copy_pending_name
ON plan_copy_drafts (user_id, lower(document->'setup'->>'name'))
WHERE confirmed_plan_id IS NULL AND discarded_at IS NULL;
"""
