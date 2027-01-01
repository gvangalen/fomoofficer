"""Passive, per-run capture of visible Responses SDK calls.

No hidden reasoning item, provider header, credential or SDK object is retained.
The original call receives the original keyword arguments and its result is
returned unchanged. Durable encrypted writes happen outside this proxy.
"""

from __future__ import annotations

import json
import hashlib
import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, field
from functools import wraps
from typing import Any, Callable, Iterator


MAX_CALLS = 32
MAX_EVENT_BYTES = 512 * 1024
MAX_BUFFER_BYTES = 2 * 1024 * 1024
MAX_DECISIONS = 64
MAX_DECISION_BYTES = 128 * 1024
REQUEST_KEYS = frozenset({
    "model", "instructions", "input", "tools", "text", "tool_choice",
    "previous_response_id", "parallel_tool_calls", "reasoning",
    "max_output_tokens", "store", "temperature", "top_p", "truncation",
    "include", "service_tier", "stream", "background",
})
FORBIDDEN_KEYS = frozenset({
    "encrypted_content", "authorization", "api_key", "headers", "cookie",
    "secret", "token", "reasoning_text", "reasoning_summary",
})
_CREDENTIAL = re.compile(
    r"(?<![A-Za-z0-9_-])(?:Bearer\s+\S{12,}|sk-[A-Za-z0-9_-]{16,}|"
    r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})",
    re.IGNORECASE,
)
_CURRENT: ContextVar["DiagnosticCallBuffer | None"] = ContextVar(
    "finn_live_diagnostic_sdk_buffer", default=None)
_PURPOSE: ContextVar[str] = ContextVar("finn_live_diagnostic_sdk_purpose", default="unclassified")

_CAPTURE_ERROR_CLASSES = {
    "diagnostic_private_field_excluded": "private_field_denied",
    "diagnostic_credential_excluded": "private_value_denied",
    "diagnostic_public_generation_invalid": "public_metadata_invalid",
    "diagnostic_duplicate_json_key": "duplicate_json_denied",
    "diagnostic_tool_output_shape_invalid": "tool_output_shape_denied",
    "diagnostic_nonjson_value": "nonjson_value_denied",
    "diagnostic_nested_json_over_budget": "nested_json_budget",
    "diagnostic_event_over_budget": "event_byte_budget",
    "diagnostic_buffer_over_budget": "buffer_byte_budget",
    "diagnostic_decision_over_budget": "decision_budget",
    "diagnostic_decision_stage_invalid": "decision_contract_denied",
    "diagnostic_decision_outcome_invalid": "decision_contract_denied",
    "diagnostic_decision_candidates_invalid": "decision_contract_denied",
}


def _capture_error_class(exc: Exception) -> str:
    # Compare against fixed internal codes. Never retain exception text or a field path.
    return (_CAPTURE_ERROR_CLASSES.get(str(exc), "serialization_unavailable")
            if type(exc) is ValueError else "serialization_unavailable")


@dataclass
class _CaptureWorkBudget:
    # Parsing up to eight encoded JSON layers remains bounded by the event
    # byte ceiling. A count of tiny nodes cannot reject an otherwise bounded
    # public READ frame merely because it has many indicator rows.
    remaining: int = MAX_EVENT_BYTES * 8

    def charge(self, units: int = 1) -> None:
        self.remaining -= units
        if self.remaining < 0:
            raise ValueError("diagnostic_nested_json_over_budget")


def _private_key(key: str) -> bool:
    normalized = re.sub(r"[^a-z0-9]", "", key.casefold())
    if normalized in {"tokencount", "inputtokencount", "outputtokencount",
                      "maxoutputtokens"}:
        return False
    return (
        key.casefold() in FORBIDDEN_KEYS
        or normalized in {"auth", "authorization", "headers", "cookie", "cookies", "authsid", "sid",
                          "jwt", "idtoken", "encryptedcontent", "reasoningtext",
                          "reasoningsummary"}
        or normalized.startswith(("cookie", "bearer"))
        or any(fragment in normalized for fragment in (
            "password", "secret", "credential", "privatekey", "apikey",
            "authorization", "authentication", "authsid", "bearer", "jwt",
            "cookie", "otpcode", "authheader",
            "accesstoken", "refreshtoken", "authtoken", "sessiontoken", "idtoken",
        ))
        or normalized.startswith("token")
        or normalized.endswith(("token", "password", "secret", "credential",
                                "apikey", "privatekey"))
    )


