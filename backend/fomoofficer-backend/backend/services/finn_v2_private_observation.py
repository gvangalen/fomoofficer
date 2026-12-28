"""Bounded owner-run-private observations; never a model or public authority.

Only serialized tool output and visible model text are accepted. Provider
reasoning, HTTP metadata, prompts and credentials are deliberately not inputs.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib

PRIVATE_COACH_AUDIT_KEY = "_private_coach_audit"
MAX_EVENTS = 64
MAX_EVENT_BYTES = 65536
MAX_RUN_BYTES = 262144
KINDS = {"tool_model_view", "model_draft", "terminal_decision", "tool_validation_failure",
         "provider_completion"}
META_KEYS = {"provider_response_id", "call_id", "tool_name", "model", "round_index",
             "status", "reason", "mode", "text_extraction"}


def append_private_observation(state: dict, event: dict) -> dict:
    """Append bounded immutable event data without changing public revisions."""
    if event.get("kind") not in KINDS or not isinstance(event.get("content"), str):
        raise ValueError("private_coach_observation_invalid")
    updated = deepcopy(state)
    audit = deepcopy(updated.get(PRIVATE_COACH_AUDIT_KEY) or {
        "version": 1, "events": [], "retained_bytes": 0, "dropped_events": 0,
    })
    if len(audit["events"]) >= MAX_EVENTS:
        audit["dropped_events"] += 1
    else:
        data = event["content"].encode("utf-8")
        retained = len(data) <= MAX_EVENT_BYTES and audit["retained_bytes"] + len(data) <= MAX_RUN_BYTES
        record = {"sequence": len(audit["events"]) + 1, "kind": event["kind"],
                  "sha256": hashlib.sha256(data).hexdigest(), "byte_length": len(data),
                  "content_retained": retained,
                  "metadata": {k: v for k, v in (event.get("metadata") or {}).items()
                               if k in META_KEYS and isinstance(v, (str, int, bool, type(None)))}}
        if retained:
            record["content"] = event["content"]
            audit["retained_bytes"] += len(data)
        else:
            record["view_not_retained"] = "private_audit_size_limit"
        audit["events"].append(record)
    updated[PRIVATE_COACH_AUDIT_KEY] = audit
    return updated


def private_response_observer(session_factory, *, run_id: str, user_id: int):
    """Bind only trusted server identity; no caller or model owner override."""
    if not callable(session_factory) or not run_id or type(user_id) is not int or user_id < 1:
        return None

    async def observe(event: dict) -> None:
        from backend.infrastructure.repositories.finn_v2_runtime_contract_repository import FinnV2RuntimeContractRepository
        async with session_factory() as session:
            await FinnV2RuntimeContractRepository(session).record_private_coach_observation(
                run_id=run_id, user_id=user_id, event=event)
            await session.commit()
    return observe
