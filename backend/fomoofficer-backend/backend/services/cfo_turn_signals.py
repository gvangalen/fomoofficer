"""Bounded technical facts only. Never store messages, entities, tool arguments or fingerprints."""
from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
from secrets import token_bytes
from typing import Any

# Actual registered read scopes, never arbitrary strings from the provider.
SCOPES = frozenset({
    "read_profile", "read_user_preferences", "read_active_asset", "read_indicator_configuration",
    "read_asset_scores", "read_setup_market_matches", "read_market_snapshot", "read_forward_returns",
    "read_macro_snapshot", "read_technical_snapshot", "read_active_setup", "read_saved_setup_inventory",
    "read_linked_strategies", "read_linked_strategy", "read_linked_bot", "read_bot_status",
    "read_watchlist", "read_portfolio", "read_latest_report", "read_review_history",
    "read_confirmed_lessons",
})
READ_STATES = ("complete", "empty", "partial", "unavailable", "unknown")
FIELDS = {
    "sources": ("returned", "partial", "unavailable", "empty", "no_read", "unknown"),
    "handoff": ("submitted", "reduced", "unknown"),
    "publication": ("equal", "different", "unknown"),
    "client": ("web_equal", "web_different", "mobile_equal", "mobile_different", "unknown"),
    "clock": ("attested", "missing", "mixed", "unknown"),
    "booking_time": ("attested", "missing", "mixed", "unknown"),
    "execution": ("linked", "no_link", "mixed", "unknown"),
    "continuity": ("refreshed", "unknown"),
}
VERSION = "turn.v1"


def safe_signals(raw: Any) -> dict:
    """Fail closed on version drift. Never return private values to an admin."""
    if type(raw) is not dict or raw.get("v") != VERSION or set(raw) != {"v", "reads", *FIELDS}:
        return {}
    reads = raw["reads"]
    if type(reads) is not dict or any(k not in SCOPES or v not in READ_STATES for k, v in reads.items()):
        return {}
    if any(type(raw[k]) is not str or raw[k] not in allowed for k, allowed in FIELDS.items()):
        return {}
    return {"v": VERSION, "reads": dict(reads), **{k: raw[k] for k in FIELDS}}


def _aware(moment):
    if isinstance(moment, str):
        try:
            moment = datetime.fromisoformat(moment.replace("Z", "+00:00"))
        except ValueError:
            return False
    return isinstance(moment, datetime) and moment.utcoffset() is not None


def _clock_and_fill(data: dict, snapshot=False):
    if not isinstance(data, dict):
        return False, False, None
    if snapshot or "read_clock" in data:
        clock = data.get("read_clock")
        measured = isinstance(clock, dict) and clock.get("zone_verified") is True and bool(clock.get("utc"))
    else:
        measured = data.get("read_basis") == "owner_statement" and _aware(data.get("read_at"))
    fill = data.get("last_execution")
    linked = (isinstance(fill, dict) and fill.get("coverage") == "linked_ledger_fill"
              and fill.get("source") == "bot_ledger.execute")
    booking = fill.get("booking_clock") if linked else None
    if linked and not snapshot and booking is None:
        booking = {"zone_verified": _aware(fill.get("recorded_at"))}
    return measured, linked, (bool(booking and booking.get("zone_verified") is True) if linked else None)


def _proofs(scope: str, data: dict):
    if scope == "read_bot_status":
        yield _clock_and_fill(data)
    if scope == "read_saved_setup_inventory":
        for setup in data.get("setups") or []:
            if isinstance(setup, dict):
                for bot in setup.get("linked_bots") or []:
                    if isinstance(bot, dict) and "observation_coverage" in bot:
                        yield _clock_and_fill(bot.get("bot_snapshot") or {}, True)
    if scope == "read_portfolio":
        for bot in data.get("bots") or []:
            if isinstance(bot, dict) and "observation_coverage" in bot:
                yield _clock_and_fill(bot.get("bot_snapshot") or {}, True)


