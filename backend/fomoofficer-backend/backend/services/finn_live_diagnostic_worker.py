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
            "supersedes_response_id", "turn_contract", "conversation_id", "run_id",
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


def _server_authored_no_model(buffer: DiagnosticCallBuffer,
                              projection: dict[str, Any]) -> bool:
    """Attest one exact persisted pre-model return, never infer from zero calls."""
    if (buffer.call_count != 0 or buffer.events or buffer.incomplete is not None
            or len(buffer.decision_events) != 1):
        return False
    witness = buffer.decision_events[0]
    if (witness.get("kind") != "server_branch_witness"
            or witness.get("stage") != "pre_model_terminal"
            or witness.get("rule") != "unsupported_execution"
            or witness.get("decision_order") != 1
            or witness.get("owner_user_id") != buffer.owner_id
            or witness.get("conversation_id") != buffer.conversation_id
            or witness.get("run_id") != buffer.run_id
            or witness.get("answer_kind") != "unsupported_execution"
            or witness.get("response_id") != f"unsupported-execution-{buffer.run_id}"
            or witness.get("evaluated_predicates") != {
                "action_polarity_execute": True,
                "imperative_operation_absent": True,
                "explicit_create_request_absent": True,
                "mixed_review_capability_read_absent": True,
            }):
        return False
    terminal = projection.get("terminal") or {}
    run_response = terminal.get("response_json") or {}
    contract_projection = terminal.get("projection") or {}
    published = contract_projection.get("response") or {}
    exchange = projection.get("responses_exchange") or {}
    answer = published.get("content")
    return (
        terminal.get("run_status") == "completed"
        and contract_projection.get("terminal_status") == "completed"
        and isinstance(answer, str)
        and run_response.get("content") == answer
        and exchange.get("answer") == answer
        and exchange.get("response_id") == witness["response_id"]
        and exchange.get("answer_kind") == witness["answer_kind"]
        and exchange.get("tool_trace") == []
        and exchange.get("run_id") == buffer.run_id
        and exchange.get("conversation_id") == buffer.conversation_id
        and exchange.get("uses_previous_response") is False
        and exchange.get("response_id_reusable") is False
        and exchange.get("supersedes_response_id") is None
        and hashlib.sha256(answer.encode("utf-8")).hexdigest() == witness.get("answer_sha256")
    )


async def flush_buffer(buffer: DiagnosticCallBuffer, *, lifecycle_done: bool) -> None:
    """Best effort capture only; a missing summary means incomplete evidence."""
    from backend.infrastructure.database import async_session_factory
    from backend.services.finn_live_diagnostic_store import append_event, finalize_run
    from backend.services.finn_v2_run_service import FinnV2RunService

    recorded = 0
    recorded_decisions = 0
    incomplete = buffer.incomplete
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
    projection = None
    server_result_status = "join_unavailable"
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
            server_result_status = "projection_ready"
    except Exception:
        if incomplete is None and buffer.call_count > 0:
            incomplete = "server_projection_incomplete"
    server_no_model = (lifecycle_done and incomplete is None and projection is not None
                       and _server_authored_no_model(buffer, projection))
    if buffer.call_count == 0 and not server_no_model and incomplete is None:
        incomplete = "model_invocation_unverified"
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
    if projection is not None:
        try:
            if incomplete is None and not server_no_model and not _source_moment_output_observed(
                    projection, buffer.decision_events):
                incomplete = "source_moment_decision_unobserved"
            okay = await append_event(projection, owner_id=buffer.owner_id,
                                      conversation_id=buffer.conversation_id,
                                      run_id=buffer.run_id, lease_id=buffer.lease_id)
            if not okay:
                server_result_status = "store_rejected"
                incomplete = "capture_store_incomplete"
            else:
                server_result_status = "stored"
        except Exception:
            server_result_status = "projection_or_store_unavailable"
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
            "capture_failure_stage": buffer.incomplete_stage,
            "capture_failure_class": buffer.incomplete_class,
            "server_result_status": server_result_status,
            "measurement_route": "server_authored_no_model" if server_no_model and incomplete is None else None,
        }, owner_id=buffer.owner_id, conversation_id=buffer.conversation_id,
            run_id=buffer.run_id, lease_id=buffer.lease_id)
        if summary_written:
            await finalize_run(owner_id=buffer.owner_id,
                               conversation_id=buffer.conversation_id,
                               run_id=buffer.run_id, lease_id=buffer.lease_id,
                               complete=incomplete is None)
    except Exception:
        pass
