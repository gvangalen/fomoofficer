"""A single view of the preceding persisted FINN turn for model and verifier."""

from __future__ import annotations

from typing import Any, Mapping
import re


def completed_read_asset_subject(turn: Mapping[str, Any] | None) -> dict[str, str] | None:
    """Informational subject from one preceding owner read, never a selector."""
    if not turn or turn.get("terminal_status") != "completed":
        return None
    assets = set()
    for row in turn.get("evidence") or []:
        if (not isinstance(row, dict) or row.get("status") != "completed"
                or row.get("scope") not in {
                    "read_review_history", "read_asset_scores", "read_active_setup",
                    "read_linked_strategy", "read_linked_bot"}):
            continue
        raw = str(row.get("asset") or "").upper()
        base = raw.split("/", 1)[0]
        if not re.fullmatch(r"[A-Z0-9][A-Z0-9._-]{0,19}", base):
            return None
        data = row.get("data")
        if not isinstance(data, dict):
            return None
        if row["scope"] == "read_review_history":
            decisions = [item for key in (
                "latest_bot_decisions", "referenced_bot_decisions", "recent_bot_decisions"
            ) for item in (data.get(key) or []) if isinstance(item, dict)]
            selected = data.get("selected_feed_decision")
            if isinstance(selected, dict):
                decisions.append(selected)
            if not decisions:
                continue
            if any(str(item.get("symbol") or "").upper().split("/", 1)[0] != base
                   for item in decisions):
                return None
        elif row["scope"] == "read_asset_scores":
            if data.get("source_status") not in {"available", "stale_sources", "unverified_scores"}:
                continue
            if str(data.get("symbol") or "").upper().split("/", 1)[0] != base:
                return None
        elif not any(type(data.get(key)) is int and data[key] > 0 for key in (
                  "setup_id", "strategy_id", "bot_id")):
            continue
        elif str(data.get("symbol") or "").upper().split("/", 1)[0] != base:
            return None
        assets.add(base)
    if len(assets) != 1:
        return None
    return {"subject_kind": "prior_completed_owner_read_asset", "symbol": assets.pop(),
            "authority": "informational_only_current_read_required"}


def project_verified_turn(previous: Mapping[str, Any] | None) -> dict[str, Any] | None:
    if not previous or previous.get("unverified_native_read"):
        return None
    terminal_reason = str(previous.get("terminal_reason") or "")
    evidence_limits = {
        "personal_fit_not_established": "Saved profile or plan facts alone do not establish whether the proposed change suits this user.",
        "current_market_claim_unverified": "No fresh, dated market source supports the claimed current reading.",
        "saved_action_claim_unverified": "No confirmed execution proves that the claimed change was saved.",
        "trading_outcome_claim_unverified": "The available facts do not establish a trading outcome.",
        "user_condition_bypass_blocked": "The answer suggested bypassing a prerequisite stated by the user.",
    }
    clarification = previous.get("terminal_status") == "clarification_required"
    evidence = []
    for call in previous.get("tool_trace") or []:
        for item in (call.get("result") or {}).get("results") or []:
            if not isinstance(item, dict) or not item.get("scope") or not item.get("status"):
                continue
            if clarification and item.get("status") != "completed" and item.get("reason") != terminal_reason:
                continue
            evidence.append({
                key: item.get(key) for key in
                ("scope", "status", "reason", "source", "asset", "timeframe", "as_of", "checked_at", "freshness", "score_temporality", "freshness_basis", "data")
                if key in item
            })
    return {
        "run_id": previous.get("run_id"),
        "response_id": previous.get("response_id"),
        "answer": previous.get("answer"),
        "user_message": previous.get("user_message"),
        "terminal_kind": previous.get("terminal_kind") or previous.get("terminal_status"),
        "terminal_status": previous.get("terminal_status"),
        "terminal_reason": terminal_reason,
        "evidence_limit": evidence_limits.get(terminal_reason),
        "open_choice": (previous.get("open_choice") or terminal_reason) if clarification else None,
        "antecedent_verified_answer": previous.get("antecedent_verified_answer"),
        "turn_contract": previous.get("turn_contract"),
        "evidence": evidence,
    }
