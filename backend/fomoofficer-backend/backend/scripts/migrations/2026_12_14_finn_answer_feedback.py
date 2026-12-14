"""Owner-scoped quality feedback for completed visible CFO answers."""

SQL = """
CREATE TABLE IF NOT EXISTS finn_answer_feedback (
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    source_run_id TEXT NOT NULL,
    rating TEXT NOT NULL CHECK (rating IN ('up', 'down')),
    reason TEXT NULL CHECK (reason IN ('wrong_facts', 'too_generic', 'unclear', 'not_relevant')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, source_run_id),
    FOREIGN KEY (user_id, source_run_id)
      REFERENCES finn_v2_runs(user_id, id) ON DELETE CASCADE,
    CHECK (rating = 'down' OR reason IS NULL)
);
"""

ROLLBACK_SQL = """
DROP TABLE IF EXISTS finn_answer_feedback;
"""
