"""Explicit answer quality feedback, separate from preferences and trade choices."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


RATINGS = {"up", "down"}
REASONS = {"wrong_facts", "too_generic", "unclear", "not_relevant"}


class FinnAnswerFeedbackService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save(self, *, user_id: int, source_run_id: str,
                   rating: str, reason: str | None) -> dict:
        if rating not in RATINGS or (reason is not None and reason not in REASONS) \
                or (rating == "up" and reason is not None):
            raise HTTPException(422, "Ongeldige beoordeling")
        row = (await self.session.execute(text("""
            SELECT 1 FROM finn_v2_runs
            WHERE id=:run_id AND user_id=:user_id AND visibility='visible'
              AND status='completed'
              AND NULLIF(BTRIM(response_json->>'content'), '') IS NOT NULL
        """), {"run_id": source_run_id, "user_id": user_id})).first()
        if row is None:
            raise HTTPException(404, "CFO-antwoord niet gevonden")
        await self.session.execute(text("""
            INSERT INTO finn_answer_feedback (user_id, source_run_id, rating, reason)
            VALUES (:user_id, :run_id, :rating, :reason)
            ON CONFLICT (user_id, source_run_id) DO UPDATE
            SET rating=EXCLUDED.rating, reason=EXCLUDED.reason, updated_at=NOW()
        """), {"user_id": user_id, "run_id": source_run_id,
               "rating": rating, "reason": reason})
        await self.session.commit()
        return {"source_run_id": source_run_id, "rating": rating, "reason": reason}

    async def delete(self, *, user_id: int, source_run_id: str) -> dict:
        result = await self.session.execute(text("""
            DELETE FROM finn_answer_feedback
            WHERE user_id=:user_id AND source_run_id=:run_id
        """), {"user_id": user_id, "run_id": source_run_id})
        await self.session.commit()
        return {"deleted": result.rowcount > 0}
