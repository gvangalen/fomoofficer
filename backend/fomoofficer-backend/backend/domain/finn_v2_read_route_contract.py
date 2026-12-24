"""Small, side-effect-free contract for an admitted owner-bound READ turn."""

READ_ROUTE_VERSION = 1
READ_ROUTE_SOURCES = frozenset({"local_data_only_read", "production_qa_read_canary"})
READ_TERMINAL_MODES = {
    "completed": "READ",
    "clarification_required": "CLARIFICATION",
    "unavailable": "UNAVAILABLE",
    "failed": "UNAVAILABLE",
}


def read_admission_matches(admission, *, run_id, conversation_id, user_id, source=None):
    if (not isinstance(run_id, str) or not run_id
            or not isinstance(conversation_id, str) or not conversation_id
            or type(user_id) is not int or user_id < 1):
        return False
    if not isinstance(admission, dict) or set(admission) != {
        "version", "run_id", "conversation_id", "user_id", "route_source",
    }:
        return False
    return (
        type(admission["version"]) is int and admission["version"] == READ_ROUTE_VERSION
        and isinstance(admission["run_id"], str) and admission["run_id"] == run_id
        and isinstance(admission["conversation_id"], str)
        and admission["conversation_id"] == conversation_id
        and type(admission["user_id"]) is int and admission["user_id"] == user_id
        and isinstance(admission["route_source"], str)
        and admission["route_source"] in READ_ROUTE_SOURCES
        and (source is None or admission["route_source"] == source)
    )


def read_terminal_route_predicate(terminal, admission, *, user_id):
    """Return a fixed failed predicate, or None for one admitted READ result."""
    if not isinstance(terminal, dict):
        return "status_mode"
    if not read_admission_matches(admission, run_id=terminal.get("run_id"),
            conversation_id=terminal.get("conversation_id"), user_id=user_id,
            source="production_qa_read_canary"):
        return "admission"
    status = terminal.get("status")
    response = terminal.get("response")
    runtime = terminal.get("runtime_trace")
    if not isinstance(response, dict) or not isinstance(runtime, dict):
        return "status_mode"
    mode = READ_TERMINAL_MODES.get(status) if isinstance(status, str) else None
    if (mode is None or response.get("mode") != mode
            or terminal.get("mode") != mode
            or response.get("response_source") != "v2_runtime"
            or runtime.get("terminal_status") != status
            or runtime.get("final_mode") != mode):
        return "status_mode"
    if response.get("verifier_status") != "not_run":
        return "verifier"
    provenance = response.get("reasoning_provenance")
    if not isinstance(provenance, dict):
        return "provenance"
    if status in {"completed", "clarification_required"}:
        if (provenance.get("reasoning_source") != "production_qa_read_canary"
                or provenance.get("read_coach_qa_canary") is not True):
            return "provenance"
    elif (provenance.get("reasoning_source") != "runtime_failure"
            or provenance.get("selected_read_route") != "production_qa_read_canary"
            or provenance.get("answer_origin") != "runtime_failure"
            or provenance.get("read_coach_qa_canary") is True):
        return "provenance"
    return None
