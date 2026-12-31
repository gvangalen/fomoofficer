from __future__ import annotations
from decimal import Decimal

import json
import math
from typing import Any

from backend.domain.finn_dca_plan_contract import is_confirmed_dca_amount_rule
from backend.engine.decision_validator import DecisionCurveError, validate_decision_curve

from backend.schemas.finn_v2_evidence_schema import LinkedStrategyData
from backend.engine.curve_engine import calculate_position_size
from backend.domain.entry_signal import validate_entry_signal
from backend.services.finn_v2_tool_adapters.setup_market_identity import (
    attested_saved_setup_pair, saved_symbol_matches_market)


def saved_amount_curve(strategy: dict, raw_data: dict) -> dict | None:
    """Describe the stored sizing rule, never a screen preset, new order or actual fill."""
    if (strategy.get("execution_mode") != "custom"
            or strategy.get("plan_on_hold") or strategy.get("ambiguous_plan")):
        return None
    # The engine uses the strategy snapshot. A template may have changed.
    curve = strategy.get("decision_curve")
    if curve is None and strategy.get("decision_curve_id") is None:
        curve = raw_data.get("decision_curve")
    if isinstance(curve, str):
        try:
            curve = json.loads(curve)
        except ValueError:
            curve = None
    if not isinstance(curve, dict):
        return {"name": None, "source": "saved_strategy", "rule_status": "unverified"}
    # A linked ID must be corroborated by the owner/content join. Older inline
    # strategies have no catalogue row; only their own saved label is evidence.
    label = strategy.get("linked_curve_name") if strategy.get("decision_curve_id") is not None else (
        raw_data.get("decision_curve_name") or curve.get("name"))
    if not isinstance(label, str) or not 1 <= len(label.strip()) <= 120 or not label.isprintable():
        label = None
    evidence = {"name": label.strip() if label else None, "source": "saved_strategy",
                "rule_status": "unverified"}
    points = curve.get("points")
    if not isinstance(points, list) or not 2 <= len(points) <= 64 or not all(
        isinstance(point, dict) and all(type(point.get(k)) in (int, float, Decimal, str)
                                        for k in ("x", "y")) for point in points
    ):
        return evidence
    interpolation = curve.get("interpolation", "linear")
    if interpolation not in ("linear", "step"):
        return evidence
    try:
        if (curve.get("input") == "benchmark_score" and curve.get("weights_policy") not in
                ("current_user_preferences", "current_market_benchmark_weights")):
            return evidence
        if not isinstance(curve.get("input"), str):
            return evidence
        # Canonical five-zone step policies start at zero but have no
        # artificial endpoint at 100. Only the exact engine contract may
        # attest these stored rules, not a user-provided JSON marker alone.
        if raw_data.get("dca_amount_semantics") == "planned_exact":
            if not is_confirmed_dca_amount_rule({
                # Split DCA strategy rows can omit the parent's type.
                # Compare the sizing rule only; never populate setup_type from this.
                "setup_type": strategy.get("existing_setup_type") or strategy.get("setup_type") or "dca",
                "execution_mode": strategy["execution_mode"], "base_amount": strategy.get("base_amount"),
                "decision_curve": curve, "dca_amount_semantics": "planned_exact",
            }):
                return evidence
        else:
            validate_decision_curve(curve)
        lower = float(curve.get("min_multiplier", 0.1))
        upper = float(curve.get("max_multiplier", 3.0))
        if (not all(math.isfinite(float(p["x"])) and math.isfinite(float(p["y"])) for p in points)
                or not (math.isfinite(lower) and math.isfinite(upper) and 0 <= lower <= upper)):
            return evidence
        ordered = sorted(points, key=lambda p: float(p["x"]))
        rules = [{"score": float(p["x"]), "multiplier": float(p["y"])} for p in ordered]
    except (DecisionCurveError, TypeError, ValueError, OverflowError):
        return evidence
    return {
        **evidence, "rule_status": "saved_before_limits_not_execution",
        "score_input": curve["input"], "interpolation": interpolation,
        "weights_policy": curve.get("weights_policy") if curve["input"] == "benchmark_score" else None,
        "min_multiplier": lower, "max_multiplier": upper, "points": rules,
    }


