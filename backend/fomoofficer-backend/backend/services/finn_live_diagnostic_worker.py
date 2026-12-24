"""Private evidence flush outside the Responses call and answer path."""

from __future__ import annotations

from typing import Any

from backend.services.finn_live_diagnostic_sdk import DiagnosticCallBuffer


async def prepare_buffer(*, owner_id: int, conversation_id: str,
                         run_id: str) -> DiagnosticCallBuffer | None:
    from backend.services.finn_live_diagnostic_store import lookup_run_binding
    try:
        row = await lookup_run_binding(owner_id=owner_id,
                                       conversation_id=conversation_id, run_id=run_id)
    except Exception:
        return None
    if row is None:
        return None
    return DiagnosticCallBuffer(owner_id, conversation_id, run_id, row["lease_id"])


def _server_projection(run: Any, contract: Any) -> dict[str, Any]:
    state = dict(getattr(contract, "state_json", None) or {})
    exchange = dict(state.get("responses_exchange") or {})
    return {
        "kind": "server_result",
        "selection": {key: state.get(key) for key in (
            "initial_operation_id", "requested_mode", "canonical_target",
            "target_type", "target_source", "selector_provenance",
            "final_operation_id", "final_mode", "operation_change_reason",
            "canonical_entity_target", "canonical_target_collection",
        )},
        "responses_exchange": {key: exchange.get(key) for key in (
            "response_id", "tool_trace", "answer", "answer_kind",
            "uses_previous_response", "response_id_reusable",
            "supersedes_response_id", "turn_contract",
        )},
        "terminal": {
            "run_status": getattr(run, "status", None),
            "run_mode": getattr(run, "interaction_mode", None),
            "response_json": getattr(run, "response_json", None),
            "projection": getattr(contract, "terminal_projection_json", None),
        },
    }


async def flush_buffer(buffer: DiagnosticCallBuffer, *, lifecycle_done: bool) -> None:
    """Best effort capture only; a missing summary means incomplete evidence."""
    from backend.infrastructure.database import async_session_factory
    from backend.services.finn_live_diagnostic_store import append_event, finalize_run
    from backend.services.finn_v2_run_service import FinnV2RunService

    recorded = 0
    incomplete = buffer.incomplete
    if buffer.call_count == 0 and incomplete is None:
        # A missing SDK event cannot prove that the coach was not invoked.
        # A server-owned pre-model clarification remains visible in terminal
        # state, but its model-call coverage is conservatively incomplete.
        incomplete = "model_invocation_unverified"
    if not lifecycle_done:
        incomplete = "lifecycle_not_released"
    for event in tuple(buffer.events):
        try:
            okay = await append_event(event, owner_id=buffer.owner_id,
                                       conversation_id=buffer.conversation_id,
                                       run_id=buffer.run_id, lease_id=buffer.lease_id)
        except Exception:
            okay = False
        if not okay:
            incomplete = "capture_store_incomplete"
            break
        recorded += 1
    if incomplete is None:
        try:
            async with async_session_factory() as session:
                service = FinnV2RunService(session)
                run = await service.runs.get_by_id_for_user(
                    run_id=buffer.run_id, user_id=buffer.owner_id)
                contract = await service.runtime_contracts.get_for_run(run_id=buffer.run_id)
                if (run is None or contract is None
                        or contract.user_id != buffer.owner_id
                        or run.conversation_id != buffer.conversation_id
                        or contract.conversation_id != buffer.conversation_id):
                    raise ValueError("diagnostic_owner_join_invalid")
                projection = _server_projection(run, contract)
            okay = await append_event(projection, owner_id=buffer.owner_id,
                                      conversation_id=buffer.conversation_id,
                                      run_id=buffer.run_id, lease_id=buffer.lease_id)
            if not okay:
                incomplete = "capture_store_incomplete"
        except Exception:
            incomplete = "server_projection_incomplete"
    # This final receipt is evidence of capture completeness, never an answer
    # or publication authority. Its absence is itself an incomplete trace.
    try:
        summary_written = await append_event({
            "kind": "capture_summary", "sdk_call_count": buffer.call_count,
            "recorded_call_events": recorded,
            "status": "complete" if incomplete is None else "incomplete",
            "reason": incomplete,
        }, owner_id=buffer.owner_id, conversation_id=buffer.conversation_id,
            run_id=buffer.run_id, lease_id=buffer.lease_id)
        if summary_written:
            await finalize_run(owner_id=buffer.owner_id,
                               conversation_id=buffer.conversation_id,
                               run_id=buffer.run_id, lease_id=buffer.lease_id,
                               complete=incomplete is None)
    except Exception:
        pass
