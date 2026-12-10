"""Allow append-only exact-market Live assessments beside daily Paper decisions."""

SQL = """
ALTER TABLE bot_decisions DROP CONSTRAINT IF EXISTS bot_decisions_kind_valid;
ALTER TABLE bot_decisions ADD CONSTRAINT bot_decisions_kind_valid
    CHECK (decision_kind IN ('assessment', 'paper_exit', 'live_manual_assessment'));
"""