_ASSIGNED_KEY = re.compile(r"[\"']?([A-Za-z][A-Za-z0-9_-]{0,80})[\"']?\s*[:=]")
_PRIVATE_TEXT_LABEL = re.compile(
    r"(?i)(?:access[_-]?token|refresh[_-]?token|authorization|password|"
    r"api[_-]?key|client[_-]?secret|cookie|otp(?:[_-]|\b)|"
    r"credential(?:[_-]|\b)|secret(?:[_-]|\b))"
)


def _private_assignment_in_text(value: str, *, work: _CaptureWorkBudget | None = None) -> bool:
    # Tool arguments and tool results are often JSON *strings*. Check that
    # capture copy as data without altering the provider's original string.
    work = work or _CaptureWorkBudget()

    def bounded_node() -> None:
        work.charge()

    def contains_private_key(node: Any, encoding_depth: int, structural_depth: int) -> bool:
        bounded_node()
        if structural_depth > 64:
            raise ValueError("diagnostic_nested_json_over_budget")
        if isinstance(node, dict):
            return any(_private_key(str(key)) or contains_private_key(
                child, encoding_depth, structural_depth + 1)
                       for key, child in node.items())
        if isinstance(node, list):
            return any(contains_private_key(child, encoding_depth, structural_depth + 1)
                       for child in node)
        if isinstance(node, str):
            return scan_text(node, encoding_depth, structural_depth + 1)
        return False

    def scan_text(current: str, encoding_depth: int, structural_depth: int) -> bool:
        bounded_node()
        byte_count = len(current.encode("utf-8"))
        if byte_count > MAX_EVENT_BYTES:
            raise ValueError("diagnostic_event_over_budget")
        work.charge(byte_count * 2)
        if _PRIVATE_TEXT_LABEL.search(current):
            return True
        # A malformed or prefixed tool-result string may still contain JSON
        # assignment syntax with escaped quotes. Inspect only a bounded copy.
        marker_view = current
        for _ in range(8):
            if '\\"' not in marker_view:
                break
            work.charge(len(marker_view.encode("utf-8")))
            marker_view = marker_view.replace('\\"', '"')
        if '\\"' in marker_view:
            raise ValueError("diagnostic_nested_json_over_budget")
        if any(_private_key(match.group(1)) for match in _ASSIGNED_KEY.finditer(marker_view)):
            return True
        if not current.lstrip().startswith(("{", "[", '"')):
            return False
        if encoding_depth >= 8:
            raise ValueError("diagnostic_nested_json_over_budget")
        work.charge(byte_count)
        try:
            parsed = json.loads(current)
        except (ValueError, TypeError):
            return False
        if parsed == current:
            return False
        return contains_private_key(parsed, encoding_depth + 1, structural_depth)

    return scan_text(value, 0, 0)


def _public_generation_at_result(result: Any, suffix: tuple[Any, ...]) -> bool:
    """The two typed public DTO locations, including a saved report portfolio."""
    if not isinstance(result, dict):
        return False
    if (result.get("scope") == "read_portfolio" and len(suffix) == 3
            and suffix[0] == "data" and suffix[1] in {"bots", "broker_accounts"}
            and type(suffix[2]) is int):
        return True
    if (result.get("scope") != "read_latest_report" or len(suffix) != 7
            or suffix[:4] != ("data", "score_source_snapshot", "report_v2", "portfolio")
            or suffix[4] not in {"paper", "live"}
            or suffix[5] not in {"bots", "broker_accounts"}
            or type(suffix[6]) is not int):
        return False
    data = result.get("data")
    if not isinstance(data, dict) or data.get("report_type") != "daily_reports":
        return False
    snapshot = data.get("score_source_snapshot")
    report_v2 = snapshot.get("report_v2") if isinstance(snapshot, dict) else None
    if (not isinstance(report_v2, dict) or type(report_v2.get("version")) is not int
            or report_v2["version"] != 2 or report_v2.get("environment") != suffix[4]):
        return False
    portfolio = report_v2.get("portfolio")
    environment = portfolio.get(suffix[4]) if isinstance(portfolio, dict) else None
    return isinstance(environment, dict) and environment.get("environment") == suffix[4]


