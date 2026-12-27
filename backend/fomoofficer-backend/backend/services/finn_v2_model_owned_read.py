"""Server-owned admission for publishing an ordinary model-led READ answer.

This certifies a route and its tool capabilities, never the truth of free prose.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Any

from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCatalog, FinnResponsesToolError



def _fingerprint(value: Any) -> str:
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                             default=str, separators=(",", ":")).encode()).hexdigest()


@dataclass(frozen=True)
class ModelOwnedReadAdmission:
    run_id: str
    user_id: int
    response_id: str
    text_sha256: str
    trace_sha256: str
    quality_outcome: str = "unknown"
    source_count: int = 0

    def private_measurement(self) -> dict[str, Any]:
        return {"measurement_only": True, "outcome": self.quality_outcome,
                "source_count": self.source_count}

    def matches(self, *, run_id: str, user_id: int, response: Any) -> bool:
        return (self.run_id == run_id and self.user_id == user_id
                and self.response_id == getattr(response, "response_id", None)
                and self.text_sha256 == _fingerprint(getattr(response, "text", None))
                and self.trace_sha256 == _fingerprint(getattr(response, "tool_trace", None)))

    def matches_exchange(self, *, run_id: str, user_id: int, response_id: str,
                         text: str, trace: Any) -> bool:
        return (self.run_id == run_id and self.user_id == user_id
                and self.response_id == response_id
                and self.text_sha256 == _fingerprint(text)
                and self.trace_sha256 == _fingerprint(tuple(trace)))


def admit_model_owned_read(*, run_id: str, user_id: int, response: Any,
                           catalog: FinnResponsesToolCatalog, read_only: bool,
                           selected_proposal: bool, pending_operation: bool,
                           explicit_operation: bool, open_draft: bool,
                           quality_outcome: str = "unknown") -> ModelOwnedReadAdmission | None:
    """Admit only READ/EVAL evidence and inert, denied proposal attempts."""
    if (not read_only or selected_proposal or pending_operation or explicit_operation
            or open_draft or type(user_id) is not int or user_id <= 0
            or not isinstance(run_id, str) or not run_id
            or not getattr(response, "model_led_coach", False)
            or getattr(response, "answer_kind", None) != "free_text"
            or not isinstance(getattr(response, "text", None), str)
            or not response.text.strip()
            or not isinstance(getattr(response, "response_id", None), str)
            or not response.response_id):
        return None
    trace = getattr(response, "tool_trace", None)
    # A source-free explanation is still an ordinary READ. The empty trace
    # proves no owner facts were fetched; it never certifies factual prose.
    if not isinstance(trace, tuple):
        return None
    for item in trace:
        if not isinstance(item, dict):
            return None
        name = item.get("name")
        read_source = name in catalog.read_tools or name in {
            "get_open_dca_draft", "get_open_plan_draft"}
        evaluation_source = name in catalog.evaluation_contracts
        if catalog.is_proposal_tool(name):
            # A rejected proposal is diagnostic trace, never a draft or an
            # action result. Main may continue with READ after this denial.
            output = item.get("result")
            if (not isinstance(item.get("arguments"), dict)
                    or item.get("status") != "unavailable"
                    or not isinstance(output, dict)
                    or output.get("reason") not in {
                        "proposal_action_not_in_shared_scope",
                        "proposal_user_change_unverified",
                        "proposal_operation_mismatch",
                        "proposal_model_change_unverified",
                        "proposal_owner_target_unavailable",
                        "proposal_owner_target_unverified",
                        "proposal_state_unavailable",
                        "proposal_state_identity_mismatch",
                    }
                    or any(output.get(key) is not None for key in (
                        "operation_id", "proposal_id", "evaluation_operation_id",
                    )) or output.get("confirmation_required") is True):
                return None
            try:
                denied_call = catalog.validate(name, item["arguments"])
            except (FinnResponsesToolError, ValueError, TypeError):
                return None
            if denied_call.operation_id not in {
                "update_setup", "update_strategy", "update_bot",
            }:
                return None
            continue
        if not (read_source or evaluation_source):
            return None
        if not isinstance(item.get("arguments"), dict):
            return None
        try:
            validated = catalog.validate(name, item["arguments"])
        except (FinnResponsesToolError, ValueError, TypeError):
            return None
        if (validated.operation_id is not None
                or (not validated.read_tools and name not in {
                    "get_open_dca_draft", "get_open_plan_draft"})
                or item.get("status") not in {
                    "completed", "unavailable", "partial", "error", "unsupported",
                }):
            return None
        if evaluation_source:
            contract = catalog.evaluation_contracts[name]
            if (contract.mode != "EVALUATE" or validated.evaluation_operation_id != name
                    or tuple(validated.read_tools) != tuple(contract.tool_names)):
                return None
        elif validated.evaluation_operation_id is not None:
            return None
        output = item.get("result")
        if (not isinstance(output, dict) or any(output.get(key) is not None for key in (
                "operation_id", "proposal_id"))
                or output.get("confirmation_required") is True):
            return None
        if evaluation_source:
            if output.get("evaluation_operation_id") != name:
                return None
            if output.get("assessment_status") not in {
                    "insufficient_evidence", "evidence_collected_not_yet_judged"}:
                return None
            missing = output.get("missing_required_scopes")
            if (not isinstance(missing, list) or any(
                    not isinstance(scope, str) or scope not in contract.required_scopes
                    for scope in missing)):
                return None
        elif output.get("evaluation_operation_id") is not None:
            return None
    if quality_outcome not in {"would_flag", "no_flag", "unknown"}:
        return None
    source_count = 0
    for item in trace:
        rows = item["result"].get("results")
        if (isinstance(rows, list) and any(
                isinstance(row, dict) and row.get("status") == "completed"
                for row in rows[:64])):
            source_count += 1
    return ModelOwnedReadAdmission(
        run_id, user_id, response.response_id,
        _fingerprint(response.text), _fingerprint(trace), quality_outcome, source_count,
    )


def shadow_read_quality(*, message: str, response: Any) -> str:
    """A bounded legacy quality signal, never publication authority.

    Existing score/source parsers are intentionally used as *warnings*. Their
    false positives cannot rewrite a coach answer or become a verified claim.
    No model, source or persistence call occurs here.
    """
    try:
        text = response.text
        trace = response.tool_trace
        if (not isinstance(message, str) or len(message) > 4000
                or not isinstance(text, str) or len(text) > 6000
                or not isinstance(trace, tuple) or len(trace) > 10):
            return "unknown"
        evidence = tuple(
            row for call in trace if isinstance(call, dict)
            for row in (call.get("result") or {}).get("results") or []
            if isinstance(row, dict)
        )
        if len(evidence) > 80:
            return "unknown"
        if any((call.get("result") or {}).get("reason") in {
                "native_read_asset_mismatch", "native_read_pair_mismatch",
                "native_read_environment_mismatch",
            } for call in trace if isinstance(call, dict)):
            return "would_flag"
        if not any(row.get("scope") == "read_asset_scores" for row in evidence):
            return "unknown"
        from backend.services.finn_v2_source_moment_claims import (
            requested_score_pair_supported, score_snapshot_claims_supported,
        )
        pair_supported = requested_score_pair_supported(text, evidence, question=message)
        snapshot_supported = score_snapshot_claims_supported(text, evidence)
        return "no_flag" if pair_supported and snapshot_supported else "would_flag"
    except Exception:
        return "unknown"
