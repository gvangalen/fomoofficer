"""Pure model-visible clock provenance for owner READ results.

Stored owner-read trace is never modified.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any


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

def _bot_evidence(data: dict, *, trusted: bool, live: bool | None) -> dict:
    """A read proves only its own subject. Never join a decision by proximity."""
    clock = data.get("read_clock")
    environment = ("live" if live else "paper") if type(live) is bool else None
    status = data.get("operational_status")
    trusted = (trusted and environment is not None and type(status) is str
               and status in ("active", "paused"))
    dated = (trusted and isinstance(clock, dict) and clock.get("zone_verified") is True
             and clock.get("basis") == "bot_status_owner_retrieval"
             and bool(clock.get("utc")))
    event = data.get("last_execution")
    linked = (trusted and isinstance(event, dict) and event.get("coverage") == "linked_ledger_fill"
              and event.get("environment") == environment
              and isinstance(event.get("booking_clock"), dict)
              and event.get("source") == "bot_ledger.execute"
              and event.get("fill_status") in ("filled", "partial")
              and event.get("side") in ("buy", "sell"))
    return {
        "configuration_retrieval": "dated_read" if dated else "time_unverified",
        "worker_activity_now": "not_attested",
        "execution_now": "not_attested",
        "last_booking": "see_separate_booking_clock" if linked else "not_verified_here",
        "booking_instant": ("attested" if linked and event["booking_clock"].get("zone_verified") is True
                            and event["booking_clock"].get("basis") == "owner_bot_ledger_execute_booking"
                            and event["booking_clock"].get("utc") else "unverified"),
    }


def project_read_time_provenance(result: dict[str, Any], *,
                                 omit_aggregate_items: bool = True) -> dict[str, Any]:
    """Present source clocks by role without promoting an unattested zone."""
    from backend.services.finn_v2_tool_adapters.display_source_moment import source_moment_provenance

    def attested_clock(value: Any, *, basis: str, unknown_basis: str) -> dict[str, Any]:
        clock = source_moment_provenance(value, basis=basis, zone_verified=True)
        return (clock if clock["zone_verified"] is True else
                unknown_zone_clock(value, basis=unknown_basis))

    shown = deepcopy(result)
    for row in shown.get("results") or []:
        if not isinstance(row, dict) or not isinstance(row.get("data"), dict):
            continue
        data = row["data"]
        if (row.get("scope") == "read_saved_setup_inventory"
                and row.get("status") == "completed" and isinstance(data.get("setups"), list)):
            memberships: dict[str, list[int]] = {}
            returned_ids: list[int] = []
            for setup in data["setups"]:
                if not isinstance(setup, dict) or type(setup.get("setup_id")) is not int:
                    continue
                returned_ids.append(setup["setup_id"])
                base = str(setup.get("symbol") or "").upper()
                pair = (str(setup.get("pair") or "").upper()
                        if setup.get("pair_identity") == "verified" else "")
                if base:
                    memberships.setdefault(base, []).append(setup["setup_id"])
                if pair and pair != base:
                    memberships.setdefault(pair, []).append(setup["setup_id"])
            data["returned_setup_memberships"] = {
                key: {"setup_ids": ids, "returned_count": len(ids)}
                for key, ids in sorted(memberships.items())
            }
            coverage = data.get("coverage")
            filters = coverage.get("filters") if isinstance(coverage, dict) else None
            owner_complete = (
                data.get("complete") is True and isinstance(coverage, dict)
                and type(coverage.get("owner_user_id")) is int
                and coverage["owner_user_id"] > 0
                and isinstance(coverage.get("run_id"), str) and bool(coverage["run_id"])
                and coverage.get("heads_complete") is True
                and coverage.get("strategies_complete") is True
                and coverage.get("bots_complete") is True
                and type(coverage.get("source_head_count")) is int
                and type(coverage.get("query_limit")) is int
                and coverage["source_head_count"] == data.get("setup_count") == len(data["setups"])
                and coverage["source_head_count"] < coverage["query_limit"]
                and len(returned_ids) == len(set(returned_ids)) == len(data["setups"])
                and isinstance(filters, dict)
                and all(filters.get(key) is None for key in (
                    "asset", "quote_currency", "timeframe", "setup_ids"))
                and all(data.get(key) is None for key in (
                    "asset_filter", "quote_currency_filter", "timeframe_filter"))
            )
            data["inventory_count_scope"] = (
                "complete_owner_inventory" if owner_complete
                else "returned_filtered_or_incomplete_rows")
            from backend.services.finn_v2_saved_condition_projection import saved_condition_partitions
            data["saved_condition_comparison"] = saved_condition_partitions(data)
            from backend.services.finn_v2_bot_snapshot import _identity, _members
            for parent_id, bot in _members(row["scope"], data):
                snapshot = bot.get("bot_snapshot")
                if isinstance(snapshot, dict):
                    snapshot["evidence_roles"] = _bot_evidence(
                        snapshot, live=bot.get("is_live"),
                        trusted=_identity(bot, parent_id) is not None
                        and row.get("source") == "setups"
                        and bot.get("observation_coverage") == "owner_statement"
                        and snapshot.get("source") == "bot_configs"
                        and snapshot.get("environment") == ("live" if bot.get("is_live") else "paper"))
        if (row.get("scope") == "read_portfolio" and row.get("status") == "completed"
                and isinstance(data.get("bots"), list)):
            data["returned_bot_identity_roles"] = [
                {"bot_id": bot.get("bot_id"), "bot_name": bot.get("name"),
                 "setup_id": bot.get("setup_id"), "setup_name": bot.get("setup_name"),
                 "strategy_id": bot.get("strategy_id"),
                 "strategy_name": bot.get("strategy_name"),
                 "saved_pair": bot.get("saved_pair"), "is_live": bot.get("is_live"),
                 "operational_status": bot.get("operational_status")}
                for bot in data["bots"] if isinstance(bot, dict)
            ]
        if row.get("scope") == "read_review_history":
            if row.get("status") == "completed":
                data["evidence_roles"] = {
                    "retrieval": "stored_history",
                    "new_execution_caused_by_read": False,
                    "linkage": "same bot alone does not establish a pair, decision or plan; "
                               "keep unlinked events separate from plan evidence",
                }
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
            if omit_aggregate_items and "items" in data:
                typed_records = any(
                    isinstance(data.get(key), (dict, list)) and bool(data[key])
                    for key in ("paper_fills", "latest_bot_decisions", "referenced_bot_decisions",
                                "recent_bot_decisions", "selected_feed_decision", "closed_trades",
                                "weekly_reflection")
                )
                if data.get("typed_items_complete") is True or typed_records:
                    data.pop("items", None)
                    data["presentation_items_omitted_from_model_view"] = True
                else:
                    # No typed replacement exists. Keep the sole legacy text
                    # as unverified presentation, never a clock or trade fact.
                    data["presentation_items_status"] = "unverified_legacy_only"
                    data["presentation_items_are_verified_facts"] = False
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
            if row.get("status") == "completed" and row.get("source") == "market_data":
                data["evidence_roles"] = {
                    "retrieval": "stored_market_snapshot",
                    "new_provider_measurement_by_this_read": False,
                    "source_event": "market_source_clock",
                }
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
            if data.get("component_source_observed_at_role") == "stored_registration_date_only":
                # This pure function accepts owner-read source data, never its
                # own model view. A second pass must fail, not erase the date
                # or silently turn the checked instant into an unknown clock.
                raise ValueError("read_time_model_view_reprojection")
            from backend.services.score_source_registration_dates import (
                model_safe_score_registration_provenance, score_support_registration_range,
            )
            registered = model_safe_score_registration_provenance(
                data, data.pop("source_registration_date_provenance", None))
            checked = row.pop("checked_at", None)
            row["score_check_clock"] = (
                attested_clock(checked, basis="owner_score_retrieval_check",
                               unknown_basis="score_retrieval_check_without_zone")
                if checked else unknown_zone_clock(None, basis="score_retrieval_check_without_zone"))
            temporality = row.get("score_temporality")
            if isinstance(temporality, dict):
                # Eligibility is a scored-source policy result. Its legacy
                # converted timestamps are not per-indicator zone attestation.
                temporality.pop("checked_at", None)
                temporality.pop("oldest_indicator_source_observed_at", None)
                temporality.pop("source_clock_valid", None)
                if registered is None:
                    temporality["indicator_source_clock"] = unknown_zone_clock(
                        None, basis="score_indicator_observation_without_source_zone")
            components = data.pop("component_source_observed_at", None)
            if registered is not None:
                data["component_source_observed_at"] = registered["component_dates"]
                data["component_source_observed_at_role"] = "stored_registration_date_only"
                data["component_source_clock_confidence"] = {
                    "recorded_time": None, "precision": "unknown",
                    "source_zone": "unknown", "zone_verified": False, "instant": None,
                }
                data["source_registration_completeness"] = registered["completeness"]
                data["indicator_support_registration"] = score_support_registration_range(
                    data, registered)
            elif isinstance(components, dict):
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
                if registered is None:
                    data["oldest_indicator_clock"] = unknown_zone_clock(
                        None, basis="score_oldest_indicator_without_source_zone")
            for category, indicators in (data.get("indicator_evidence") or {}).items():
                if not isinstance(indicators, dict):
                    continue
                for name, item in indicators.items():
                    if isinstance(item, dict) and "source_observed_at" in item:
                        item.pop("source_observed_at")
                        recorded = (registered["scored_evidence_dates"].get(category, {}).get(name)
                                    if registered is not None else None)
                        if recorded is not None:
                            item["source_observed_at"] = recorded
                            item["source_observed_at_role"] = "stored_registration_date_only"
                        else:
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
                attested_clock(data.get("read_at") if data.get("read_basis") != "adapter_only" else None,
                               basis="bot_status_owner_retrieval",
                               unknown_basis="bot_status_retrieval_without_zone")
                if row.get("source") == "bot_configs" else
                unknown_zone_clock(None, basis="bot_status_retrieval_without_zone"))
            data.pop("read_at", None)
            if "last_run" in data:
                data.pop("last_run")
                run = data.pop("last_run_source_raw", None)
                data["last_run_clock"] = attested_clock(
                    run if row.get("source") == "bot_configs" else None,
                    basis="bot_worker_cycle", unknown_basis="bot_last_run_without_source_zone")
            # A retrieval clock can be fresh while the last worker run or
            # booking is old. Keep event calendar evidence without inventing UTC.
            for event_key in ("last_execution", "latest_attested_booking", "paper_bot_booking"):
                event = data.get(event_key)
                if not isinstance(event, dict):
                    continue
                recorded = event.pop("recorded_at", None)
                event["booking_clock"] = (
                    attested_clock(recorded, basis="owner_bot_ledger_execute_booking",
                                   unknown_basis="ledger_booking_without_source_zone")
                    if row.get("source") == "bot_configs"
                    and (event.get("coverage") == "linked_ledger_fill"
                         if event_key != "paper_bot_booking" else
                         data.get("is_live") is False and event.get("environment") == "paper"
                         and event.get("attribution") == "bot_market_only_no_decision")
                    and event.get("source") == "bot_ledger.execute" else
                    unknown_zone_clock(None, basis="no_verified_booking_clock"))
            if row.get("status") == "completed":
                data["evidence_roles"] = _bot_evidence(
                    data, live=data.get("is_live"), trusted=row.get("source") == "bot_configs"
                    and data.get("read_basis") == "owner_statement")
            decision = data.get("latest_decision")
            if isinstance(decision, dict):
                decision["decision_clock"] = (
                    attested_clock(decision.get("decision_source_time_raw"),
                                   basis="bot_decision_source_event",
                                   unknown_basis="bot_decision_source_calendar_without_zone")
                    if decision.get("decision_time_zone_verified") is True else
                    unknown_zone_clock(decision.get("decision_source_time_raw"),
                                       basis="bot_decision_source_calendar_without_zone"))
                decision.pop("decision_source_time_raw", None)
                decision.pop("decision_time_basis", None)
                decision.pop("decision_time_zone_verified", None)
                decision.pop("decision_at", None)
                decision.pop("decision_at_amsterdam", None)
                if "safety_checked_at" in decision:
                    decision.pop("safety_checked_at")
                    decision["safety_check_clock"] = unknown_zone_clock(
                        None, basis="bot_safety_check_without_source_zone")
            row.pop("as_of", None)
        if row.get("scope") == "read_latest_report":
            raw = data.get("generation_source_time_raw")
            if data.get("generation_time_zone_verified") is True:
                data["generation_clock"] = attested_clock(
                    raw, basis="saved_report_generation_source_timestamp",
                    unknown_basis="saved_report_generation_without_source_zone")
            else:
                data["generation_clock"] = unknown_zone_clock(
                    raw, basis="saved_report_generation_without_source_zone")
            if data["generation_clock"]["zone_verified"] is not True:
                data.pop("generated_at", None)
                data.pop("generated_at_amsterdam", None)
            data.pop("generation_source_time_raw", None)
            data.pop("generation_time_basis", None)
            data.pop("generation_time_zone_verified", None)
            snapshot = data.get("score_source_snapshot")
            if isinstance(snapshot, dict):
                report = snapshot.get("report_v2")
                automation = report.get("automation") if isinstance(report, dict) else None
                bots = automation.get("bots") if isinstance(automation, dict) else None
                if isinstance(bots, list):
                    for bot in bots:
                        if not isinstance(bot, dict):
                            continue
                        decision = bot.pop("latest_decision", None)
                        if not isinstance(decision, dict):
                            if decision is not None:
                                bot["decision_in_saved_report"] = {
                                    "clock": unknown_zone_clock(None, basis="historical_report_decision_unverified_display")}
                            continue
                        decision.pop("at_amsterdam", None)
                        decision.pop("at", None)
                        for field in ("decision_at", "decision_at_amsterdam", "timestamp"):
                            decision.pop(field, None)
                        decision["clock"] = unknown_zone_clock(
                            None, basis="historical_report_decision_without_attested_source")
                        bot["decision_in_saved_report"] = decision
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
    from backend.services.finn_v2_plan_score_context import project_plan_score_context
    return project_plan_score_context(shown)