def _classify(row: dict) -> str:
    if row.get("status") in {"failed", "error", "unavailable", "timeout", "blocked"}:
        return "unavailable"
    if row.get("status") != "completed":
        return "unknown"
    if row.get("freshness") in {"stale", "expired"} or row.get("availability") == "partial":
        return "partial"
    if row.get("availability") in {"unavailable", "forbidden"}:
        return "unavailable"
    data = row.get("data")
    if data is None or data == {} or data == []:
        return "empty"
    if not isinstance(data, dict):
        return "unknown"
    if data.get("complete") is False:
        return "partial"
    key = {"read_saved_setup_inventory": "setups", "read_linked_strategies": "strategies"}.get(row.get("scope"))
    if key and data.get(key) == []:
        return "empty"
    return "complete"


@dataclass
class TurnSignals:
    # Private to one owner lifecycle, including its asyncio children.
    run_id: str = field(repr=False)
    owner: int = field(repr=False)
    key: bytes = field(default_factory=lambda: token_bytes(32), repr=False)
    draft: bytes | None = field(default=None, repr=False)
    bound: bool = False
    request_open: bool = False
    reads: dict = field(default_factory=dict)
    clocks: set = field(default_factory=set)
    fills: set = field(default_factory=set)
    pending: dict = field(default_factory=dict)
    projected: dict = field(default_factory=dict)
    zones: set = field(default_factory=set)
    response_id: str | None = field(default=None, repr=False)
    delivered: set = field(default_factory=set)
    inspected: bool = False
    partial: bool = False
    refreshed: bool = False
    invalid: bool = False

    def _mark(self, value: str) -> bytes:
        # Random per-turn key. Both it and this comparison token die with the task.
        return hashlib.blake2b(value.encode("utf-8"), key=self.key, digest_size=24).digest()

    def read(self, result, visible, serialized):
        if not isinstance(result, dict) or not isinstance(visible, dict):
            self.invalid = True
            return
        rows = result.get("results") or []
        if not isinstance(rows, (list, tuple)):
            self.invalid = True
            return
        present = set()
        for row in rows:
            if not isinstance(row, dict):
                continue
            scope = row.get("scope")
            if scope not in SCOPES:
                self.partial = True
                continue
            present.add(scope)
            value = _classify(row)
            # Retain degradation even if a later call succeeds.
            if READ_STATES.index(value) >= READ_STATES.index(self.reads.get(scope, "complete")):
                self.reads[scope] = value
        required = {v for v in result.get("primary_read_scopes") or [] if v in SCOPES}
        if required - present or result.get("status") in {"unavailable", "error", "partial", "timeout", "failed"}:
            self.partial = True
        if not present:
            self.partial = True
            return
        if len(self.pending) >= 64:
            self.invalid = True
            return
        # A match establishes only that these typed scopes and the measured
        # evidence survived projection. It says nothing about model attention.
        def proofs(items):
            seen = []
            for item in items:
                if not isinstance(item, dict) or item.get("scope") not in present:
                    continue
                scope = item["scope"]
                data = item.get("data")
                if not isinstance(data, dict):
                    continue
                evidence = tuple(_proofs(scope, data))
                seen.append((scope, _classify(item), evidence))
            return seen

        before = proofs(rows)
        model_rows = visible.get("results") or []
        grouped = visible.get("evidence_scope") == "owner_scoped_setup_comparison"
        if grouped and isinstance(visible.get("setups"), list):
            model_rows = [{"scope": "read_saved_setup_inventory", "data": {"setups": visible["setups"]}}]
        after = proofs(model_rows)
        mark = self._mark(serialized)
        self.projected[mark] = {fact for _, _, facts in after for fact in facts}
        self.pending[mark] = (self.pending.get(mark, True) and not grouped
                              and len(before) == len(rows) and before == after)

    def record(self, proof):
        clock, fill, zone = proof
        self.clocks.add(clock)
        self.fills.add(fill)
        if zone is not None:
            self.zones.add(zone)

    def accepted(self, items):
        self.inspected = True
        self.request_open = False
        self.delivered.clear()
        if not self.pending or not isinstance(items, (tuple, list)):
            return
        for item in items:
            if isinstance(item, dict) and item.get("type") == "function_call_output":
                value = item.get("output")
                if isinstance(value, str):
                    mark = self._mark(value)
                    if mark in self.pending:
                        self.delivered.add(mark)
                        for fact in self.projected.get(mark, ()):
                            self.record(fact)

    def snapshot(self, status, terminal):
        if self.invalid:
            return {}
        states = set(self.reads.values())
        source = "unknown"
        if states:
            if len(states) > 1 or self.partial and states != {"unavailable"}:
                source = "partial"
            else:
                source = {"complete": "returned", "empty": "empty", "unavailable": "unavailable",
                          "partial": "partial", "unknown": "unknown"}[next(iter(states))]
        elif self.partial:
            source = "unavailable"
        elif self.inspected and not self.refreshed:
            source = "no_read"
        parity = "unknown"
        if (self.bound and self.draft and status in {"completed", "clarification_required"}
                and isinstance(terminal, str) and terminal.strip()):
            parity = "equal" if self._mark(terminal) == self.draft else "different"
        handoff = "unknown"
        if self.pending and self.draft and self.bound:
            intact = self.pending.keys() <= self.delivered and all(self.pending.values())
            handoff = "submitted" if intact else "reduced"
        return {"v": VERSION, "sources": source, "reads": dict(self.reads),
                "handoff": handoff, "publication": parity, "client": "unknown",
                "clock": coverage(self.clocks, "attested", "missing"),
                "booking_time": coverage(self.zones, "attested", "missing"),
                "execution": coverage(self.fills, "linked", "no_link"),
                "continuity": "refreshed" if self.refreshed else "unknown"}


