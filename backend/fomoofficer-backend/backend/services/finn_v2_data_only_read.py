"""Local-only READ experiment: approved owner reads, natural model answer.

This module grants no action or selection authority. The catalog still validates
arguments and the existing read executor binds every personal query to the run
owner. A disabled flag leaves the ordinary FINN path unchanged.
"""

from __future__ import annotations

import os
import re
from copy import deepcopy
from dataclasses import replace
from datetime import datetime
from typing import Any

from backend.services.finn_v2_responses_tool_catalog import (
    FinnResponsesToolCall, FinnResponsesToolCatalog, FinnResponsesToolError,
)


READ_TOOL_NAMES = frozenset({
    "get_my_profile_and_risk_style", "get_profile_portfolio_and_bots",
    "get_active_asset_context",
    "get_market_snapshot", "get_indicator_snapshot",
    "get_current_technical_snapshot", "get_portfolio_and_exposure",
    "get_saved_bots", "get_decision_history", "get_saved_setup_inventory",
    "get_personal_coaching_context", "get_personal_asset_outlook",
    "get_forward_returns", "get_current_asset_scores",
    "get_setup_market_matches", "get_closed_trade_review",
    "get_owner_resource_by_id",
})

_ASSET_TOKEN = re.compile(r"[A-Za-z0-9._-]{1,24}")
_CAPTION = re.compile(r"(?P<name>.+?)\s*\((?P<symbol>[A-Za-z0-9._-]{1,24})\)")


def _exact_catalog_names(asset: dict[str, Any]) -> set[str]:
    names = (asset.get("symbol"), asset.get("display_name"),
             *(asset.get("aliases") or ()))
    return {name.strip().casefold() for name in names
            if isinstance(name, str) and name.strip()}


async def _catalog_candidates(session: Any, reference: str) -> dict[str, bool | None] | None:
    """Return exact registered matches; None means the bounded search was incomplete."""
    from backend.infrastructure.repositories.asset_catalog_repository import AssetCatalogRepository
    from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG

    repo = AssetCatalogRepository(session)
    rows = await repo.lookup_exact_reference(reference, limit=101)
    if len(rows) >= 101:
        return None
    normalized = reference.casefold()
    candidates = {
        row["symbol"].upper(): row.get("is_active")
        if type(row.get("is_active")) is bool else None
        for row in rows
        if isinstance(row, dict) and isinstance(row.get("symbol"), str)
        and normalized in _exact_catalog_names(row)
    }
    static = {
        symbol for symbol, row in DEFAULT_ASSET_CATALOG.items()
        if normalized in _exact_catalog_names(row)
    }
    if static:
        overrides = await repo.get_assets(sorted(static))
        for symbol in static:
            row = overrides.get(symbol) or {}
            active = row.get("is_active", True)
            candidates[symbol] = active if type(active) is bool else None
    return candidates


async def _owner_exact_symbol(session: Any, user_id: int, reference: str) -> bool | None:
    """A catalog-absent symbol may still exist in this owner's saved resources."""
    from backend.infrastructure.repositories.setup_repository import SetupRepository
    from backend.infrastructure.repositories.bot_repository import BotRepository

    setups = await SetupRepository(session).get_all_setups(user_id)
    bots = await BotRepository(session).get_bot_configs(user_id)
    if any(str(row.get("symbol") or "").casefold() == reference.casefold()
           for row in (*setups, *bots)):
        return True
    return None if len(setups) >= 200 else False


