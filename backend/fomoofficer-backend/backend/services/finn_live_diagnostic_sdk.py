"""Passive, per-run capture of visible Responses SDK calls.

No hidden reasoning item, provider header, credential or SDK object is retained.
The original call receives the original keyword arguments and its result is
returned unchanged. Durable encrypted writes happen outside this proxy.
"""

from __future__ import annotations

import json
import os
import re
from contextlib import contextmanager
from contextvars import ContextVar
from copy import deepcopy
from dataclasses import dataclass, field
from functools import wraps
from typing import Any, Iterator


MAX_CALLS = 32
MAX_EVENT_BYTES = 512 * 1024
MAX_BUFFER_BYTES = 2 * 1024 * 1024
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


def _private_assignment_in_text(value: str) -> bool:
    # Tool arguments and tool results are often JSON *strings*. Check that
    # capture copy as data without altering the provider's original string.
    visited = 0

    def bounded_node() -> None:
        nonlocal visited
        visited += 1
        if visited > 16384:
            raise ValueError("diagnostic_nested_json_over_budget")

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
        if len(current.encode("utf-8")) > MAX_EVENT_BYTES:
            raise ValueError("diagnostic_event_over_budget")
        if _PRIVATE_TEXT_LABEL.search(current):
            return True
        # A malformed or prefixed tool-result string may still contain JSON
        # assignment syntax with escaped quotes. Inspect only a bounded copy.
        marker_view = current
        for _ in range(8):
            if '\\"' not in marker_view:
                break
            marker_view = marker_view.replace('\\"', '"')
        if '\\"' in marker_view:
            raise ValueError("diagnostic_nested_json_over_budget")
        if any(_private_key(match.group(1)) for match in _ASSIGNED_KEY.finditer(marker_view)):
            return True
        if not current.lstrip().startswith(("{", "[", '"')):
            return False
        if encoding_depth >= 8:
            raise ValueError("diagnostic_nested_json_over_budget")
        try:
            parsed = json.loads(current)
        except (ValueError, TypeError):
            return False
        if parsed == current:
            return False
        return contains_private_key(parsed, encoding_depth + 1, structural_depth)

    return scan_text(value, 0, 0)


def _safe_json(value: Any, *, forbidden_values: tuple[str, ...] = ()) -> Any:
    copy = deepcopy(value)
    def project(node: Any) -> Any:
        if not isinstance(node, dict) and getattr(node, "type", None) == "reasoning":
            return {"type": "reasoning", "omitted": "opaque_provider_context"}
        if isinstance(node, dict):
            if node.get("type") == "reasoning":
                # The provider may return opaque reasoning state for a later
                # round. Preserve its position, never its hidden bytes.
                return {"type": "reasoning", "omitted": "opaque_provider_context"}
            result = {}
            for key, child in node.items():
                if not isinstance(key, str) or _private_key(key):
                    raise ValueError("diagnostic_private_field_excluded")
                result[key] = project(child)
            return result
        elif isinstance(node, (list, tuple)):
            return [project(child) for child in node]
        elif isinstance(node, str):
            if _CREDENTIAL.search(node) or _private_assignment_in_text(node) or any(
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
    byte_count: int = 0
    call_count: int = 0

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
        except Exception:
            self.incomplete = "capture_incomplete"

    def request(self, kwargs: dict[str, Any]) -> int:
        self.call_count += 1
        index = self.call_count
        if index > MAX_CALLS or not set(kwargs).issubset(REQUEST_KEYS):
            self.incomplete = "capture_incomplete"
            return index
        self._add({"kind": "sdk_request", "call_index": index,
                   "purpose": _PURPOSE.get(), "request": kwargs})
        return index

    def response(self, index: int, response: Any) -> None:
        try:
            value = _visible_response(response)
        except Exception:
            self.incomplete = "capture_incomplete"
            return
        self._add({"kind": "sdk_response", "call_index": index, "response": value})

    def failure(self, index: int) -> None:
        self._add({"kind": "sdk_failure", "call_index": index,
                   "classification": "provider_call_raised"})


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
