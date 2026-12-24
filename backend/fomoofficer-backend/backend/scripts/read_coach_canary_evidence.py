"""QA-owned encrypted READ evidence; never used by product or other QA profiles."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any

from cryptography.fernet import Fernet

from backend.domain.finn_v2_read_tool_names import READ_TOOL_NAMES
from backend.domain.finn_v2_read_route_contract import read_terminal_route_predicate


MAX_CASES = 24
MAX_CASE_BYTES = 262_144
MAX_ANSWER_CHARS = 16_384
MAX_TRACE_ITEMS = 10
WORKSPACE_HINT_FIELDS = frozenset({
    "page", "bot_id", "setup_id", "strategy_id", "symbol", "quote_currency",
    "market_id", "mode", "environment", "setup_name", "setup_symbol",
    "timezone", "locale",
})
PRIVATE_KEYS = frozenset({
    "user_id", "owner_id", "owner_user_id", "qa_user_id", "build_user_id",
    "finn_qa_user_id", "userid", "ownerid", "qauserid", "builduserid",
    "email", "user_email",
    "access_token", "refresh_token", "authorization", "api_key", "secret_key",
    "password", "jwt", "bearer_token", "client_secret", "session_token",
})


class ReadCoachEvidenceError(ValueError):
    def __init__(self, code: str, *, predicate: str | None = None):
        super().__init__(code)
        self.code = code
        self.predicate = predicate if predicate in {
            "admission", "status_mode", "verifier", "provenance",
        } else None


def sanitized_case_result(result: dict[str, Any]) -> dict[str, Any]:
    """Public checkpoint: no run, conversation, target, answer or source data."""
    summary = result.get("read_evidence")
    safe_summary = (
        {key: summary[key] for key in ("ciphertext_sha256", "tool_count",
                                          "source_status", "evidence_status") if key in summary}
        if isinstance(summary, dict) else None
    )
    if safe_summary is not None and summary.get("answer_origin") in {"model_answer", "runtime_failure"}:
        safe_summary["answer_origin"] = summary["answer_origin"]
    raw_error = result.get("error_category")
    error = raw_error if isinstance(raw_error, str) and re.fullmatch(r"[a-z_]{1,64}", raw_error) else None
    terminal = result.get("terminal") or {}
    status = terminal.get("status") if isinstance(terminal, dict) else None
    if status is None:
        status = result.get("terminal_status")
    predicate = result.get("read_route_predicate")
    return {
        "case_id": result.get("case_id"),
        "case_status": result.get("case_status"),
        "terminal_status": status if status in {"completed", "clarification_required", "unavailable",
                                                 "failed", "rejected", "blocked", "downgraded"} else None,
        "read_route_predicate": predicate if predicate in {
            "admission", "status_mode", "verifier", "provenance",
        } else None,
        "error_category": error,
        "polling_sse_equal": result.get("polling_sse_equal") is True,
        "read_evidence": safe_summary,
        "fixture_action": {"mode": "read_only"},
        "read_evidence_profile": True,
    }


def public_effect_result(before: dict[str, Any], after: dict[str, Any],
                         table_count: int) -> dict[str, Any]:
    """Use private digests for comparison without exporting source fingerprints."""
    return {"unchanged": before == after, "table_count": table_count}


def manifest_contract(path: Path) -> tuple[bytes, list[dict[str, Any]]]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ReadCoachEvidenceError("qa_read_manifest_invalid") from error
    if not isinstance(payload, dict) or payload.get("public_profile_marker") != "read_coach_canary_v1":
        raise ReadCoachEvidenceError("qa_read_manifest_invalid")
    key = payload.get("evidence_key")
    cases = payload.get("cases")
    if not isinstance(key, str) or not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise ReadCoachEvidenceError("qa_read_manifest_invalid")
    try:
        Fernet(key.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as error:
        raise ReadCoachEvidenceError("qa_read_manifest_invalid") from error
    allowed = {"case_id", "message", "fixture_action", "conversation_key", "workspace_hints",
               "expected_terminal_statuses"}
    for case in cases:
        if (not isinstance(case, dict) or set(case) - allowed
                or not isinstance(case.get("case_id"), str)
                or not re.fullmatch(r"[A-Za-z0-9._-]{1,48}", case["case_id"])
                or not isinstance(case.get("message"), str)
                or not 1 <= len(case["message"]) <= 2000
                or case.get("fixture_action", "read_only") != "read_only"
                or ("conversation_key" in case and
                    (not isinstance(case["conversation_key"], str)
                     or not re.fullmatch(r"[A-Za-z0-9._-]{1,48}", case["conversation_key"])))
                or ("expected_terminal_statuses" in case and
                    (not isinstance(case["expected_terminal_statuses"], list)
                     or not 1 <= len(case["expected_terminal_statuses"]) <= 4
                     or any(status not in {"completed", "clarification_required", "unavailable"}
                            for status in case["expected_terminal_statuses"])))
                or ("workspace_hints" in case and
                    (not isinstance(case["workspace_hints"], dict)
                     or set(case["workspace_hints"]) - WORKSPACE_HINT_FIELDS
                     or any(isinstance(value, bool) or not isinstance(value, (str, int))
                            or len(str(value)) > 160
                            for value in case["workspace_hints"].values())
                     or len(json.dumps(case["workspace_hints"])) > 2048))):
            raise ReadCoachEvidenceError("qa_read_manifest_invalid")
    case_ids = [case["case_id"] for case in cases]
    if len(set(case_ids)) != len(case_ids):
        raise ReadCoachEvidenceError("qa_read_manifest_invalid")
    return key.encode("ascii"), cases


def _strip_explicit_private_fields(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _strip_explicit_private_fields(item) for key, item in value.items()
                if isinstance(key, str) and key.casefold() not in PRIVATE_KEYS}
    if isinstance(value, list):
        return [_strip_explicit_private_fields(item) for item in value]
    return value


def _privacy_check(answer: str, trace: list[dict[str, Any]], owner_id: int,
                   secrets: tuple[str, ...], protected_ids: tuple[int, ...]) -> list[dict[str, Any]]:
    clean_trace = _strip_explicit_private_fields(trace)
    source = json.dumps(clean_trace, ensure_ascii=False, separators=(",", ":"))
    combined = answer + "\n" + source
    if (any(re.search(rf"(?<!\d){candidate}(?!\d)", combined)
            for candidate in {owner_id, *protected_ids})
            or re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", combined)
            or re.search(r"\bBearer\s+\S+|\bsk-[A-Za-z0-9_-]{8,}", combined)
            or any(secret and secret in combined for secret in secrets)):
        raise ReadCoachEvidenceError("qa_read_evidence_privacy")
    return clean_trace


class EncryptedReadEvidence:
    def __init__(self, *, path: Path, key: bytes, owner_id: int,
                 secrets: tuple[str, ...] = (), protected_ids: tuple[int, ...] = ()):
        self.path = path
        self.fernet = Fernet(key)
        self.owner_id = owner_id
        self.secrets = secrets
        self.protected_ids = protected_ids
        self.count = 0
        fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        self.handle = os.fdopen(fd, "wb")

    def close(self) -> None:
        self.handle.close()

    def append(self, *, case_id: str, terminal: dict[str, Any],
               sse_terminal: dict[str, Any],
               tool_trace: list[dict[str, Any]], read_admission=None,
               phase_probe=None) -> dict[str, Any]:
        if phase_probe:
            phase_probe("evidence_guard")
        if self.count >= MAX_CASES or not isinstance(tool_trace, list) or len(tool_trace) > MAX_TRACE_ITEMS:
            raise ReadCoachEvidenceError("qa_read_evidence_bound")
        if any(not isinstance(item, dict) or item.get("name") not in READ_TOOL_NAMES
               or item.get("operation_id") is not None for item in tool_trace):
            raise ReadCoachEvidenceError("qa_read_evidence_action_boundary")
        response = terminal.get("response") if isinstance(terminal.get("response"), dict) else {}
        runtime = terminal.get("runtime_trace") if isinstance(terminal.get("runtime_trace"), dict) else {}
        predicate = read_terminal_route_predicate(
            terminal, read_admission, user_id=self.owner_id)
        if predicate is not None:
            raise ReadCoachEvidenceError("qa_read_evidence_route_unverified", predicate=predicate)
        if (response.get("proposal_id") or response.get("confirmation_required") is True
                or runtime.get("initial_operation_id") or runtime.get("final_operation_id")):
            raise ReadCoachEvidenceError("qa_read_evidence_action_boundary")
        source_status = (
            "completed_read" if any(item.get("status") == "completed" for item in tool_trace)
            else "no_completed_read"
        )
        answer_origin = (
            "runtime_failure" if terminal.get("status") in {"unavailable", "failed"}
            else "model_answer"
        )
        answer = response.get("content")
        if not isinstance(answer, str) or len(answer) > MAX_ANSWER_CHARS:
            raise ReadCoachEvidenceError("qa_read_evidence_bound")
        sse_response = sse_terminal.get("response") if isinstance(sse_terminal, dict) else None
        sse_runtime = sse_terminal.get("runtime_trace") if isinstance(sse_terminal, dict) else None
        if (not isinstance(sse_response, dict)
                or not isinstance(sse_runtime, dict)
                or not terminal.get("run_id")
                or not terminal.get("conversation_id")
                or sse_terminal.get("run_id") != terminal.get("run_id")
                or sse_terminal.get("conversation_id") != terminal.get("conversation_id")
                or sse_terminal.get("status") != terminal.get("status")
                or sse_response.get("content") != answer
                or any(sse_response.get(field) != response.get(field)
                       for field in ("mode", "proposal_id", "confirmation_required",
                                     "verifier_status", "reasoning_provenance"))
                or any(sse_runtime.get(field) != runtime.get(field)
                       for field in ("initial_operation_id", "final_operation_id",
                                     "contract_id", "contract_revision"))):
            raise ReadCoachEvidenceError("qa_read_evidence_transport_mismatch")
        if phase_probe:
            phase_probe("privacy")
        clean_trace = _privacy_check(answer, tool_trace, self.owner_id,
                                     self.secrets, self.protected_ids)
        payload = {"case_id": case_id, "answer": answer, "tool_trace": clean_trace,
                   "terminal_status": terminal.get("status"),
                   "verifier_status": response.get("verifier_status"),
                   "source_status": source_status,
                   "answer_origin": answer_origin,
                   "get_sse_answer_equal": True}
        if phase_probe:
            phase_probe("encode")
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"),
                         allow_nan=False).encode("utf-8")
        if len(raw) > MAX_CASE_BYTES:
            raise ReadCoachEvidenceError("qa_read_evidence_bound")
        if phase_probe:
            phase_probe("encrypt")
        encrypted = self.fernet.encrypt(raw)
        if phase_probe:
            phase_probe("write")
        self.handle.write(encrypted + b"\n")
        self.handle.flush()
        os.fsync(self.handle.fileno())
        self.count += 1
        return {"ciphertext_sha256": hashlib.sha256(encrypted).hexdigest(),
                "tool_count": len(clean_trace), "source_status": source_status,
                "answer_origin": answer_origin,
                "evidence_status": "encrypted"}