async def resolve_read_asset_reference(
    session: Any, *, user_id: int, raw: str,
) -> tuple[str, str | None, bool | None, str] | dict[str, Any]:
    """Normalize a model lookup, distinguishing unknown from zero owner rows."""
    reference = raw.strip()
    if not reference or len(reference) > 120 or any(ord(char) < 32 for char in reference):
        return {"status": "unavailable", "reason": "asset_reference_invalid", "results": []}
    base, separator, requested_quote = reference.rpartition("/")
    if separator:
        if not base or "/" in base or not _ASSET_TOKEN.fullmatch(requested_quote):
            return {"status": "unavailable", "reason": "asset_reference_invalid", "results": []}
        reference = base.strip()
        requested_quote = requested_quote.upper()
    else:
        requested_quote = None
    caption = _CAPTION.fullmatch(reference)
    labels = [reference] if caption is None else [caption["name"].strip(), caption["symbol"]]
    try:
        candidate_sets = []
        for label in labels:
            matches = await _catalog_candidates(session, label)
            if matches is None:
                return {"status": "unavailable", "reason": "asset_catalog_incomplete", "results": []}
            candidate_sets.append(matches)
        if caption is not None and not all(candidate_sets):
            return {"status": "unavailable", "reason": "asset_reference_caption_unverified",
                    "results": []}
        resolved: dict[str, bool | None] = dict(candidate_sets[0])
        for candidates in candidate_sets[1:]:
            resolved = {symbol: active for symbol, active in resolved.items()
                        if symbol in candidates}
        if caption is not None and not resolved:
            return {"status": "unavailable", "reason": "asset_reference_caption_conflict",
                    "results": []}
        resolution_source = "registered_catalog"
        if not resolved and caption is None and _ASSET_TOKEN.fullmatch(reference):
            own = await _owner_exact_symbol(session, user_id, reference)
            if own is None:
                return {"status": "unavailable", "reason": "asset_owner_lookup_incomplete", "results": []}
            if own:
                resolved[reference.upper()] = None
                resolution_source = "owner_exact_symbol"
    except Exception:
        return {"status": "unavailable", "reason": "asset_catalog_unavailable", "results": []}
    if not resolved:
        return {"status": "unavailable", "reason": "asset_reference_unresolved", "results": []}
    if len(resolved) > 1:
        return {"status": "needs_input", "reason": "asset_reference_ambiguous",
                "candidates": sorted(resolved)[:12], "results": []}
    symbol = next(iter(resolved))
    return symbol, requested_quote, resolved[symbol], resolution_source


