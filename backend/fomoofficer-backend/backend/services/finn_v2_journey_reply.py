"""A clicked coaching question is a reference for a draft, never execution consent."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import hmac
import json
import os

from typing import Any

MAX_REPLY_AGE_SECONDS = 900


def issue_reply(*, user_id: int, conversation_id: str, execution_id: str, completed_at: datetime,
                operation: str, step: dict[str, Any], language: str = "nl") -> dict[str, str] | None:
    """Sign only eligible replies from the confirmed-write response.

    The capability is intentionally narrow. No target, bot mode, budget or
    free-form instruction is accepted from a UI payload.
    """
    if not conversation_id or not execution_id or not isinstance(completed_at, datetime):
        return None
    if (operation, step.get("step")) not in {
        ("create_setup", "strategy"), ("create_strategy", "paper"),
    }:
        return None
    # Match the owner re-read contract. Never project optional client facts
    # into the model, publication or confirmation/approval token domain.
    pair = step.get("pair")
    parent = step.get("setup_id")
    strategy = step.get("strategy_id")
    if (type(parent) is not int or parent < 1 or not pair or not isinstance(pair, str)
            or (operation == "create_setup" and strategy is not None)
            or (operation == "create_strategy" and (type(strategy) is not int or strategy <= 0))):
        return None
    secret = (os.getenv("FINN_V2_CONFIRMATION_SECRET") or os.getenv("JWT_SECRET_KEY")
              or os.getenv("ENCRYPTION_KEY") or "").strip()
    if not secret:
        return None
    if completed_at.tzinfo is None:
        completed_at = completed_at.replace(tzinfo=timezone.utc)
    answer = "yes" if language == "en" else "ja"
    body = json.dumps([
        "finn-journey-draft-reply-v1", user_id, conversation_id, execution_id,
        int(completed_at.timestamp()), operation, step["step"], parent, strategy, pair, answer,
    ], ensure_ascii=True, separators=(",", ":")).encode()
    return {"step": step["step"], "answer": answer, "key": hmac.digest(secret.encode(), body, hashlib.sha256).hex()}


def verified_reply(*, run, preceding, reference) -> bool:
    """Rebuild from the directly preceding owner contract, not model inputs."""
    reply = (getattr(run, "client_context_json", None) or {}).get("journey_reply")
    if (not isinstance(reply, dict) or set(reply) != {"step", "key", "answer"}
            or reply.get("answer") != getattr(run, "message", None)
            or reply.get("step") not in ("strategy", "paper")
            or type(reply.get("key")) is not str or len(reply["key"]) != 64
            or not reply["key"].isascii() or not reference or not preceding):
        return False
    saved = (getattr(preceding, "state_json", None) or {}).get("action_result")
    if not isinstance(saved, dict) or not saved.get("execution_id"):
        return False
    facts = reference["facts"]
    try:
        completed = datetime.fromisoformat(str(saved.get("created_at")).replace("Z", "+00:00"))
    except ValueError:
        return False
    if completed.tzinfo is None:
        return False
    if not 0 <= (datetime.now(timezone.utc) - completed).total_seconds() < MAX_REPLY_AGE_SECONDS:
        return False
    expected = issue_reply(
        user_id=run.user_id, conversation_id=run.conversation_id,
        execution_id=saved["execution_id"], completed_at=completed,
        language="en" if reply["answer"] == "yes" else "nl",
        operation=facts["succeeded_operation"],
        step={"step": facts["available_next_step"], "pair": facts["saved_pair"],
              "setup_id": reference["setup_id"], "strategy_id": reference["strategy_id"]},
    )
    return bool(expected and expected["answer"] == run.message and expected["step"] == reply["step"]
                and hmac.compare_digest(expected["key"], reply["key"]))
