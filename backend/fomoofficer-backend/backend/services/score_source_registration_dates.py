"""Stored indicator registration dates before legacy UTC display conversion.

The score source tables keep naive DateTime values. Their calendar dates are
available; their original zone, event-time precision and physical instant are
not attested by that storage contract.
"""

from __future__ import annotations

from datetime import date, datetime
from math import isfinite
import re
from typing import Any

from backend.utils.scoring_utils import normalize_indicator_name


_NAIVE_CALENDAR = re.compile(
    r"\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?)?\Z"
)


def _finite_score(value: object) -> bool:
    return type(value) is int or (type(value) is float and isfinite(value))


def stored_registration_date(value: object) -> str | None:
    """Return only a date from a naive original stored value, never a UTC alias."""
    if isinstance(value, datetime):
        return value.date().isoformat() if value.tzinfo is None else None
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str) or not _NAIVE_CALENDAR.fullmatch(value):
        return None
    try:
        parsed = date.fromisoformat(value) if len(value) == 10 else datetime.fromisoformat(value).date()
    except ValueError:
        return None
    return parsed.isoformat()


def score_source_registration_provenance(assessment: dict[str, Any],
                                         verified_evidence: dict[str, Any]) -> dict[str, Any]:
    """Bind current source dates; link score evidence only via verified names.

    `verified_indicator_names` comes from the owner's row-by-row score snapshot
    diagnosis. An equal calendar date alone is not evidence that a saved score
    used the current source row.
    """
    components: dict[str, dict[str, str | None]] = {}
    normalized_rows: dict[str, dict[str, tuple[str, str | None] | None]] = {}
    returned_rows = 0
    dated_rows = 0
    for category, indicators in (assessment.get("component_source_observed_at") or {}).items():
        if not isinstance(category, str) or not isinstance(indicators, dict):
            continue
        # A partial assessment still returns its configured empty categories.
        # The model-view validator must see the exact same category shape.
        components.setdefault(category, {})
        for name, raw in indicators.items():
            if not isinstance(name, str):
                continue
            recorded = stored_registration_date(raw)
            components[category][name] = recorded
            returned_rows += 1
            dated_rows += recorded is not None
            canonical = normalize_indicator_name(name)
            if canonical in normalized_rows.setdefault(category, {}):
                normalized_rows[category][canonical] = None  # ambiguous identity
            else:
                normalized_rows[category][canonical] = (name, recorded)

    verified_names = assessment.get("verified_indicator_names") or {}
    scored: dict[str, dict[str, str]] = {}
    scored_rows = 0
    dated_scored_rows = 0
    for category, indicators in (verified_evidence or {}).items():
        if not isinstance(category, str) or not isinstance(indicators, dict):
            continue
        allowed = verified_names.get(category) if isinstance(verified_names, dict) else None
        if not isinstance(allowed, (list, tuple, set)):
            continue
        allowed_names = {normalize_indicator_name(str(name)) for name in allowed}
        for name, item in indicators.items():
            if (not isinstance(name, str) or not isinstance(item, dict)
                    or not _finite_score(item.get("score"))):
                continue
            scored_rows += 1
            if item.get("source_observed_at") is None:
                continue
            canonical = normalize_indicator_name(name)
            source = normalized_rows.get(category, {}).get(canonical)
            if canonical not in allowed_names or not isinstance(source, tuple) or source[1] is None:
                continue
            scored.setdefault(category, {})[name] = source[1]
            dated_scored_rows += 1

    return {
        "basis": "owner_indicator_rows_pre_legacy_display",
        "component_dates": components,
        "scored_evidence_dates": scored,
        "completeness": {
            "scope": "returned_configured_source_rows_only",
            "returned_component_rows": returned_rows,
            "stored_component_dates_present": dated_rows,
            "returned_scored_evidence_rows": scored_rows,
            "verified_scored_evidence_dates_present": dated_scored_rows,
            "configured_total_known": False,
        },
    }