def saved_strategy_terms(strategy: dict, raw_data: dict) -> dict:
    """Persisted sizing and price levels are independent of market and order evidence."""
    stored_mode = strategy.get("execution_mode")
    usable = not (strategy.get("plan_on_hold") or strategy.get("ambiguous_plan"))
    mode = {"custom": "curve", "fixed": "fixed"}.get(stored_mode) if usable else None
    curve = saved_amount_curve(strategy, raw_data)
    terms = {}
    if mode:
        terms["saved_amount_mode"] = mode
    if curve:
        terms["saved_amount_curve"] = curve
    if strategy.get("base_amount") is not None:
        terms.update(base_amount=StrategyToolAdapter._coerce_float(strategy["base_amount"]), currency="EUR")
    return terms


def saved_trade_levels(strategy: dict, raw_data: dict) -> dict:
    """A stored price unit can be confirmed without a broker trading pair."""
    targets = strategy.get("targets")
    if isinstance(targets, str):
        targets = [item.strip() for item in targets.split(",") if item.strip()]
    elif not isinstance(targets, list):
        targets = []
    # Old strategies received an implicit EUR default. Only an explicitly
    # confirmed saved quote can be presented as the unit of trade levels.
    confirmed = raw_data.get("price_currency_confirmed") is True
    saved_currency = raw_data.get("price_currency") if confirmed else None
    if confirmed and saved_currency is None:
        saved_currency = strategy.get("price_currency")
    if str(saved_currency or "").upper() not in {"EUR", "USD", "USDT"}:
        confirmed = False
        saved_currency = None
    return {
        "entry": StrategyToolAdapter._numeric_text(strategy.get("entry")),
        "stop_loss": StrategyToolAdapter._numeric_text(strategy.get("stop_loss")),
        "targets": [StrategyToolAdapter._numeric_text(item) for item in targets],
        "price_currency": str(saved_currency).upper() if confirmed else None,
        "price_currency_status": "confirmed" if confirmed else "unconfirmed",
    }


def strategy_settings(strategy: dict) -> dict:
    stored = strategy.get("data")
    if isinstance(stored, str):
        try:
            stored = json.loads(stored)
        except (TypeError, ValueError):
            stored = {}
    return stored if isinstance(stored, dict) else {}