def _read_time_provenance(result: dict[str, Any]) -> dict[str, Any]:
    """Present source clocks by role without promoting an unattested zone."""
    from backend.services.finn_v2_tool_adapters.display_source_moment import source_moment_provenance

    def unknown_zone_clock(value: Any, *, basis: str) -> dict[str, Any]:
        """Retain only calendar components from an original source representation."""
        raw = value.isoformat() if isinstance(value, datetime) else value
        parsed = None
        if isinstance(raw, str):
            try:
                parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            except ValueError:
                pass
        return {
            "basis": basis, "recorded_date": parsed.date().isoformat() if parsed else None,
            "recorded_time": (parsed.time().replace(tzinfo=None).isoformat()
                              if parsed and isinstance(raw, str)
                              and ("T" in raw or " " in raw) else None),
            "source_zone": "unknown", "zone_verified": False, "instant": None,
        }

    def attested_clock(value: Any, *, basis: str, unknown_basis: str) -> dict[str, Any]:
        clock = source_moment_provenance(value, basis=basis, zone_verified=True)
        return (clock if clock["zone_verified"] is True else
                unknown_zone_clock(value, basis=unknown_basis))

    shown = deepcopy(result)
    for row in shown.get("results") or []:
        if not isinstance(row, dict) or not isinstance(row.get("data"), dict):
            continue
        data = row["data"]
        if row.get("scope") == "read_review_history":
            for collection, prefix in (("paper_fills", "execution"),
                                       ("latest_bot_decisions", "decision"),
                                       ("referenced_bot_decisions", "decision"),
                                       ("recent_bot_decisions", "decision"),
                                       ("selected_feed_decision", "decision")):
                selected = data.get(collection)
                events = [selected] if isinstance(selected, dict) else selected or []
                for event in events:
                    if not isinstance(event, dict):
                        continue
                    raw = event.get(f"{prefix}_source_time_raw") or event.get(
                        "executed_at" if prefix == "execution" else "decision_at")
                    verified = event.get(f"{prefix}_time_zone_verified") is True
                    basis = event.get(f"{prefix}_time_basis") or "source_event_time_unspecified"
                    event[f"{prefix}_clock"] = (
                        attested_clock(raw, basis=basis,
                                       unknown_basis=f"{prefix}_source_calendar_without_zone")
                        if verified else unknown_zone_clock(
                            (event.get(f"{prefix}_source_time_raw")
                             if collection in {"paper_fills", "latest_bot_decisions",
                                               "referenced_bot_decisions"} else None),
                            basis=f"{prefix}_source_calendar_without_zone"))
                    if event[f"{prefix}_clock"]["zone_verified"] is not True:
                        key = "executed_at" if prefix == "execution" else "decision_at"
                        event.pop(key, None)
                        event.pop(f"{key}_amsterdam", None)
                        for alias in (f"{prefix}_source_time_raw", f"{prefix}_time_basis",
                                      f"{prefix}_time_zone_basis", f"{prefix}_time_zone_verified"):
                            event.pop(alias, None)
                    # The event instant does not attest separate safety,
                    # order, or ledger clocks, even when it is verified.
                    if prefix == "decision" and "safety_checked_at" in event:
                        event.pop("safety_checked_at")
                        event["safety_checked_at_clock"] = unknown_zone_clock(
                            None, basis="safety_check_calendar_without_source_zone")
                    if prefix == "execution":
                        for role in ("execution_recorded_at", "order_created_at",
                                     "order_updated_at", "ledger_first_execution_at",
                                     "ledger_last_execution_at"):
                            if role in event:
                                event.pop(role)
                                event[f"{role}_clock"] = unknown_zone_clock(
                                    None, basis=f"{role}_calendar_without_source_zone")
            for trade in data.get("closed_trades") or []:
                if not isinstance(trade, dict):
                    continue
                # The review's entry/exit originate in bot_ledger.ts, a
                # TIMESTAMP without a source zone. Inserting that value into
                # finn_trade_reviews TIMESTAMPTZ does not attest its zone.
                # Decision and price/FX evidence have separate clock origins.
                for field in ("entry_at", "exit_at"):
                    if field in trade:
                        trade.pop(field)
                        trade[f"{field[:-3]}_clock"] = unknown_zone_clock(
                            None, basis=f"closed_trade_{field[:-3]}_without_source_zone")
                if "paper_exit_decision_at" in trade:
                    trade.pop("paper_exit_decision_at")
                    trade["paper_exit_decision_clock"] = unknown_zone_clock(
                        None, basis="paper_exit_decision_without_source_zone")
                for parent, fields in (
                    ("paper_exit_evidence", ("source_price_at", "execution_source_price_at",
                                             "execution_fx_observed_at")),
                    ("plan_source_evidence", ("fx_as_of",)),
                    ("order_plan_evidence", ("fx_as_of",)),
                    ("finn_bot_origin", ("configured_at",)),
                    ("finn_proposal_outcome", ("executed_at",)),
                    ("finn_advice_outcome", ("decided_at",)),
                ):
                    nested = trade.get(parent)
                    if not isinstance(nested, dict):
                        continue
                    for field in fields:
                        if field in nested:
                            nested.pop(field)
                            nested[f"{field}_clock"] = unknown_zone_clock(
                                None, basis=f"{parent}_{field}_without_source_zone")
                lesson = trade.get("confirmed_lesson")
                if isinstance(lesson, dict) and "confirmed_at" in lesson:
                    confirmed = lesson.pop("confirmed_at")
                    lesson["confirmed_clock"] = (
                        attested_clock(confirmed, basis="owner_confirmed_lesson_capture",
                                       unknown_basis="lesson_confirmation_without_zone")
                        if (row.get("source") == "bot_decisions_and_finn_trade_reviews"
                            and lesson.get("source") == "user_confirmed_reflection_not_trade_fact_or_original_plan")
                        else unknown_zone_clock(None, basis="lesson_confirmation_without_zone"))
            # This aggregate mixes decision, execution, review and generated
            # moments. The typed records retain their individual clocks.
            row.pop("as_of", None)
            row.pop("as_of_legacy_utc_convention", None)
            if data.get("typed_items_complete") is True:
                data.pop("items", None)
                data["presentation_items_omitted_from_model_view"] = True
        if row.get("scope") == "read_portfolio":
            historical_capture = row.get("source") == "portfolio_value_snapshots_v2"
            if historical_capture:
                data["capture_clock"] = attested_clock(
                    row.get("as_of"), basis="historical_portfolio_snapshot_capture",
                    unknown_basis="historical_capture_without_zone")
                data["valuation_clock"] = unknown_zone_clock(
                    data.get("valuation_as_of"),
                    basis="stored_snapshot_effective_record_calendar")
                # The adapter repeats the snapshot capture in read_at. It is
                # not the time at which this owner read was performed.
                for key in ("read_at", "read_at_utc", "read_at_amsterdam",
                            "valuation_as_of", "valuation_as_of_utc",
                            "valuation_as_of_amsterdam"):
                    data.pop(key, None)
                snapshot = data.get("historical_snapshot")
                if isinstance(snapshot, dict):
                    snapshot.pop("source_min_at", None)
                    snapshot.pop("captured_at", None)
                row.pop("as_of", None)
            else:
                data["read_clock"] = (
                    attested_clock(data.get("read_at"), basis="owner_portfolio_retrieval",
                                   unknown_basis="portfolio_retrieval_without_zone")
                    if row.get("source") == "bot_portfolios" else
                    unknown_zone_clock(None, basis="portfolio_retrieval_without_zone"))
                data["valuation_clock"] = unknown_zone_clock(
                    None,
                    basis="portfolio_valuation_projection_without_source_zone")
                for bot in data.get("bots") or []:
                    if not isinstance(bot, dict):
                        continue
                    bot["valuation_effective_clock"] = unknown_zone_clock(
                        None, basis="bot_valuation_projection_without_source_zone")
                    bot["quote_source_clock"] = unknown_zone_clock(
                        bot.get("source_price_as_of"),
                        basis="portfolio_quote_source_calendar_without_zone")
                    bot["fx_source_clock"] = unknown_zone_clock(
                        None, basis="portfolio_fx_projection_without_source_zone")
                    for key in ("price_as_of", "source_price_as_of", "fx_as_of"):
                        bot.pop(key, None)
                for key in ("valuation_as_of", "valuation_as_of_utc",
                            "valuation_as_of_amsterdam", "read_at", "read_at_utc",
                            "read_at_amsterdam"):
                    data.pop(key, None)
                row.pop("as_of", None)
            for summary in (row.get("summary"), shown.get("summary")):
                if isinstance(summary, dict):
                    summary.pop("valuation_as_of", None)
                    summary.pop("valuation_as_of_amsterdam", None)
                    summary.pop("read_at_amsterdam", None)
                    if historical_capture:
                        summary.pop("bucket_start_utc", None)
        if row.get("scope") == "read_market_snapshot":
            raw = data.get("source_observed_source_time_raw")
            verified = (data.get("source_observed_zone_verified") is True
                        and row.get("source") == "market_data")
            data["market_source_clock"] = (
                attested_clock(
                    raw, basis="market_source_observation",
                    unknown_basis="market_source_calendar_without_zone")
                if verified else unknown_zone_clock(
                    raw, basis="market_source_calendar_without_zone"))
            source_ref = data.get("source_ref")
            if isinstance(source_ref, dict):
                source_ref.pop("source_observed_at_utc", None)
                source_ref.pop("source_observed_at_utc_legacy_convention", None)
            for key in ("source_observed_at_utc", "source_observed_at_amsterdam",
                        "source_observed_at_utc_legacy_convention", "source_observed_at",
                        "source_observed_source_time_raw", "source_observed_zone_verified",
                        "as_of"):
                data.pop(key, None)
            row.pop("as_of", None)
            row.pop("as_of_legacy_utc_convention", None)
        if row.get("scope") in {"read_technical_snapshot", "read_macro_snapshot"}:
            if row.get("scope") == "read_technical_snapshot":
                data["read_clock"] = (
                    attested_clock(data.get("read_at"), basis="technical_owner_retrieval",
                                   unknown_basis="technical_retrieval_without_zone")
                    if row.get("source") == "technical_indicators" else
                    unknown_zone_clock(None, basis="technical_retrieval_without_zone"))
                data.pop("read_at", None)
            for item in data.get("items") or []:
                if not isinstance(item, dict):
                    continue
                for field, role in (("timestamp", "record"),
                                    ("source_observed_at", "observation")):
                    if field in item:
                        item.pop(field)
                        item[f"{role}_clock"] = unknown_zone_clock(
                            None, basis=f"indicator_{role}_without_source_zone")
            row.pop("as_of", None)
            data["latest_source_clock"] = unknown_zone_clock(
                None, basis="indicator_latest_observation_without_source_zone")
        if row.get("scope") in {"read_asset_scores", "read_setup_market_matches"}:
            components = data.pop("component_source_observed_at", None)
            if isinstance(components, dict):
                data["component_source_clocks"] = {
                    component: {
                        indicator: unknown_zone_clock(
                            None, basis="score_component_observation_without_source_zone")
                        for indicator in indicators
                    }
                    for component, indicators in components.items()
                    if isinstance(indicators, dict)
                }
            if "oldest_indicator_source_observed_at" in data:
                data.pop("oldest_indicator_source_observed_at")
                data["oldest_indicator_clock"] = unknown_zone_clock(
                    None, basis="score_oldest_indicator_without_source_zone")
            for indicators in (data.get("indicator_evidence") or {}).values():
                if not isinstance(indicators, dict):
                    continue
                for item in indicators.values():
                    if isinstance(item, dict) and "source_observed_at" in item:
                        item.pop("source_observed_at")
                        item["source_clock"] = unknown_zone_clock(
                            None, basis="score_indicator_observation_without_source_zone")
            quote_ref = data.get("market_quote_source_ref")
            if isinstance(quote_ref, dict):
                quote_ref.pop("source_observed_at_utc", None)
        if row.get("scope") == "read_linked_bot":
            if "as_of" in row:
                row.pop("as_of")
                data["config_update_clock"] = unknown_zone_clock(
                    None, basis="bot_config_update_without_source_zone")
        if row.get("scope") == "read_bot_status":
            data["read_clock"] = (
                attested_clock(data.get("read_at"), basis="bot_status_owner_retrieval",
                               unknown_basis="bot_status_retrieval_without_zone")
                if row.get("source") == "bot_configs" else
                unknown_zone_clock(None, basis="bot_status_retrieval_without_zone"))
            data.pop("read_at", None)
            if "last_run" in data:
                data.pop("last_run")
                data["last_run_clock"] = unknown_zone_clock(
                    None, basis="bot_last_run_without_source_zone")
            decision = data.get("latest_decision")
            if isinstance(decision, dict):
                for field, role in (("decision_at", "decision"),
                                    ("safety_checked_at", "safety_check")):
                    if field in decision:
                        decision.pop(field)
                        decision[f"{role}_clock"] = unknown_zone_clock(
                            None, basis=f"bot_{role}_without_source_zone")
                decision.pop("decision_at_amsterdam", None)
            row.pop("as_of", None)
        if row.get("scope") == "read_latest_report":
            if "generated_at" in data:
                data.pop("generated_at")
                data["generation_clock"] = unknown_zone_clock(
                    None, basis="saved_report_generation_without_source_zone")
            data.pop("generated_at_amsterdam", None)
            snapshot = data.get("score_source_snapshot")
            if isinstance(snapshot, dict):
                assets = snapshot.get("assets")
                asset_rows = (assets if isinstance(assets, list) else
                              assets.values() if isinstance(assets, dict) else ())
                for asset in asset_rows:
                    if not isinstance(asset, dict):
                        continue
                    market = asset.get("market_snapshot")
                    if not isinstance(market, dict):
                        continue
                    for field in ("as_of", "source_observed_at", "source_observed_at_utc",
                                  "source_observed_at_amsterdam"):
                        market.pop(field, None)
                    market["source_clock"] = unknown_zone_clock(
                        None, basis="saved_report_market_observation_without_source_zone")
                    source_ref = market.get("source_ref")
                    if isinstance(source_ref, dict):
                        source_ref.pop("source_observed_at_utc", None)
    return shown

