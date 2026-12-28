"""Read-only relationship between a selected owner plan, score and saved decision.

This projection grants no trading authority. A legacy asset score can be
compared with a legacy setup's saved band without inventing a trading pair.
"""

from __future__ import annotations

import math
from typing import Any

from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG


def _one(results: list[dict], scope: str) -> dict | None:
    rows = [row for row in results if isinstance(row, dict) and row.get("scope") == scope]
    return rows[0] if len(rows) == 1 else None


def _positive_id(value: Any) -> int | None:
    if type(value) is int and value > 0:
        return value
    if isinstance(value, str) and value.isascii() and value.isdecimal() and not value.startswith("0"):
        parsed = int(value)
        return parsed if parsed > 0 else None
    return None


def _score(value: Any) -> float | None:
    if type(value) not in (int, float):
        return None
    number = float(value)
    return number if math.isfinite(number) and 0 <= number <= 100 else None


def _saved_decision(results: list[dict], setup: dict) -> dict:
    strategy = _one(results, "read_linked_strategy")
    bot = _one(results, "read_linked_bot")
    status = _one(results, "read_bot_status")
    if not all(row and row.get("status") == "completed" and isinstance(row.get("data"), dict)
               for row in (strategy, bot, status)):
        return {"status": "not_read_or_unavailable", "score_causality": "not_attested"}
    strategy_data, bot_data, status_data = (row["data"] for row in (strategy, bot, status))
    setup_id = _positive_id(setup.get("setup_id"))
    strategy_id = _positive_id(strategy_data.get("strategy_id"))
    bot_id = _positive_id(bot_data.get("bot_id"))
    if (not all((setup_id, strategy_id, bot_id))
            or _positive_id(strategy_data.get("setup_id")) != setup_id
            or _positive_id(bot_data.get("setup_id")) != setup_id
            or _positive_id(bot_data.get("strategy_id")) != strategy_id
            or _positive_id(status_data.get("bot_id")) != bot_id
            or bot_data.get("is_live") is not status_data.get("is_live")):
        return {"status": "parent_or_mode_unverified", "score_causality": "not_attested"}
    decision = status_data.get("latest_decision")
    if not isinstance(decision, dict):
        return {"status": "no_saved_decision", "score_causality": "not_attested"}
    if (_positive_id(decision.get("decision_setup_id")) != setup_id
            or _positive_id(decision.get("decision_strategy_id")) != strategy_id):
        return {"status": "decision_parent_unverified", "score_causality": "not_attested"}
    reason = decision.get("decision_reason")
    markets = (setup.get("market_id"), strategy_data.get("market_id"),
               bot_data.get("market_id"), decision.get("decision_market_id"))
    if all(value is None for value in markets):
        current_market_binding = "marketless_history_not_a_trade_pair"
    elif all(type(value) is int and value > 0 and value == markets[0] for value in markets):
        current_market_binding = "same_stored_market"
    else:
        current_market_binding = "unverified_or_different_historical_market"
    modes = (bot_data.get("mode"), status_data.get("mode"))
    mode_binding = ("same_saved_mode" if all(isinstance(value, str) and value for value in modes)
                    and modes[0] == modes[1] else "mode_unverified_or_different")
    plan_link_binding = bot_data.get("linked_plan_pair_status")
    if plan_link_binding != "verified":
        # A matching market ID cannot override a contradictory saved parent
        # symbol/market graph. Legacy marketless history stays historical.
        current_market_binding = "unverified_or_different_historical_market"
    return {
        "status": ("saved_decision_bound" if current_market_binding != "unverified_or_different_historical_market"
                   and mode_binding == "same_saved_mode" else "historical_decision_only"),
        "bot_id": bot_id,
        "decision_id": _positive_id(decision.get("decision_id")),
        "action": decision.get("action"),
        "saved_decision_reason": reason if isinstance(reason, str) else None,
        "saved_decision_clock": decision.get("decision_clock"),
        "current_market_binding": current_market_binding,
        "mode_binding": mode_binding,
        "linked_plan_pair_status": plan_link_binding if plan_link_binding in {
            "verified", "unknown", "conflict"} else "unknown",
        "score_causality": "not_attested",  # No structured persisted score-cause certificate.
    }


