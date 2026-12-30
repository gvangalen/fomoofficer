"""Shared write protection. Call after locking the owner and linked rules."""
import os
from enum import Enum

from fastapi import HTTPException
from sqlalchemy import text


class PlanWrite(str, Enum):
    DRAFT = "DRAFT"
    EDIT = "EDIT"
    COPY = "COPY"


def may_copy_plan(user_id: int) -> bool:
    """Only the current authenticated owner can enter the bounded copy rollout."""
    if type(user_id) is not int or user_id < 1:
        return False
    env = os.getenv("APP_ENV", "").strip().casefold()
    selection = os.getenv("PLAN_COPY_WRITERS", "").strip()
    if env in {"local_finn", "test", "development"}:
        return os.getenv("PLAN_COPY_WRITERS", "all").strip().lower() == "all" or str(user_id) in {
            part.strip() for part in selection.split(",") if part.strip().isdigit()
        }
    if env != "production" or selection != "qa_only":
        return False
    owner = os.getenv("PLAN_COPY_REVIEW_OWNER", "").strip()
    return owner.isascii() and owner.isdecimal() and owner == str(user_id) and user_id <= 2147483647


def require_plan_write(operation: PlanWrite, user_id: int):
    """The rollout can restrict writes without breaking reads or replay.

    An owner is always the authenticated principal, never taken from the body.
    New copies require an explicit cohort in release environments.
    Existing draft/edit permissions can be restricted independently.
    """
    if operation == PlanWrite.COPY:
        if may_copy_plan(user_id):
            return
    else:
        selection = os.getenv(f"PLAN_{operation.value}_WRITERS", "all")
        if selection.strip().lower() == "all" or str(user_id) in {
            key.strip() for key in selection.split(",") if key.strip().isdigit()
        }:
            return
    raise HTTPException(403, "Deze planhandeling is voor dit account uitgeschakeld.")


async def require_unused_plan(session, setup_id: int, strategy_id: int | None):
    blocked = await session.execute(text("""
        SELECT EXISTS(SELECT 1 FROM bot_configs WHERE strategy_id=:strategy)
            OR EXISTS(SELECT 1 FROM bot_decisions
                      WHERE setup_id=:setup OR strategy_id=:strategy)
            OR EXISTS(SELECT 1 FROM active_strategy_snapshot
                      WHERE setup_id=:setup OR strategy_id=:strategy)
    """), {"setup": setup_id, "strategy": strategy_id})
    if blocked.scalar_one():
        raise HTTPException(409, "Dit plan heeft een bot of historie. Maak een afzonderlijk plan.")