def workspace_navigation_hint(raw: Any) -> dict[str, Any]:
    """Bounded submitted UI data. Every identifier remains an untrusted lookup hint."""
    if not isinstance(raw, dict):
        return {}
    hint: dict[str, Any] = {
        "kind": "submitted_workspace_context",
        "authority": "navigation_hint_only",
    }
    route = raw.get("page")
    if isinstance(route, str) and re.fullmatch(r"/[A-Za-z0-9/_-]{1,100}", route):
        hint["route"] = route
    viewed = {key: raw[key] for key in ("bot_id", "setup_id", "strategy_id")
              if type(raw.get(key)) is int and 0 < raw[key] < 2**31}
    if viewed:
        hint["viewed_resource_ids"] = viewed
    instrument = {}
    for key in ("symbol", "quote_currency"):
        value = raw.get(key)
        if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,24}", value):
            instrument[key] = value
    pair = raw.get("pair")
    if isinstance(pair, str) and re.fullmatch(r"[A-Za-z0-9._-]{1,24}/[A-Za-z0-9._-]{1,24}", pair):
        instrument["pair"] = pair
    elif "symbol" in instrument and "quote_currency" in instrument:
        instrument["pair"] = f"{instrument['symbol']}/{instrument['quote_currency']}"
    if instrument:
        hint["viewed_instrument"] = instrument
    if type(raw.get("is_live")) is bool:
        hint["viewed_environment"] = "live" if raw["is_live"] else "paper"
    elif raw.get("environment") in ("paper", "live"):
        hint["viewed_environment"] = raw["environment"]
    return hint if len(hint) > 2 else {}


