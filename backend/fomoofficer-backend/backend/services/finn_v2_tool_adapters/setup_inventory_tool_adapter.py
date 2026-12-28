from __future__ import annotations

from collections.abc import Mapping

from backend.schemas.finn_v2_evidence_schema import SavedSetupInventoryData, InventoryReadCoverage
from backend.domain.saved_setup_market_condition import saved_setup_market_condition
from backend.services.finn_v2_tool_adapters.setup_tool_adapter import _dca_day_name
from backend.services.finn_v2_tool_adapters.setup_market_identity import attested_saved_setup_pair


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
        for strategy in strategies or []:
            setup_id = strategy.get("setup_id")
            strategy_id = strategy.get("strategy_id") or strategy.get("id")
            if not isinstance(setup_id, int) or not isinstance(strategy_id, int):
                continue
            strategy_setup[strategy_id] = setup_id
            linked_strategies.setdefault(setup_id, []).append({
                "strategy_id": strategy_id, "name": strategy.get("name"),
                **{field: strategy[field] for field in ("execution_mode", "risk_profile")
                   if strategy.get(field) is not None},
                # The saved amount belongs to the strategy, not the setup's
                # minimum investment or a bot budget. Keep it with its owner-
                # scoped strategy identity in collection reads so a coach can
                # answer a named strategy question without guessing a value.
                **({"base_amount": strategy["base_amount"], "currency": "EUR"}
                   if strategy.get("base_amount") is not None else {}),
            })
        linked_bots: dict[int, list[dict]] = {}
        for bot in bots or []:
            strategy_id = bot.get("strategy_id")
            setup_id = strategy_setup.get(strategy_id) if isinstance(strategy_id, int) else None
            if setup_id is None:
                continue
            linked_bots.setdefault(setup_id, []).append({
                "bot_id": bot.get("bot_id") or bot.get("id"),
                "name": bot.get("name"), "strategy_id": strategy_id,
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
        payload = SavedSetupInventoryData(
            setups=rows, setup_count=len(rows), asset_filter=asset_filter,
            pair_unverified_setups=unverified_rows,
            pair_match_completeness=("unknown_marketless_owner_rows" if unverified_rows else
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
