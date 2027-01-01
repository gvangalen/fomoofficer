"""Exact saved-value partitions for the model's own comparisons.

No user intent, selection, recommendation or answer processing belongs here.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re
from typing import Any


def _subject_dimensions(row: dict) -> dict:
    """Use only parent terms. A chart interval and an acquisition cadence are independent."""
    kind = row.get("setup_type")
    kind = kind if type(kind) is str and kind in ("trade", "dca") else None
    frequency = row.get("dca_frequency")
    schedule = frequency if kind == "dca" and type(frequency) is str and frequency in (
        "daily", "weekly", "monthly") else None
    return {
        "setup_type": kind,
        "chart_interval": row.get("timeframe") if isinstance(row.get("timeframe"), str) else None,
        "purchase_cadence": schedule,
    }


def saved_condition_partitions(data: dict[str, Any]) -> dict[str, Any]:
    """Group equal typed values only within uniquely identified returned rows."""
    rows = data.get("setups")
    scope = {"scope": "returned_setup_rows_only", "selects_setup": False}
    if not isinstance(rows, list) or not rows or any(
        not isinstance(row, dict) or type(row.get("setup_id")) is not int
        or row["setup_id"] <= 0 for row in rows
    ):
        return {**scope, "status": "unavailable", "reason": "invalid_returned_identity"}
    ids = [row["setup_id"] for row in rows]
    if len(set(ids)) != len(ids):
        return {**scope, "status": "unavailable", "reason": "duplicate_returned_identity"}

    fields: dict[str, Any] = {}
    for field in ("timeframe", "setup_type", "min_benchmark_score", "max_benchmark_score"):
        groups: dict[Any, dict[str, Any]] = {}
        unknown: list[int] = []
        not_configured: list[int] = []
        numeric = field.endswith("_score")
        for row in rows:
            value = row.get(field)
            if numeric and field in row and value is None:
                not_configured.append(row["setup_id"])
                continue
            if numeric:
                # PostgreSQL NUMERIC reaches this model view as a JSON-safe
                # decimal string. Parse only the numeric grammar of this typed
                # field; never coerce booleans, arbitrary text or nonfinite values.
                text = str(value) if type(value) in (int, float, str, Decimal) else ""
                valid = (len(text) <= 128 and bool(re.fullmatch(
                    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?", text)))
                try:
                    key = Decimal(text) if valid else None
                except (InvalidOperation, ValueError, OverflowError):
                    key = None
                valid = key is not None and key.is_finite() and 0 <= key <= 100
            else:
                valid = isinstance(value, str) and bool(value.strip())
                key = value if valid else None
            if not valid:
                unknown.append(row["setup_id"])
                continue
            groups.setdefault(key, {"value": value, "setup_ids": []})["setup_ids"].append(row["setup_id"])
        fields[field] = {"equal_value_groups": list(groups.values()),
                         "unknown_setup_ids": unknown,
                         **({"not_configured_setup_ids": not_configured} if numeric else {})}
    return {
        **scope, "status": "completed",
        "inventory_count_scope": data.get("inventory_count_scope"),
        "subjects": [{"setup_id": row["setup_id"], "name": row.get("name"),
                      "symbol": row.get("symbol"), "pair": row.get("pair"),
                      "pair_identity": row.get("pair_identity"),
                      **_subject_dimensions(row)} for row in rows],
        "fields": fields,
        "meaning": (
            "Each group contains returned setup IDs with the same saved value for that field. "
            "Different groups differ in the grouped field; other fields require separate comparison. "
            "Unknown values cannot prove equality or difference. "
            "A null score bound is not configured, not a numeric zero. Timeframe is a chart interval, "
            "not a DCA purchase schedule. Compare all user constraints on the SAME subject; "
            "purchase_cadence is the saved recurrence, not a fill. A shared pair alone is not ambiguity "
            "when the requested kind, cadence or other saved attributes distinguish the subject. "
            "Unknown fields are not exclusions. These groups neither select a plan nor describe other account rows."
        ),
    }