def enabled() -> bool:
    """The existing private local lab switch; production has a separate gate."""
    return (os.getenv("APP_ENV") == "local_finn"
            and os.getenv("FINN_DATA_ONLY_READ_EXPERIMENT") == "1")


def _production_canary_owner() -> int | None:
    if (os.getenv("APP_ENV") != "production"
            or os.getenv("FINN_READ_COACH_CANARY_ENABLED") != "1"):
        return None
    raw = os.getenv("FINN_READ_COACH_CANARY_OWNER_IDS", "")
    if (not raw or not raw.isascii() or not raw.isdecimal()
            or raw[0] == "0" or len(raw) > 10):
        return None
    owner_id = int(raw)
    return owner_id if owner_id <= 2**31 - 1 else None


def designated_owner(user_id: int) -> bool:
    if type(user_id) is not int or user_id < 1:
        return False
    raw = os.getenv("FINN_DATA_ONLY_READ_LAB_OWNER_ID", "")
    local_owner = bool(enabled() and raw.isascii() and raw.isdecimal()
                       and raw[0] != "0" and len(raw) <= 10
                       and int(raw) == user_id)
    return local_owner or _production_canary_owner() == user_id


def read_route_source(user_id: int) -> str | None:
    """Server-derived public route identity, never a client-provided selector."""
    if not designated_owner(user_id):
        return None
    return "local_data_only_read" if enabled() else "production_qa_read_canary"


