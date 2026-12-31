from __future__ import annotations

from collections.abc import Mapping

from backend.schemas.finn_v2_evidence_schema import (
    InventoryReadCoverage, SavedSetupInventoryData, VerifiedPlanCounts,
)
from backend.services.finn_v2_tool_adapters.strategy_tool_adapter import (
    saved_strategy_terms, saved_trade_levels, strategy_settings,
)
from backend.domain.saved_setup_market_condition import saved_setup_market_condition
from backend.services.finn_v2_tool_adapters.setup_tool_adapter import _dca_day_name
from backend.services.finn_v2_tool_adapters.setup_market_identity import (
    attested_saved_setup_pair, saved_symbol_matches_market)


def _child_pair_status(child: dict, parent: dict, *, kind: str) -> tuple[str, str | None]:
    """Compare a child's own stored market with its owner-linked setup market."""
    market_id = child.get("market_id")
    if market_id is None:
        return "unknown", None
    if type(market_id) is not int or market_id <= 0:
        return "conflict", None
    if kind == "strategy":
        asset = str(child.get("strategy_market_asset_symbol") or "").upper()
        quote = str(child.get("strategy_market_quote_currency") or "").upper()
        venue = str(child.get("strategy_market_venue") or "").upper()
        active = child.get("strategy_market_active")
        stored_symbol = child.get("symbol")
    else:
        asset = str(child.get("market_asset_symbol") or "").upper()
        quote = str(child.get("quote_currency") or "").upper()
        venue = str(child.get("market_venue") or "").upper()
        active = child.get("market_active")
        stored_symbol = child.get("bot_saved_symbol")
    if active is not True or not asset or not quote or not venue:
        return "unknown", None
    if stored_symbol and not saved_symbol_matches_market(stored_symbol, asset, quote):
        return "conflict", None
    own_pair = f"{asset}/{quote}"
    parent_pair = attested_saved_setup_pair(parent)
    if (market_id != parent.get("market_id") or own_pair != parent_pair
            or venue != str(parent.get("venue") or "").upper()):
        return "conflict", own_pair
    return "verified", own_pair


def _verified_plan_counts(rows, unverified, coverage, *, complete):
    """Count FK membership once per attested setup, before tool serialization.

    A strategy is linked to its owner setup even when its own market cannot
    be verified. That link says nothing about eligibility in the setup pair.
    """
    if coverage is None:
        return None
    ids = [row["setup_id"] for row in [*rows, *unverified]]
    if (len(ids) > coverage.source_head_count
            or any(type(key) is not int or key <= 0 for key in ids)
            or len(set(ids)) != len(ids)):
        return None
    verified = [row for row in rows if row["pair_identity"] == "verified"]
    linked = (sum(bool(row["linked_strategies"]) for row in verified)
              if coverage.strategies_complete else None)
    return VerifiedPlanCounts(
        returned=len(verified),
        with_saved_strategy=linked,
        without_saved_strategy=len(verified) - linked if linked is not None else None,
        unverified_pair_candidates=len(ids) - len(verified),
        all_matches_known=bool(complete and len(verified) == len(rows) and not unverified),
    )


