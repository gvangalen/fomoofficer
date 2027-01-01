"""Revalidate a single saved-plan subject for one explicitly scoped owner READ."""

from collections.abc import Mapping

from backend.services.finn_v2_tool_adapters.setup_market_identity import (
    attested_saved_setup_pair, saved_symbol_matches_market,
)
from backend.services.portfolio_overview_service import canonical_portfolio_selector


def _requested_pair(inputs):
    try:
        base, quote = canonical_portfolio_selector(inputs.get("asset"), inputs.get("quote_currency"))
    except ValueError:
        return None
    return f"{base}/{quote}" if base and quote else None


def requested_dimensions(call):
    """Only explicit chart and instrument coordinates of a current focused READ."""
    if (call.name != "get_active_plan_and_strategy" or call.operation_id is not None
            or call.selection_scope != "single_subject" or call.inputs.get("environment") is not None
            or call.answer_mode in {"choose", "compare"} or call.setup_names
            or call.user_reference or call.target_reference or call.evaluation_operation_id is not None
            or call.inputs.get("reference") not in {None, "current_request", "previous_response"}
            or any(call.inputs.get(k) is not None for k in (
                "setup_name", "setup_id", "bot_id", "bot_name", "strategy_id", "strategy_name",
                "_clicked_setup_id", "_selected_feed_setup_id"))):
        return None
    pair = _requested_pair(call.inputs)
    period = call.inputs.get("timeframe")
    return (pair, period) if pair else None


async def fresh_setup_for_period(repo, *, owner, pair, period, options=None):
    """Only one verified current owner row may supply an ID. No first/default fallback."""
    if type(owner) is not int or owner < 1:
        return None
    rows = await repo.get_user_setups(owner)
    if not isinstance(rows, list) or not 1 <= len(rows) < 200:
        return None
    candidates = []
    for item in rows:
        if not isinstance(item, Mapping):
            return None
        row = dict(item)
        if type(row.get("user_id")) is not int or row["user_id"] != owner:
            return None
        current = attested_saved_setup_pair(row)
        if (not isinstance(row.get("timeframe"), str) or not row["timeframe"].strip()):
            if current == pair or saved_symbol_matches_market(row.get("symbol"), *pair.split("/")):
                return None
            continue
        if period and row.get("timeframe") != period:
            continue
        if current == pair:
            candidates.append(row)
        elif not current:
            # An unverifiable sibling on this instrument defeats uniqueness.
            if saved_symbol_matches_market(row.get("symbol"), *pair.split("/")):
                return None
    if len(candidates) != 1:
        if options is not None and 1 < len(candidates) <= 8:
            # Expose only current typed alternatives, never IDs, names, page
            # hints or a history-selected default in an ambiguous cohort.
            from backend.domain.finn_v2_setup_input_catalog import FinnV2SetupInputCatalog
            for row in candidates:
                saved = row["timeframe"]
                if FinnV2SetupInputCatalog.canonical_timeframe(saved) != saved:
                    return None
            for row in candidates:
                saved_type = row.get("setup_type")
                options.append({
                    "timeframe": row["timeframe"],
                    "setup_type": saved_type if saved_type in ("dca", "swing", "scalp") else None,
                })
        return None
    item = candidates[0]
    return item if (type(item.get("id")) is int and item["id"] > 0
                    and type(item.get("market_id")) is int and item["market_id"] > 0) else None


def checked_parent(rows, *, subject, owner):
    """Match the entire fresh result before releasing anything about this subject."""
    from backend.services.finn_v2_plan_observation import _resolve
    roles = {"read_active_setup", "read_linked_strategy", "read_linked_bot", "read_bot_status"}
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        return False
    focused = [row for row in rows if row.get("scope") in roles]
    if (len(focused) != 4 or {row["scope"] for row in focused} != roles
            or any(row.get("status") != "completed"
                   or not isinstance(row.get("data"), dict)
                   or row.get("freshness") in {"expired", "stale"}
                   or row.get("availability") != "available"
                   for row in focused)):
        return False
    current = _resolve(focused, owner)
    return bool(current and current.get("measured_at")
                and current["setup_id"] == subject["id"]
                and current["market_id"] == subject["market_id"]
                and current["pair"] == attested_saved_setup_pair(subject)
                and current["facts"]["saved_setup"].get("timeframe") == subject["timeframe"])