class StrategyToolAdapter:
    async def execute(self, *, strategy: dict, resolution_source: str, **_kwargs):
        raw_data = strategy_settings(strategy)
        try:
            entry_signal = (validate_entry_signal(raw_data["entry_signal"])
                            if raw_data.get("entry_signal") is not None else None)
        except ValueError:
            entry_signal = None
        terms = saved_strategy_terms(strategy, raw_data)
        saved_curve = terms.get("saved_amount_curve")
        dca_rule = ({} if saved_curve and saved_curve["rule_status"] == "unverified"
                    else self._dca_amount_rule(strategy, raw_data))
        instrument = {"symbol": strategy.get("setup_symbol") or strategy.get("symbol") or raw_data.get("symbol"),
                      "market_id": strategy.get("setup_market_id"),
                      "quote_currency": strategy.get("market_quote_currency"),
                      "market_asset_symbol": strategy.get("market_asset_symbol"),
                      "market_active": strategy.get("market_active"),
                      "venue": strategy.get("market_venue")}
        attested_pair = attested_saved_setup_pair(instrument)
        if (strategy.get("market_id") != strategy.get("setup_market_id")
                or not saved_symbol_matches_market(
                    strategy.get("symbol") or raw_data.get("symbol") or instrument["symbol"],
                    str(instrument.get("market_asset_symbol") or "").upper(),
                    str(instrument.get("quote_currency") or "").upper())):
            attested_pair = None
        payload = LinkedStrategyData(
            strategy_id=strategy.get("id"),
            setup_id=strategy.get("setup_id"),
            name=strategy.get("name"),
            symbol=(attested_pair or "/").split("/", 1)[0]
                   or strategy.get("symbol") or raw_data.get("symbol") or strategy.get("setup_symbol"),
            market_id=strategy.get("market_id"),
            quote_currency=attested_pair.split("/", 1)[1] if attested_pair else None,
            pair=attested_pair,
            pair_identity="verified" if attested_pair else "unknown",
            timeframe=strategy.get("timeframe") or raw_data.get("timeframe") or strategy.get("setup_timeframe"),
            execution_mode=strategy.get("execution_mode"),
            risk_profile=strategy.get("risk_profile"),
            **saved_trade_levels(strategy, raw_data),
            entry_type=self._entry_type(strategy, raw_data),
            entry_signal=entry_signal,
            setup_name=strategy.get("setup_name"),
            setup_type=strategy.get("existing_setup_type") or strategy.get("setup_type"),
            **terms,
            **dca_rule,
        )
        return {
            "data": payload,
            "summary": {"title": "linked_strategy", "strategy_id": payload.strategy_id, "setup_id": payload.setup_id},
            "as_of": strategy.get("created_at"),
            "resolution_source": resolution_source,
            "source": "strategies",
            "schema_name": "LinkedStrategyData",
            "entity_type": "strategy",
            "entity_id": str(payload.strategy_id),
            "asset": payload.symbol,
        }

    @staticmethod
    def _numeric_text(value):
        # Pydantic v1 represented numeric evidence as strings. Convert only
        # scalar numbers here; structured values still fail schema validation.
        return str(value) if isinstance(value, (int, float, Decimal)) else value

    def _entry_type(self, strategy: dict[str, Any], raw_data: dict[str, Any]) -> str | None:
        explicit = raw_data.get("entry_type")
        if explicit is not None:
            return str(explicit)
        return str(strategy.get("entry_type")) if strategy.get("entry_type") is not None else None

    @staticmethod
    def _coerce_float(value: Any) -> float | None:
        try:
            return float(value) if value is not None else None
        except (TypeError, ValueError):
            return None

    def _dca_amount_rule(self, strategy: dict[str, Any], raw_data: dict[str, Any]) -> dict[str, Any]:
        if raw_data.get("dca_amount_semantics") != "planned_exact":
            return {}
        base = self._coerce_float(strategy.get("base_amount"))
        if base is None:
            return {}
        if strategy.get("execution_mode") == "fixed":
            return {"dca_amount_mode": "fixed"}
        curve = strategy.get("decision_curve") or raw_data.get("decision_curve")
        if isinstance(curve, str):
            try:
                curve = json.loads(curve)
            except (TypeError, ValueError):
                return {}
        if not isinstance(curve, dict) or curve.get("interpolation") != "step":
            return {}
        points = curve.get("points")
        if not isinstance(points, list) or len(points) not in {4, 5}:
            return {}
        try:
            ordered = sorted(points, key=lambda point: float(point["x"]))
            five_zones = len(ordered) == 5
            if five_zones:
                bands = [
                    (float(point["x"]), float(ordered[index + 1]["x"])
                     if index + 1 < len(ordered) else None, float(point["y"]))
                    for index, point in enumerate(ordered)
                ]
            else:
                low = float(ordered[1]["x"])
                high = float(ordered[2]["x"])
                bands = [
                    (0.0, low, float(ordered[0]["y"])),
                    (low, high, float(ordered[1]["y"])),
                    (high, None, float(ordered[2]["y"])),
                ]
            return {
                "dca_amount_mode": "score_bands",
                "score_source": curve.get("input"),
                "score_weights": None,
                "score_weights_policy": curve.get("weights_policy"),
                "low_threshold": None if five_zones else low,
                "high_threshold": None if five_zones else high,
                "low_score_percent": None if five_zones else round(100 * float(ordered[0]["y"]), 2),
                "mid_score_percent": None if five_zones else round(100 * float(ordered[1]["y"]), 2),
                "high_score_percent": None if five_zones else round(100 * float(ordered[2]["y"]), 2),
                "benchmark_zone_percents": ([round(100 * float(point["y"]), 2) for point in ordered]
                                            if five_zones else None),
                "dca_score_bands": [
                    {
                        "from_score_inclusive": start,
                        "to_score_exclusive": end,
                        "percent_of_base": round(100 * multiplier, 2),
                        "planned_amount": calculate_position_size(
                            base, curve, start,
                            min_multiplier=curve.get("min_multiplier", 0.1),
                            max_multiplier=curve.get("max_multiplier", 3.0),
                        ),
                        "amount_status": "hypothetical_before_exposure_not_purchase",
                    }
                    for start, end, multiplier in bands
                ],
            }
        except (TypeError, ValueError, KeyError):
            return {}