def project_plan_score_context(model_view: dict[str, Any]) -> dict[str, Any]:
    """Use only completed, mutually consistent owner READs already in this tool result."""
    if model_view.get("tool") not in {
        "get_active_plan_and_strategy", "get_previous_confirmed_strategy",
        "get_personal_coaching_context",
    }:
        return model_view
    results = model_view.get("results")
    if not isinstance(results, list):
        return model_view
    setup_row = _one(results, "read_active_setup")
    if not setup_row or setup_row.get("status") != "completed" or not isinstance(setup_row.get("data"), dict):
        model_view["plan_score_context"] = {
            "status": "selected_setup_not_read_or_unavailable",
            "trade_pair_identity": "unknown",
            "historical_score_causality": "not_attested",
        }
        return model_view
    setup = setup_row["data"]
    model_view["saved_decision_context"] = _saved_decision(results, setup)
    unavailable = {
        "status": "score_applicability_unavailable",
        "trade_pair_identity": setup.get("pair_identity") if setup.get("pair_identity") == "verified" else "unknown",
        "historical_score_causality": "not_attested",
    }
    match_row = _one(results, "read_setup_market_matches")
    score_row = _one(results, "read_asset_scores")
    if (not match_row or match_row.get("status") != "completed"
            or not isinstance(match_row.get("data"), dict)
            or not score_row or score_row.get("status") != "completed"
            or not isinstance(score_row.get("data"), dict)):
        model_view["plan_score_context"] = unavailable
        return model_view
    data = match_row["data"]
    score_data = score_row["data"]
    score_support = score_data.get("indicator_support_registration")
    setup_id = _positive_id(setup.get("setup_id"))
    matches = data.get("matches")
    candidates = ([match for match in matches if isinstance(match, dict)
                   and _positive_id(match.get("setup_id")) == setup_id]
                  if isinstance(matches, list) else [])
    support = data.get("indicator_support_registration")
    binding = support.get("score_binding") if isinstance(support, dict) else None
    components = data.get("component_source_status") or {}
    if (not isinstance(matches, list) or not isinstance(support, dict)
            or not isinstance(components, dict)
            or setup_id is None or len(candidates) != 1 or data.get("source_status") != "available"
            or _score(data.get("benchmark_score")) is None
            or not isinstance(binding, dict)
            or binding.get("symbol") != data.get("symbol")
            or binding.get("market_id") != data.get("market_id")
            or binding.get("report_date") != data.get("as_of")
            or binding.get("benchmark_score") != data.get("benchmark_score")
            or binding.get("pair") != data.get("pair")
            or support.get("basis") != "verified_scored_indicator_stored_registration_dates"
            or support.get("precision") != "calendar_date_only"
            or support.get("source_zone") != "unknown"
            or support.get("zone_verified") is not False
            or support.get("instant") is not None
            or not isinstance(score_support, dict)
            or any(score_support.get(field) != support.get(field) for field in (
                "basis", "oldest_date", "newest_date", "precision", "source_zone",
                "zone_verified", "instant", "coverage"))
            or not isinstance(score_support.get("score_binding"), dict)
            or any(score_support["score_binding"].get(field) != binding.get(field)
                   for field in ("symbol", "market_id", "report_date", "benchmark_score"))
            or score_support["score_binding"].get("pair") != score_data.get("pair")
            or any(score_data.get(field) != data.get(field) for field in (
                "symbol", "market_id", "as_of", "source_status", "benchmark_score",
                "reported_scores", "component_source_status"))
            or not all(components.get(f"{part}_score") == "fresh"
                       for part in ("market", "macro", "technical"))
            or support.get("coverage", {}).get("status") != "complete_returned_scored_rows"):
        model_view["plan_score_context"] = unavailable
        return model_view
    match = candidates[0]
    bounds = (setup.get("min_benchmark_score"), setup.get("max_benchmark_score"))
    stored = (match.get("conditions") or {}).get("benchmark")
    evaluated = (match.get("components") or {}).get("benchmark")
    raw_score = _score(data.get("benchmark_score"))
    if (match.get("status") not in {"matches", "outside_conditions"}
            or not isinstance(stored, dict)
            or (stored.get("minimum"), stored.get("maximum")) != bounds
            or not isinstance(evaluated, dict)
            or type(evaluated.get("score")) is not int
            or not 0 <= evaluated["score"] <= 100
            or raw_score is None
            or evaluated["score"] != int(raw_score + 0.5)
            or (evaluated.get("minimum"), evaluated.get("maximum")) != bounds
            or type(evaluated.get("within_range")) is not bool
            or evaluated["within_range"] != (
                (bounds[0] is None or evaluated["score"] >= bounds[0])
                and (bounds[1] is None or evaluated["score"] <= bounds[1]))
            or (match["status"] == "matches") is not evaluated["within_range"]
            or match.get("market_id") != setup.get("market_id")
            or match.get("symbol") != setup.get("symbol")
            or data.get("symbol") != setup.get("symbol")):
        model_view["plan_score_context"] = unavailable
        return model_view
    market_id = data.get("market_id")
    if market_id is None:
        catalog = DEFAULT_ASSET_CATALOG.get(str(setup.get("symbol") or "").upper()) or {}
        if (setup.get("market_id") is not None
                or catalog.get("asset_class") not in {"stock", "etf"}
                or setup.get("pair_identity") != "unknown"
                or data.get("pair") is not None):
            model_view["plan_score_context"] = unavailable
            return model_view
        scope = "legacy_owner_asset_market_null"
    elif (type(market_id) is int and market_id > 0
          and setup.get("market_id") == market_id
          and setup.get("pair_identity") == "verified"
          and setup.get("pair") == data.get("pair")
          and score_data.get("pair") == data.get("pair")
          and isinstance(data.get("pair"), str)):
        scope = "exact_stored_market"
    else:
        model_view["plan_score_context"] = unavailable
        return model_view
    model_view["plan_score_context"] = {
        "status": "verified_score_evaluation",
        "scope": scope,
        "setup_id": setup_id,
        "saved_condition": {"min_benchmark_score": bounds[0], "max_benchmark_score": bounds[1]},
        "current_score": data["benchmark_score"],
        "evaluated_display_score": evaluated["score"],
        "comparison_status": match["status"],
        "score_within_saved_band": evaluated["within_range"],
        "trade_pair_identity": setup["pair_identity"],
        "saved_trade_pair": setup.get("pair") if scope == "exact_stored_market" else None,
        "score_report_date": data.get("as_of"),
        "supporting_registration": support,
        "historical_score_causality": "not_attested",
        "action_authority": "none",
    }
    return model_view
