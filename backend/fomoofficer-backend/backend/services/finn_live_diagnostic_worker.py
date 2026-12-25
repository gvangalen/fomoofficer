"""Private evidence flush outside the Responses call and answer path."""

from __future__ import annotations

import hashlib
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


def _source_moment_output_observed(projection: dict[str, Any],
                                   decisions: list[dict[str, Any]]) -> bool:
    """Only exact output links can complete this private measurement."""
    terminal = projection.get("terminal") or {}
    contract_projection = terminal.get("projection") or {}
    published = contract_projection.get("response") or {}
    if not isinstance(published, dict):
        return False
    uncertainty = published.get("uncertainty") or []
    if not isinstance(uncertainty, list):
        return False
    source_reason = "source_moment_conflicts_with_source"
    reported_reasons = (contract_projection.get("terminal_reason"),
                        contract_projection.get("error_code"),
                        (contract_projection.get("clarification") or {}).get("reason"))
    if source_reason not in uncertainty and source_reason not in reported_reasons:
        return True
    if source_reason not in uncertainty or any(
            reason not in {None, source_reason} for reason in reported_reasons):
        return False
    content = published.get("content")
    if not isinstance(content, str):
        return False
    digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
    def selected_paper_source(selection: dict[str, Any]) -> bool:
        order = selection.get("source_decision_order")
        if type(order) is not int:
            return False
        source = next((row for row in decisions if row.get("decision_order") == order), None)
        if (source is None or order >= selection.get("decision_order", 0)
                or source.get("output_answer_sha256") != digest):
            return False
        if (source.get("stage") == "paper_history_policy"
                and source.get("rule") == "policy_gate_no_temporal_comparison"
                and source.get("outcome") == "policy_gate"):
            return True
        if (source.get("stage") != "paper_history_partial"
                or source.get("rule") != "partial_current_facts"
                or source.get("outcome") != "policy_gate"
                or type(source.get("source_decision_order")) is not int):
            return False
        policy_order = source["source_decision_order"]
        return any(policy.get("decision_order") == policy_order
                   and policy_order < order
                   and policy.get("stage") == "paper_history_policy"
                   and policy.get("rule") == "policy_gate_no_temporal_comparison"
                   and policy.get("outcome") == "policy_gate"
                   and policy.get("output_answer_sha256") == source.get("answer_sha256")
                   for policy in decisions)
    def selected_verifier_source(selection: dict[str, Any]) -> bool:
        return_order = selection.get("source_decision_order")
        if type(return_order) is not int:
            return False
        returned = next((row for row in decisions
                         if row.get("decision_order") == return_order), None)
        if (returned is None or return_order >= selection.get("decision_order", 0)
                or returned.get("output_answer_sha256") != digest
                or returned.get("stage") not in {"verifier_prior_score", "verifier_current"}
                or returned.get("outcome") != "reject"
                or {"name": "verifier_return_unavailable", "result": True} not in (
                    returned.get("evaluated_predicates") or [])
                or type(returned.get("source_decision_order")) is not int):
            return False
        source_order = returned["source_decision_order"]
        return any(prior.get("decision_order") == source_order
                   and source_order < return_order
                   and prior.get("stage") == returned.get("stage")
                   and prior.get("answer_sha256") == returned.get("answer_sha256")
                   and prior.get("outcome") == "reject"
                   and prior.get("temporal_comparison_performed") is True
                   and prior.get("comparisons")
                   for prior in decisions)
    for event in decisions:
        if event.get("output_answer_sha256") != digest:
            continue
        if (event.get("stage") == "terminal_selection"
                and event.get("rule") == "selected_paper_history_policy"
                and event.get("outcome") == "policy_gate"
                and selected_paper_source(event)):
            return True
        if (event.get("stage") == "terminal_selection"
                and event.get("rule") == "selected_verifier_return"
                and event.get("outcome") == "policy_gate"
                and selected_verifier_source(event)):
            return True
    return False


async def flush_buffer(buffer: DiagnosticCallBuffer, *, lifecycle_done: bool) -> None:
    """Best effort capture only; a missing summary means incomplete evidence."""
    from backend.infrastructure.database import async_session_factory
    from backend.services.finn_live_diagnostic_store import append_event, finalize_run
    from backend.services.finn_v2_run_service import FinnV2RunService

    recorded = 0
    recorded_decisions = 0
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
    if buffer.decision_events and incomplete is None:
        try:
            okay = await append_event({
                "kind": "source_moment_decisions",
                "observations": tuple(buffer.decision_events),
            }, owner_id=buffer.owner_id, conversation_id=buffer.conversation_id,
                run_id=buffer.run_id, lease_id=buffer.lease_id)
        except Exception:
            okay = False
        if not okay:
            incomplete = "capture_store_incomplete"
        else:
            recorded_decisions = len(buffer.decision_events)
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
            if not _source_moment_output_observed(projection, buffer.decision_events):
                incomplete = "source_moment_decision_unobserved"
                raise ValueError("diagnostic_source_moment_decision_unobserved")
            okay = await append_event(projection, owner_id=buffer.owner_id,
                                      conversation_id=buffer.conversation_id,
                                      run_id=buffer.run_id, lease_id=buffer.lease_id)
            if not okay:
                incomplete = "capture_store_incomplete"
        except Exception:
            if incomplete is None:
                incomplete = "server_projection_incomplete"
    # This final receipt is evidence of capture completeness, never an answer
    # or publication authority. Its absence is itself an incomplete trace.
    try:
        summary_written = await append_event({
            "kind": "capture_summary", "sdk_call_count": buffer.call_count,
            "recorded_call_events": recorded,
            "recorded_decision_events": recorded_decisions,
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