class SetupInventoryToolAdapter:
    async def execute(self, *, setups: list[dict], asset_filter: str | None = None,
                      quote_currency_filter: str | None = None,
                      timeframe_filter: str | None = None,
                      strategies: list[dict] | None = None,
                      bots: list[dict] | None = None,
                      pair_unverified_setups: list[dict] | None = None,
                      pair_unverified_strategies: list[dict] | None = None,
                      pair_unverified_bots: list[dict] | None = None,
                      complete: bool = True,
                      coverage: InventoryReadCoverage | None = None):
        if coverage is not None:
            if (asset_filter not in (None, coverage.filters.asset)
                    or quote_currency_filter not in (None, coverage.filters.quote_currency)
                    or timeframe_filter not in (None, coverage.filters.timeframe)):
                raise ValueError("inventory_source_scope_mismatch")
            asset_filter = coverage.filters.asset
            quote_currency_filter = coverage.filters.quote_currency
            timeframe_filter = coverage.filters.timeframe
            for item in [*setups, *(strategies or []), *(bots or []),
                         *(pair_unverified_setups or []), *(pair_unverified_strategies or []),
                         *(pair_unverified_bots or [])]:
                if not isinstance(item, Mapping) or any(
                        item.get(key) is not None and (type(item[key]) is not int
                            or item[key] != coverage.owner_user_id)
                        for key in ("owner_user_id", "user_id", "owner_id")):
                    raise ValueError("inventory_source_owner_mismatch")
        linked_strategies: dict[int, list[dict]] = {}
        strategy_setup: dict[int, int] = {}
        parent_by_id = {row.get("setup_id") or row.get("id"): row for row in setups}
        strategy_pair_status: dict[int, str] = {}
        child_pair_statuses: list[str] = []
        for strategy in strategies or []:
            setup_id = strategy.get("setup_id")
            strategy_id = strategy.get("strategy_id") or strategy.get("id")
            if not isinstance(setup_id, int) or not isinstance(strategy_id, int):
                continue
            strategy_setup[strategy_id] = setup_id
            parent = parent_by_id.get(setup_id) or {}
            pair_status, own_pair = _child_pair_status(strategy, parent, kind="strategy")
            strategy_pair_status[strategy_id] = pair_status
            if quote_currency_filter:
                child_pair_statuses.append(pair_status)
            saved = strategy_settings(strategy)
            # Collection membership is not evidence that a sibling's levels
            # belong to this asset. Marketless owner records can still prove
            # their saved prices, without establishing a current market.
            symbol = str(parent.get("symbol") or "").strip().upper()
            child_symbol = str(strategy.get("symbol") or saved.get("symbol") or "").strip().upper()
            same_instrument = pair_status == "verified" or (
                parent.get("market_id") is None and strategy.get("market_id") is None
                and symbol and symbol == child_symbol
                and not any(parent.get(k) or strategy.get(k) for k in ("pair", "trading_pair"))
            )
            terms = saved_strategy_terms(strategy, saved)
            owner = parent.get("user_id")
            owner_match = type(owner) is int and owner > 0 and type(strategy.get("user_id")) is int and (
                owner == strategy.get("user_id"))
            binding_proven = (owner_match and type(strategy_id) is int and strategy_id > 0
                              and type(setup_id) is int and setup_id > 0
                              and strategy.get("ambiguous_plan") is False
                              and strategy.get("plan_on_hold") is False)
            if not binding_proven:
                terms.pop("saved_amount_mode", None)
                terms.pop("saved_amount_curve", None)
            if (binding_proven and same_instrument and asset_filter and symbol == asset_filter
                    and not quote_currency_filter
                    and any(strategy.get(key) is not None for key in ("entry", "stop_loss", "targets"))):
                terms.update(saved_trade_levels(strategy, saved))
            linked_strategies.setdefault(setup_id, []).append({
                **terms,
                "strategy_id": strategy_id, "name": strategy.get("name"),
                "market_id": strategy.get("market_id"),
                "pair_identity": pair_status, "own_market_pair": own_pair,
                **{field: strategy[field] for field in ("execution_mode", "risk_profile")
                   if strategy.get(field) is not None},
            })
        linked_bots: dict[int, list[dict]] = {}
        for bot in bots or []:
            strategy_id = bot.get("strategy_id")
            setup_id = strategy_setup.get(strategy_id) if isinstance(strategy_id, int) else None
            if setup_id is None:
                continue
            parent = parent_by_id.get(setup_id) or {}
            own_status, own_pair = _child_pair_status(bot, parent, kind="bot")
            parent_status = strategy_pair_status.get(strategy_id, "unknown")
            pair_status = ("conflict" if "conflict" in (own_status, parent_status) else
                           "verified" if own_status == parent_status == "verified" else "unknown")
            if quote_currency_filter:
                child_pair_statuses.append(pair_status)
            linked_bots.setdefault(setup_id, []).append({
                "bot_id": bot.get("bot_id") or bot.get("id"),
                "name": bot.get("name"), "strategy_id": strategy_id,
                "market_id": bot.get("market_id"),
                "pair_identity": pair_status, "own_market_pair": own_pair,
                "mode": bot.get("mode"), "is_live": bot.get("is_live"),
                **({"risk_profile": bot["risk_profile"]} if bot.get("risk_profile") is not None else {}),
            })
        rows = [
            {
                "setup_id": row.get("setup_id") or row.get("id"),
                "name": row.get("name"),
                "symbol": (attested_saved_setup_pair(row) or "/").split("/", 1)[0]
                          or row.get("symbol"),
                "market_id": row.get("market_id"),
                "quote_currency": (attested_saved_setup_pair(row) or "/").split("/", 1)[1] or None,
                "pair": attested_saved_setup_pair(row),
                "pair_identity": "verified" if attested_saved_setup_pair(row) else "unknown",
                "timeframe": row.get("timeframe"),
                "setup_type": row.get("setup_type"),
                "setup_style": row.get("category") if row.get("category") in {"swing", "scalp", "long_term"} else None,
                "description": row.get("description"),
                "saved_market_condition": saved_setup_market_condition(row),
                "dca_frequency": row.get("dca_frequency"),
                "dca_trigger_mode": row.get("dca_trigger_mode") or "calendar",
                "dca_day": row.get("dca_day"),
                "dca_day_name": _dca_day_name(row.get("dca_day")),
                "dca_month_day": row.get("dca_month_day"),
                "min_investment": row.get("min_investment"),
                "min_benchmark_score": row.get("min_benchmark_score"),
                "max_benchmark_score": row.get("max_benchmark_score"),
                **{f"{bound}_{component}_score": row.get(f"{bound}_{component}_score")
                   for component in ("market", "macro", "technical")
                   for bound in ("min", "max")},
                "linked_strategies": linked_strategies.get(row.get("setup_id") or row.get("id"), []),
                "linked_bots": linked_bots.get(row.get("setup_id") or row.get("id"), []),
            }
            for row in setups
        ]
        unverified_strategy_links: dict[int, list[dict]] = {}
        unverified_strategy_setup: dict[int, int] = {}
        for strategy in pair_unverified_strategies or []:
            setup_id = strategy.get("setup_id")
            strategy_id = strategy.get("strategy_id") or strategy.get("id")
            if type(setup_id) is int and type(strategy_id) is int:
                unverified_strategy_setup[strategy_id] = setup_id
                unverified_strategy_links.setdefault(setup_id, []).append({
                    "strategy_id": strategy_id, "name": strategy.get("name"),
                })
        unverified_bot_links: dict[int, list[dict]] = {}
        for bot in pair_unverified_bots or []:
            setup_id = unverified_strategy_setup.get(bot.get("strategy_id"))
            if setup_id is not None:
                unverified_bot_links.setdefault(setup_id, []).append({
                    "bot_id": bot.get("bot_id") or bot.get("id"), "name": bot.get("name"),
                    "is_live": bot.get("is_live"), "mode": bot.get("mode"),
                })
        unverified_rows = [{
            "setup_id": row.get("setup_id") or row.get("id"),
            "name": row.get("name"), "base_asset": row.get("symbol"),
            "timeframe": row.get("timeframe"), "pair_identity": "unknown",
            "linked_strategies": unverified_strategy_links.get(row.get("setup_id") or row.get("id"), []),
            "linked_bots": unverified_bot_links.get(row.get("setup_id") or row.get("id"), []),
        } for row in pair_unverified_setups or []]
        scoped_asset = coverage.filters.asset if coverage is not None else asset_filter
        scoped_quote = coverage.filters.quote_currency if coverage is not None else quote_currency_filter
        expected_pair = f"{scoped_asset}/{scoped_quote}" if scoped_asset and scoped_quote else None
        parent_pair_conflict = bool(expected_pair and any(
            attested_saved_setup_pair(row) != expected_pair for row in setups))
        pair_source_complete = bool(
            expected_pair and coverage is not None
            and strategies is not None and bots is not None
            and not parent_pair_conflict)
        if coverage is not None:
            if len(rows) > coverage.source_head_count:
                raise ValueError("inventory_returned_more_than_queried")
            # Missing child input is unknown, never a fetched empty list.
            strategy_ids = [item.get("strategy_id") or item.get("id") for item in strategies or []]
            bot_ids = [item.get("bot_id") or item.get("id") for item in bots or []]
            returned_ids = {row["setup_id"] for row in rows}
            strategy_complete = (coverage.strategies_complete and strategies is not None
                and all(type(value) is int and value > 0 for value in strategy_ids)
                and len(set(strategy_ids)) == len(strategy_ids)
                and all(type(item.get("setup_id")) is int
                        and item["setup_id"] in returned_ids for item in strategies))
            bot_complete = (coverage.bots_complete and bots is not None and strategy_complete
                and all(type(value) is int and value > 0 for value in bot_ids)
                and len(set(bot_ids)) == len(bot_ids)
                and all(type(item.get("strategy_id")) is int
                        and item["strategy_id"] in strategy_setup
                        and type(item.get("is_live")) is bool for item in bots))
            coverage = coverage.model_copy(update={
                "heads_complete": bool(coverage.heads_complete and complete),
                "strategies_complete": bool(strategy_complete), "bots_complete": bool(bot_complete)})
            asset_filter = coverage.filters.asset
            quote_currency_filter = coverage.filters.quote_currency
            timeframe_filter = coverage.filters.timeframe
        # Compatibility field is derived, never a second completeness source.
        legacy_complete = (bool(complete) and not unverified_rows if coverage is None else bool(
            coverage.heads_complete and coverage.filters.setup_ids is None
            and coverage.strategies_complete and coverage.bots_complete
            and not unverified_rows))
        if quote_currency_filter and child_pair_statuses:
            legacy_complete = legacy_complete and all(
                status == "verified" for status in child_pair_statuses)
        if quote_currency_filter:
            legacy_complete = legacy_complete and pair_source_complete
        payload = SavedSetupInventoryData(
            setups=rows, setup_count=len(rows), asset_filter=asset_filter,
            verified_plan_counts=_verified_plan_counts(
                rows, unverified_rows, coverage, complete=legacy_complete),
            pair_unverified_setups=unverified_rows,
            pair_match_completeness=("unknown_marketless_owner_rows" if unverified_rows else
                                     "parent_identity_conflict" if parent_pair_conflict else
                                     "child_identity_conflict" if "conflict" in child_pair_statuses else
                                     "child_identity_unknown" if "unknown" in child_pair_statuses else
                                     "attested" if quote_currency_filter and legacy_complete else
                                     "incomplete_source_coverage" if quote_currency_filter else "not_applicable"),
            quote_currency_filter=quote_currency_filter,
            timeframe_filter=timeframe_filter, complete=legacy_complete, coverage=coverage,
        )
        return {
            "data": payload,
            "summary": {"title": "saved_setup_inventory", "count": len(rows)},
            "as_of": None,
            "resolution_source": "owner_setup_inventory",
            "source": "setups",
            "schema_name": "SavedSetupInventoryData",
            "entity_type": "setup_collection",
            "entity_id": None,
            "asset": asset_filter,
        }