def eligible(
    message: str, context: dict[str, Any], *, user_id: int,
    message_override: str | None = None,
    prior_state: dict[str, Any] | None = None,
) -> bool:
    """Server-designated local READ lab with no text-based action inference."""
    if not designated_owner(user_id) or message_override is not None or not message.strip():
        return False
    prior = prior_state or {}
    return bool(
        not context.get("open_proposal_id")
        and not context.get("operation_state")
        and not context.get("active_guided_operation")
        and not context.get("proposal_revision")
        and not context.get("proposal_correction_result")
        and not context.get("responses_clarification")
        and not context.get("setup_rule_block")
        and not context.get("strategy_rule_block")
        and not context.get("pending_independent_strategy")
        and not context.get("accepted_independent_strategy")
        and not context.get("guided_target_asset_constraint")
        and not context.get("setup_strategy_score_task_v1")
        and not prior.get("guided_state")
        and not prior.get("operation_state")
        and not prior.get("proposal_revision")
        and not prior.get("proposal_correction_result")
        and not prior.get("responses_clarification")
        and not prior.get("open_proposal_id")
        and not prior.get("setup_strategy_score_task_v1")
        and not prior.get("pending_independent_strategy")
        and not prior.get("accepted_independent_strategy")
    )


class DataOnlyReadCatalog:
    """The existing typed catalog, narrowed at definition and validation time."""

    def __init__(self) -> None:
        self.base = FinnResponsesToolCatalog()
        if not (READ_TOOL_NAMES - {"get_owner_resource_by_id"}).issubset(self.base.read_tools):
            raise RuntimeError("data_only_read_catalog_drift")

    def definitions(self) -> list[dict[str, Any]]:
        definitions = [item for item in self.base.definitions()
                       if item.get("name") in READ_TOOL_NAMES]
        definitions.append({
            "type": "function", "name": "get_owner_resource_by_id", "strict": True,
            "description": (
                "Read the current owner's exact saved setup, strategy or bot ID. "
                "The ID is only a lookup key; owner-bound rows and coverage "
                "determine its parent and fields. Never infer absence from an "
                "incomplete inventory."
            ),
            "parameters": {"type": "object", "additionalProperties": False,
                           "properties": {
                               "resource_kind": {"type": "string",
                                                 "enum": ["setup", "strategy", "bot"]},
                               "resource_id": {"type": "integer"},
                           }, "required": ["resource_kind", "resource_id"]},
        })
        return definitions

    def validate(self, name: str, arguments: dict[str, Any]) -> FinnResponsesToolCall:
        if name not in READ_TOOL_NAMES:
            raise FinnResponsesToolError("data_only_read_tool_denied")
        if name == "get_owner_resource_by_id":
            if (set(arguments) != {"resource_kind", "resource_id"}
                    or arguments.get("resource_kind") not in {"setup", "strategy", "bot"}
                    or type(arguments.get("resource_id")) is not int
                    or not 1 <= arguments["resource_id"] <= 2**31 - 1):
                raise FinnResponsesToolError("data_only_read_lookup_invalid")
            return FinnResponsesToolCall(
                name, None, dict(arguments), ("read_saved_setup_inventory",), (), (),
            )
        call = self.base.validate(name, arguments)
        if call.operation_id is not None or not call.read_tools:
            raise FinnResponsesToolError("data_only_read_operation_denied")
        return call


