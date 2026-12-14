"""Answer feedback is owner-scoped and never writes a trading preference."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException

from backend.services.finn_answer_feedback_service import FinnAnswerFeedbackService


def make_session(run_exists=True):
    result = SimpleNamespace(first=lambda: (1,) if run_exists else None)
    db = SimpleNamespace(execute=AsyncMock(return_value=result), commit=AsyncMock())
    return db


def test_feedback_requires_a_visible_completed_answer_owned_by_user():
    db = make_session(False)
    with pytest.raises(HTTPException) as error:
        asyncio.run(FinnAnswerFeedbackService(db).save(
            user_id=7, source_run_id="finn-v2-run-123", rating="down", reason="wrong_facts",
        ))
    assert error.value.status_code == 404
    assert db.execute.await_count == 1
    query, params = db.execute.await_args.args
    assert "user_id=:user_id" in str(query)
    assert "visibility='visible'" in str(query)
    assert "status='completed'" in str(query)
    assert params == {"run_id": "finn-v2-run-123", "user_id": 7}
    db.commit.assert_not_awaited()


def test_feedback_saves_only_rating_and_optional_reason():
    db = make_session()
    saved = asyncio.run(FinnAnswerFeedbackService(db).save(
        user_id=7, source_run_id="finn-v2-run-123", rating="down", reason="too_generic",
    ))
    assert saved == {"source_run_id": "finn-v2-run-123", "rating": "down", "reason": "too_generic"}
    assert db.execute.await_count == 2
    query, params = db.execute.await_args.args
    assert "INSERT INTO finn_answer_feedback" in str(query)
    assert "ON CONFLICT (user_id, source_run_id)" in str(query)
    assert params == {"user_id": 7, "run_id": "finn-v2-run-123",
                      "rating": "down", "reason": "too_generic"}
    db.commit.assert_awaited_once()


def test_positive_rating_cannot_carry_a_negative_reason():
    db = make_session()
    with pytest.raises(HTTPException) as error:
        asyncio.run(FinnAnswerFeedbackService(db).save(
            user_id=7, source_run_id="finn-v2-run-123", rating="up", reason="unclear",
        ))
    assert error.value.status_code == 422
    db.execute.assert_not_awaited()


def test_delete_is_scoped_to_owner_and_run():
    db = make_session()
    db.execute.return_value = SimpleNamespace(rowcount=1)
    result = asyncio.run(FinnAnswerFeedbackService(db).delete(
        user_id=7, source_run_id="finn-v2-run-123",
    ))
    assert result == {"deleted": True}
    query, params = db.execute.await_args.args
    assert "DELETE FROM finn_answer_feedback" in str(query)
    assert params == {"user_id": 7, "run_id": "finn-v2-run-123"}
    db.commit.assert_awaited_once()