def _public_portfolio_output(value: str, *, forbidden_values: tuple[str, ...],
                             work: _CaptureWorkBudget | None = None) -> None:
    """Validate the two public portfolio generation fields in a tool JSON string.

    This only admits a capture copy. The original string is returned to the
    provider unchanged and no field is promoted into an auth credential.
    """
    if len(value.encode("utf-8")) > MAX_EVENT_BYTES:
        raise ValueError("diagnostic_event_over_budget")
    work = work or _CaptureWorkBudget()
    work.charge(len(value.encode("utf-8")) * 2)
    def unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result = {}
        for key, child in pairs:
            if key in result:
                raise ValueError("diagnostic_duplicate_json_key")
            result[key] = child
        return result
    def reject_constant(_value: str) -> Any:
        raise ValueError("diagnostic_nonjson_value")
    parsed = json.loads(
        value, object_pairs_hook=unique_pairs, parse_constant=reject_constant,
    )
    if not isinstance(parsed, dict) or not isinstance(parsed.get("results"), list):
        raise ValueError("diagnostic_tool_output_shape_invalid")
    def check(node: Any, path: tuple[Any, ...], depth: int) -> None:
        work.charge()
        if depth > 64:
            raise ValueError("diagnostic_nested_json_over_budget")
        if isinstance(node, dict):
            for key, child in node.items():
                public_generation = (
                    key == "broker_credential_version" and len(path) >= 2
                    and path[0] == "results" and type(path[1]) is int
                    and _public_generation_at_result(parsed["results"][path[1]], path[2:])
                )
                if public_generation:
                    if child is not None and (type(child) is not int or not 0 < child <= 2**31 - 1):
                        raise ValueError("diagnostic_public_generation_invalid")
                elif not isinstance(key, str) or _private_key(key):
                    raise ValueError("diagnostic_private_field_excluded")
                check(child, (*path, key), depth + 1)
        elif isinstance(node, list):
            for index, child in enumerate(node):
                check(child, (*path, index), depth + 1)
        elif isinstance(node, str):
            if (_CREDENTIAL.search(node) or _private_assignment_in_text(node, work=work)
                    or any(secret and len(secret) >= 12 and secret in node
                           for secret in (os.getenv("OPENAI_API_KEY"), os.getenv("JWT_SECRET_KEY"),
                                          os.getenv("SECRET_KEY"), os.getenv("DATABASE_URL")))
                    or any(secret and secret in node for secret in forbidden_values)):
                raise ValueError("diagnostic_credential_excluded")
    check(parsed, (), 0)