class DataOnlyOwnerLookup:
    """Resolve an untrusted ID through existing owner-filtered repositories.

    The SQL lookup supplies only the exact parent setup selector. The saved
    fields still come from the normal typed inventory read in this turn.
    """

    def __init__(self, *, read_executor, session_factory, user_id: int) -> None:
        self.read_executor = read_executor
        self.session_factory = session_factory
        self.user_id = user_id
        self.quote_filter_values = {
            item["name"]: frozenset(
                value for value in item["parameters"]["properties"]["quote_currency"].get("enum", ())
                if isinstance(value, str))
            for item in DataOnlyReadCatalog().definitions()
            if "quote_currency" in item.get("parameters", {}).get("properties", {})
        }

    async def __call__(self, call: FinnResponsesToolCall) -> dict[str, Any]:
        if call.name != "get_owner_resource_by_id":
            if call.name not in READ_TOOL_NAMES or call.operation_id is not None:
                raise FinnResponsesToolError("data_only_read_tool_denied")
            raw_asset = call.inputs.get("asset")
            if isinstance(raw_asset, str) and raw_asset.strip():
                async with self.session_factory() as session:
                    reference = await resolve_read_asset_reference(
                        session, user_id=self.user_id, raw=raw_asset)
                if isinstance(reference, dict):
                    return reference
                symbol, pair_quote, registered_active, resolution_source = reference
                selected_quote = call.inputs.get("quote_currency")
                if pair_quote and isinstance(selected_quote, str) and pair_quote != selected_quote.upper():
                    return {"status": "unavailable", "reason": "asset_reference_pair_conflict",
                            "results": []}
                if pair_quote and call.name not in self.quote_filter_values:
                    return {"status": "unavailable", "reason": "asset_reference_pair_filter_unavailable",
                            "results": []}
                if pair_quote and pair_quote not in self.quote_filter_values[call.name]:
                    return {"status": "unavailable", "reason": "asset_reference_quote_invalid",
                            "results": []}
                call = replace(call, inputs={**call.inputs, "asset": symbol,
                                             **({"quote_currency": pair_quote}
                                                if pair_quote else {})})
            result = await self.read_executor(call)
            if not isinstance(result, dict):
                return result
            if isinstance(raw_asset, str) and raw_asset.strip():
                result = {**result, "asset_reference": {
                    "symbol": symbol, "registered_active": registered_active,
                    "resolution_source": resolution_source,
                    "authority": "lookup_only_not_trading_permission",
                }}
            return result
        kind = call.inputs["resource_kind"]
        resource_id = call.inputs["resource_id"]
        async with self.session_factory() as session:
            if kind == "setup":
                from backend.infrastructure.repositories.setup_repository import SetupRepository
                row = await SetupRepository(session).get_setup_by_id(resource_id, self.user_id)
                setup_id = resource_id if row is not None else None
            elif kind == "strategy":
                from backend.infrastructure.repositories.strategy_repository import StrategyRepository
                row = await StrategyRepository(session).get_raw_strategy_with_setup(
                    resource_id, self.user_id)
                setup_id = row.get("setup_id") if row else None
            else:
                from backend.infrastructure.repositories.bot_repository import BotRepository
                row = await BotRepository(session).get_bot_config(self.user_id, resource_id)
                setup_id = row.get("setup_id") if row else None
        if type(setup_id) is not int or setup_id < 1:
            return {"status": "unavailable", "reason": "owner_resource_not_found",
                    "requested_resource": {"kind": kind, "id": resource_id},
                    "results": []}
        # This selector is derived from the exact owner SQL row; the model
        # cannot place setup_ids in the ordinary catalog's read arguments.
        inventory_call = FinnResponsesToolCall(
            name="get_saved_setup_inventory", operation_id=None,
            inputs={"setup_ids": [setup_id]},
            read_tools=("read_saved_setup_inventory",),
            required_inputs=(), missing_inputs=(),
        )
        source = await self.read_executor(inventory_call)
        if not isinstance(source, dict):
            raise FinnResponsesToolError("data_only_read_result_invalid")
        # A point lookup proves owner membership, not that the trader selected
        # this object among their plans. Keep the unfiltered candidate read in
        # the same model-visible result so a model-picked ID cannot conceal
        # same-owner siblings. Its own coverage flags remain authoritative.
        candidate_call = FinnResponsesToolCall(
            name="get_saved_setup_inventory", operation_id=None, inputs={},
            read_tools=("read_saved_setup_inventory",),
            required_inputs=(), missing_inputs=(),
        )
        candidates = await self.read_executor(candidate_call)
        if not isinstance(candidates, dict):
            raise FinnResponsesToolError("data_only_read_result_invalid")
        candidate_model_data = {
            key: value for key, value in candidates.items()
            if key not in {"evidence_boundary", "assessment_boundary"}
        }
        return {**source, "owner_lookup": {
            "requested_kind": kind, "requested_id": resource_id,
            "owner_bound_setup_id": setup_id,
            "selection_authority": "lookup_only",
        }, "owner_candidate_inventory": candidate_model_data}