def model_safe_score_registration_provenance(data: dict[str, Any],
                                              provenance: object) -> dict[str, Any] | None:
    """Reject absent/malformed provenance instead of reading legacy +00 fields."""
    if not isinstance(provenance, dict) or provenance.get("basis") != "owner_indicator_rows_pre_legacy_display":
        return None
    components = provenance.get("component_dates")
    scored = provenance.get("scored_evidence_dates")
    counts = provenance.get("completeness")
    original_components = data.get("component_source_observed_at") or {}
    original_evidence = data.get("indicator_evidence") or {}
    if not all(isinstance(value, dict) for value in (components, scored, counts,
                                                     original_components, original_evidence)):
        return None
    clean_components: dict[str, dict[str, str | None]] = {}
    clean_scored: dict[str, dict[str, str]] = {}
    if set(components) != set(original_components):
        return None
    for category, indicators in components.items():
        source_indicators = original_components.get(category)
        if not isinstance(category, str) or not isinstance(indicators, dict) or not isinstance(source_indicators, dict):
            return None
        if set(indicators) != set(source_indicators):
            return None
        clean_components[category] = {}
        for name, recorded in indicators.items():
            if not isinstance(name, str) or name not in source_indicators:
                return None
            if recorded is not None and (not isinstance(recorded, str)
                                         or len(recorded) != 10
                                         or stored_registration_date(recorded) != recorded):
                return None
            clean_components[category][name] = recorded
    for category, indicators in scored.items():
        evidence = original_evidence.get(category)
        if not isinstance(category, str) or not isinstance(indicators, dict) or not isinstance(evidence, dict):
            return None
        for name, recorded in indicators.items():
            evidence_item = evidence.get(name)
            if (not isinstance(name, str) or not isinstance(evidence_item, dict)
                    or not _finite_score(evidence_item.get("score"))
                    or evidence_item.get("source_observed_at") is None
                    or not isinstance(recorded, str)
                    or stored_registration_date(recorded) != recorded):
                return None
            component_matches = [value for source_name, value in clean_components.get(category, {}).items()
                                 if normalize_indicator_name(source_name) == normalize_indicator_name(name)]
            if len(component_matches) != 1 or component_matches[0] != recorded:
                return None
            clean_scored.setdefault(category, {})[name] = recorded
    # One scored source row cannot certify two aliases of the same indicator.
    # Reject the certificate rather than counting both as dated support.
    for indicators in original_evidence.values():
        if not isinstance(indicators, dict):
            continue
        canonical_names: set[str] = set()
        for name, item in indicators.items():
            if not isinstance(name, str) or not isinstance(item, dict) or not _finite_score(item.get("score")):
                continue
            canonical = normalize_indicator_name(name)
            if canonical in canonical_names:
                return None
            canonical_names.add(canonical)
    expected = {
        "scope": "returned_configured_source_rows_only",
        "returned_component_rows": sum(len(items) for items in clean_components.values()),
        "stored_component_dates_present": sum(date is not None for items in clean_components.values()
                                              for date in items.values()),
        "returned_scored_evidence_rows": sum(
            _finite_score(item.get("score"))
            for indicators in original_evidence.values() if isinstance(indicators, dict)
            for item in indicators.values() if isinstance(item, dict)),
        "verified_scored_evidence_dates_present": sum(len(items) for items in clean_scored.values()),
        "configured_total_known": False,
    }
    scored_count = counts.get("returned_scored_evidence_rows")
    if (counts != expected or type(scored_count) is not int
            or scored_count < expected["verified_scored_evidence_dates_present"] or scored_count < 0
            or scored_count > expected["returned_component_rows"]):
        return None
    return {"component_dates": clean_components, "scored_evidence_dates": clean_scored,
            "completeness": expected}


def score_support_registration_range(data: dict[str, Any],
                                     registered: dict[str, Any]) -> dict[str, Any]:
    """Summarize only the scored, verified rows in this owner score result.

    A minimum over a partial set is not the oldest source of the score. The
    stored dates do not attest a physical observation time or time zone.
    """
    counts = registered["completeness"]
    dates = [recorded for indicators in registered["scored_evidence_dates"].values()
             for recorded in indicators.values()]
    scored_count = counts["returned_scored_evidence_rows"]
    score = data.get("benchmark_score")
    available_score = _finite_score(score) and data.get("source_status") == "available"
    complete = available_score and scored_count > 0 and scored_count == len(dates)
    return {
        "score_binding": {
            "symbol": data.get("symbol"), "pair": data.get("pair"),
            "market_id": data.get("market_id"),
            "report_date": data.get("as_of"),
            "benchmark_score": score if available_score else None,
        },
        "basis": "verified_scored_indicator_stored_registration_dates",
        "oldest_date": min(dates) if complete else None,
        "newest_date": max(dates) if complete else None,
        "precision": "calendar_date_only", "source_zone": "unknown",
        "zone_verified": False, "instant": None,
        "coverage": {
            "returned_scored_rows": scored_count,
            "dated_scored_rows": len(dates),
            "configured_total_known": False,
            "status": "complete_returned_scored_rows" if complete else "partial_or_unknown",
        },
    }