def _safe_json(value: Any, *, forbidden_values: tuple[str, ...] = ()) -> Any:
    copy = deepcopy(value)
    work = _CaptureWorkBudget()
    def project(node: Any, path: tuple[Any, ...] = ()) -> Any:
        work.charge()
        if not isinstance(node, dict) and getattr(node, "type", None) == "reasoning":
            return {"type": "reasoning", "omitted": "opaque_provider_context"}
        if isinstance(node, dict):
            if node.get("type") == "reasoning":
                # The provider may return opaque reasoning state for a later
                # round. Preserve its position, never its hidden bytes.
                return {"type": "reasoning", "omitted": "opaque_provider_context"}
            result = {}
            for key, child in node.items():
                # This same public, typed generation may occur before projection.
                read_generation = (
                    key == "broker_credential_version" and len(path) >= 3
                    and path[:2] == ("result", "results") and type(path[2]) is int
                    and isinstance(copy, dict) and copy.get("kind") == "read_result"
                    and _public_generation_at_result(copy["result"]["results"][path[2]], path[3:])
                )
                public_generation = read_generation or (
                    key == "broker_credential_version" and len(path) >= 6
                    and path[:2] == ("responses_exchange", "tool_trace")
                    and type(path[2]) is int and path[3:5] == ("result", "results")
                    and type(path[5]) is int
                    and isinstance(copy, dict) and copy.get("kind") == "server_result"
                    and _public_generation_at_result(
                        copy["responses_exchange"]["tool_trace"][path[2]]
                            ["result"]["results"][path[5]], path[6:])
                )
                if public_generation:
                    if child is not None and (type(child) is not int or not 0 < child <= 2**31 - 1):
                        raise ValueError("diagnostic_public_generation_invalid")
                elif not isinstance(key, str) or _private_key(key):
                    raise ValueError("diagnostic_private_field_excluded")
                if (key == "output" and node.get("type") == "function_call_output"
                        and isinstance(child, str) and "broker_credential_version" in child
                        and len(path) == 3 and path[:2] == ("request", "input")
                        and type(path[2]) is int and isinstance(copy, dict)
                        and copy.get("kind") == "sdk_request"):
                    if any(secret and len(secret) >= 12 and secret in child
                           for secret in (os.getenv("OPENAI_API_KEY"), os.getenv("JWT_SECRET_KEY"),
                                          os.getenv("SECRET_KEY"), os.getenv("DATABASE_URL"))) or any(
                                              secret and secret in child for secret in forbidden_values):
                        raise ValueError("diagnostic_credential_excluded")
                    _public_portfolio_output(child, forbidden_values=forbidden_values, work=work)
                    result[key] = child
                else:
                    result[key] = project(child, (*path, key))
            return result
        elif isinstance(node, (list, tuple)):
            return [project(child, (*path, index)) for index, child in enumerate(node)]
        elif isinstance(node, str):
            if _CREDENTIAL.search(node) or _private_assignment_in_text(node, work=work) or any(
                secret and len(secret) >= 12 and secret in node
                for secret in (os.getenv("OPENAI_API_KEY"), os.getenv("JWT_SECRET_KEY"),
                               os.getenv("SECRET_KEY"), os.getenv("DATABASE_URL"))
            ) or any(secret and secret in node for secret in forbidden_values):
                raise ValueError("diagnostic_credential_excluded")
            return node
        elif not isinstance(node, (str, int, float, bool, type(None))):
            raise ValueError("diagnostic_nonjson_value")
        return node
    copy = project(copy)
    raw = json.dumps(copy, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    if len(raw.encode("utf-8")) > MAX_EVENT_BYTES:
        raise ValueError("diagnostic_event_over_budget")
    return copy


def _visible_response(response: Any) -> dict[str, Any]:
    calls = []
    messages = []
    for item in getattr(response, "output", ()) or ():
        kind = getattr(item, "type", None)
        if kind == "function_call":
            calls.append({"name": getattr(item, "name", None),
                          "arguments": getattr(item, "arguments", None),
                          "call_id": getattr(item, "call_id", None)})
        elif kind == "message":
            parts = [getattr(part, "text", None)
                     for part in (getattr(item, "content", ()) or ())
                     if getattr(part, "type", None) == "output_text"]
            messages.extend(part for part in parts if isinstance(part, str))
    return _safe_json({
        "response_id": getattr(response, "id", None),
        "status": getattr(response, "status", None),
        "output_text": getattr(response, "output_text", None),
        "visible_message_text": messages,
        "function_calls": calls,
        "incomplete_reason": getattr(getattr(response, "incomplete_details", None), "reason", None),
    })


@dataclass
class DiagnosticCallBuffer:
    owner_id: int
    conversation_id: str
    run_id: str
    lease_id: str
    events: list[dict[str, Any]] = field(default_factory=list)
    incomplete: str | None = None
    incomplete_stage: str | None = None
    incomplete_class: str | None = None
    byte_count: int = 0
    call_count: int = 0
    decision_events: list[dict[str, Any]] = field(default_factory=list)
    decision_bytes: int = 0

    def mark_incomplete(self, stage: str, classification: str) -> None:
        if self.incomplete is None:
            self.incomplete = "capture_incomplete"
            self.incomplete_stage = stage
            self.incomplete_class = classification

    def _add(self, event: dict[str, Any]) -> None:
        if self.incomplete is not None:
            return
        try:
            copy = _safe_json(event)
            size = len(json.dumps(copy, ensure_ascii=False,
                                  separators=(",", ":")).encode("utf-8"))
            if len(self.events) >= MAX_CALLS * 2 or self.byte_count + size > MAX_BUFFER_BYTES:
                raise ValueError("diagnostic_buffer_over_budget")
            self.events.append(copy)
            self.byte_count += size
        except Exception as exc:
            self.mark_incomplete(
                event.get("kind") if event.get("kind") in {
                    "sdk_request", "sdk_response", "sdk_failure"} else "observation",
                _capture_error_class(exc))

    def request(self, kwargs: dict[str, Any]) -> int:
        self.call_count += 1
        index = self.call_count
        if index > MAX_CALLS or not set(kwargs).issubset(REQUEST_KEYS):
            self.mark_incomplete("sdk_request", "call_count_budget" if index > MAX_CALLS
                                 else "request_key_denied")
            return index
        self._add({"kind": "sdk_request", "call_index": index,
                   "purpose": _PURPOSE.get(), "request": kwargs})
        return index

    def response(self, index: int, response: Any) -> None:
        try:
            value = _visible_response(response)
        except Exception:
            self.mark_incomplete("sdk_response", "response_projection_unavailable")
            return
        self._add({"kind": "sdk_response", "call_index": index, "response": value})

    def failure(self, index: int) -> None:
        self._add({"kind": "sdk_failure", "call_index": index,
                   "classification": "provider_call_raised"})

    def decision(self, event: dict[str, Any]) -> None:
        """Best-effort typed decision evidence; never consumes SDK call slots."""
        if self.incomplete is not None:
            return
        try:
            copy = _safe_json({**event, "decision_order": len(self.decision_events) + 1})
            size = len(json.dumps(copy, ensure_ascii=False,
                                  separators=(",", ":")).encode("utf-8"))
            if (len(self.decision_events) >= MAX_DECISIONS
                    or self.decision_bytes + size > MAX_DECISION_BYTES
                    or self.byte_count + size > MAX_BUFFER_BYTES):
                raise ValueError("diagnostic_decision_over_budget")
            self.decision_events.append(copy)
            self.decision_bytes += size
            self.byte_count += size
        except Exception as exc:
            self.mark_incomplete("source_decision", _capture_error_class(exc))


def observe_decision(event: dict[str, Any]) -> None:
    """Record only inside an admitted owner-bound diagnostic ContextVar."""
    buffer = _CURRENT.get()
    if buffer is not None:
        try:
            buffer.decision(event)
        except Exception:
            buffer.mark_incomplete("source_decision", "observation_unavailable")


def record_read(*, call_id: str, tool: str, result: dict[str, Any]) -> None:
    """Snapshot the owner-filtered READ return before its provider projection.

    Use the same guarded server trace DTO, without credentials, arguments,
    execution internals or another query. No additional event or byte budget.
    """
    buffer = _CURRENT.get()
    if buffer is None:
        return
    try:
        # Record independently of whether a later round retains the trace.
        buffer._add({"kind": "read_result", "call_id": call_id, "tool": tool,
                     "result": result})
    except Exception:
        buffer.mark_incomplete("observation", "observation_unavailable")


def decision_capture_active() -> bool:
    return _CURRENT.get() is not None


def mark_decision_capture_incomplete() -> None:
    buffer = _CURRENT.get()
    if buffer is not None:
        buffer.mark_incomplete("source_decision", "observation_unavailable")


def decision_checkpoint() -> int | None:
    buffer = _CURRENT.get()
    return len(buffer.decision_events) if buffer is not None else None


def concrete_decision_order_since(checkpoint: int | None, *, stage: str,
                                  answer: str) -> int | None:
    """Link only a concrete decision made inside this verifier invocation."""
    buffer = _CURRENT.get()
    if buffer is None or checkpoint is None or not 0 <= checkpoint <= len(buffer.decision_events):
        return None
    digest = hashlib.sha256(answer.encode("utf-8")).hexdigest()
    matches = [event["decision_order"] for event in buffer.decision_events[checkpoint:]
               if event.get("stage") == stage and event.get("answer_sha256") == digest
               and event.get("outcome") == "reject"
               and event.get("temporal_comparison_performed") is True
               and event.get("comparisons")]
    return matches[0] if len(matches) == 1 else None


def paper_policy_order_since(checkpoint: int | None, *, output_answer: str) -> int | None:
    """Identify the Paper policy gate from one selected read attempt only."""
    buffer = _CURRENT.get()
    if buffer is None or checkpoint is None:
        return None
    try:
        digest = hashlib.sha256(output_answer.encode("utf-8")).hexdigest()
        scoped = buffer.decision_events[checkpoint:]
        policies = {event["decision_order"]: event for event in scoped
                    if event.get("stage") == "paper_history_policy"
                    and event.get("rule") == "policy_gate_no_temporal_comparison"
                    and event.get("outcome") == "policy_gate"}
        matches = [event["decision_order"] for event in scoped
                   if event.get("decision_order") in policies
                   and event.get("output_answer_sha256") == digest]
        matches.extend(event["decision_order"] for event in scoped
                       if event.get("stage") == "paper_history_partial"
                       and event.get("rule") == "partial_current_facts"
                       and event.get("outcome") == "policy_gate"
                       and event.get("output_answer_sha256") == digest
                       and type(event.get("source_decision_order")) is int
                       and event["source_decision_order"] in policies
                       and event["source_decision_order"] < event["decision_order"])
        return matches[0] if len(matches) == 1 else None
    except Exception:
        buffer.mark_incomplete("source_decision", "observation_unavailable")
        return None


def verifier_return_order_since(checkpoint: int | None, *, output_answer: str) -> int | None:
    """Find one verifier return produced by this call, never a prior equal fallback."""
    buffer = _CURRENT.get()
    if buffer is None or checkpoint is None:
        return None
    try:
        digest = hashlib.sha256(output_answer.encode("utf-8")).hexdigest()
        matches = [event["decision_order"] for event in buffer.decision_events[checkpoint:]
                   if event.get("stage") in {"verifier_prior_score", "verifier_current"}
                   and event.get("outcome") == "reject"
                   and event.get("output_answer_sha256") == digest
                   and {"name": "verifier_return_unavailable", "result": True}
                       in (event.get("evaluated_predicates") or [])]
        return matches[0] if len(matches) == 1 else None
    except Exception:
        buffer.mark_incomplete("source_decision", "observation_unavailable")
        return None


def observe_source_moment(*, stage: str, rule: str, outcome: str,
                          answer: str, temporal_comparison_performed: bool | None,
                          output_answer: str | None = None,
                          claim: dict[str, Any] | None = None,
                          sources: tuple[dict[str, Any], ...] = (),
                          source_candidate_count: int | None = None,
                          comparisons: tuple[dict[str, Any], ...] = (),
                          source_decision_order: int | None = None,
                          evaluated_predicates: tuple[dict[str, Any], ...] = (),
                          details_factory: Callable[[], dict[str, Any]] | None = None) -> None:
    """Fingerprint an already evaluated source decision in the private buffer."""
    buffer = _CURRENT.get()
    if buffer is None:
        return
    try:
        if details_factory is not None:
            details = details_factory()
            claim = details.get("claim", claim)
            sources = tuple(details.get("sources", sources))
            source_candidate_count = details.get("source_candidate_count", source_candidate_count)
            comparisons = tuple(details.get("comparisons", comparisons))
            evaluated_predicates = tuple(details.get("evaluated_predicates", evaluated_predicates))
        if stage not in {"source_check", "verifier_prior_score", "verifier_current",
                         "typed_recovery", "paper_history_policy", "paper_history_partial",
                         "terminal_selection"}:
            raise ValueError("diagnostic_decision_stage_invalid")
        if outcome not in {"pass", "reject", "policy_gate"}:
            raise ValueError("diagnostic_decision_outcome_invalid")
        if len(sources) > 8 or len(comparisons) > 8 or len(evaluated_predicates) > 48:
            raise ValueError("diagnostic_decision_over_budget")
        candidate_count = len(sources) if source_candidate_count is None else source_candidate_count
        if type(candidate_count) is not int or candidate_count < len(sources):
            raise ValueError("diagnostic_decision_candidates_invalid")
        if isinstance(claim, dict) and claim.get("locator") is None:
            fragment = claim.get("value")
            if isinstance(fragment, str) and fragment and answer.count(fragment) == 1:
                start = answer.index(fragment)
                claim = {**claim, "locator": {"start": start, "end": start + len(fragment)}}
        buffer.decision({
            "kind": "source_moment_decision", "stage": stage,
            "rule": rule, "outcome": outcome,
            "temporal_comparison_performed": temporal_comparison_performed,
            "answer_sha256": hashlib.sha256(answer.encode("utf-8")).hexdigest(),
            "output_answer_sha256": (hashlib.sha256(output_answer.encode("utf-8")).hexdigest()
                                     if output_answer is not None else None),
            "claim": claim, "sources": sources,
            "source_candidate_count": candidate_count,
            "sources_truncated": candidate_count > len(sources),
            "comparisons": comparisons,
            "source_decision_order": source_decision_order,
            "evaluated_predicates": evaluated_predicates,
        })
    except Exception:
        buffer.mark_incomplete("source_decision", "observation_unavailable")


@contextmanager
def capture_calls(buffer: DiagnosticCallBuffer) -> Iterator[None]:
    token = _CURRENT.set(buffer)
    try:
        yield
    finally:
        _CURRENT.reset(token)


@contextmanager
def capture_purpose(purpose: str) -> Iterator[None]:
    if purpose not in {"selector", "coach_main", "answer_verifier",
                       "answer_repair", "capability_explanation", "reasoning",
                       "tool_relevance"}:
        raise ValueError("diagnostic_purpose_invalid")
    token = _PURPOSE.set(purpose)
    try:
        yield
    finally:
        _PURPOSE.reset(token)


def with_capture_purpose(purpose: str):
    """Label an existing async call boundary without changing its arguments."""
    def decorate(fn):
        @wraps(fn)
        async def observed(*args, **kwargs):
            with capture_purpose(purpose):
                return await fn(*args, **kwargs)
        return observed
    return decorate


class _AsyncResponses:
    def __init__(self, inner: Any):
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    async def create(self, **kwargs: Any) -> Any:
        buffer = _CURRENT.get()
        if buffer is None:
            return await self._inner.create(**kwargs)
        index = buffer.request(kwargs)
        try:
            response = await self._inner.create(**kwargs)
        except BaseException:
            buffer.failure(index)
            raise
        buffer.response(index, response)
        return response


class _SyncResponses:
    def __init__(self, inner: Any):
        self._inner = inner

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def create(self, **kwargs: Any) -> Any:
        buffer = _CURRENT.get()
        if buffer is None:
            return self._inner.create(**kwargs)
        index = buffer.request(kwargs)
        try:
            response = self._inner.create(**kwargs)
        except BaseException:
            buffer.failure(index)
            raise
        buffer.response(index, response)
        return response


class DiagnosticClient:
    def __init__(self, inner: Any, *, asynchronous: bool):
        self._inner = inner
        self._asynchronous = asynchronous
        self.responses = (_AsyncResponses(inner.responses) if asynchronous
                          else _SyncResponses(inner.responses))

    def __getattr__(self, name: str) -> Any:
        return getattr(self._inner, name)

    def with_options(self, *args: Any, **kwargs: Any) -> "DiagnosticClient":
        return DiagnosticClient(self._inner.with_options(*args, **kwargs),
                                asynchronous=self._asynchronous)


def instrument_client(client: Any, *, asynchronous: bool) -> Any:
    return DiagnosticClient(client, asynchronous=asynchronous)