def coverage(values, positive, negative):
    if len(values) > 1:
        return "mixed"
    if not values:
        return "unknown"
    return positive if True in values else negative


_current: ContextVar[TurnSignals | None] = ContextVar("cfo_quality_turn", default=None)


def begin(run_id: str, user_id: int):
    try:
        return _current.set(TurnSignals(run_id, user_id))
    except Exception:
        return _current.set(None)


def end(token):
    _current.reset(token)


def observe(kind, *args):
    """Diagnostics must not participate in tool selection, prompts or output."""
    state = _current.get()
    if state is None or state.invalid:
        return
    try:
        if kind == "read":
            state.read(*args)
        elif kind == "request":
            state.draft = None
            state.request_open = True
            state.bound = False
            state.response_id = None
        elif kind == "accepted":
            state.accepted(*args)
        elif kind == "commit":
            state.bound = bool(not state.request_open and type(state.response_id) is str
                               and state.response_id and state.response_id == args[0])
            if not state.bound:
                state.draft = None
        elif kind in {"answer", "provider_answer"}:
            state.bound = False
            answer, state.response_id = args
            if kind == "provider_answer":
                answer = getattr(answer, "output_text", None)
            state.draft = state._mark(answer) if type(answer) is str and answer.strip() else None
        elif kind == "refresh":
            state.record(_clock_and_fill(args[0]["bot_snapshot"], True))
            state.refreshed = True
    except Exception:
        state.invalid = True


def terminal(run, status, payload):
    try:
        state = _current.get()
        if (state is None or state.invalid or state.run_id != run.id or state.owner != run.user_id
                or (run.visibility != "visible" and getattr(run, "feature_mode", None) != "visible_readonly")
                or not isinstance(run.quality_metadata_json, dict)):
            return None
        data = (payload or {}).get("_runtime_contract_projection") or {}
        published = (data.get("response") or {}).get("content")
        if not (data.get("run_id") == run.id and data.get("terminal_status") == status
                and published == payload.get("content")):
            published = None
        return safe_signals(state.snapshot(status, published)) or None
    except Exception:
        return None
