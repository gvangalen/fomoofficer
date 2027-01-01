from __future__ import annotations

from datetime import datetime, timezone
import json

from backend.infrastructure.repositories.bot_repository import BotRepository
from backend.services.bot_service import BotService
from backend.services.finn_v2_tool_adapters.display_source_moment import (
    amsterdam_source_moment, display_source_moment,
)

from backend.schemas.finn_v2_evidence_schema import BotExecutionObservation, BotStatusData, LinkedBotData
from backend.services.finn_v2_tool_adapters.decision_reason import bounded_decision_reason
from backend.services.finn_v2_tool_adapters.setup_market_identity import saved_symbol_matches_market


def _config_flags(bot: dict) -> dict:
    active = bot.get("is_active")
    live = bot.get("is_live")
    return {
        "is_active": active if type(active) is bool else None,
        "operational_status": "active" if active is True else "paused" if active is False else None,
        "is_live": live if type(live) is bool else None,
    }


def execution_evidence(row: dict) -> BotExecutionObservation:
    """Only an attested, parent-bound posting can identify a fill."""
    if "fill_state" in row and row["fill_state"] is None:
        return BotExecutionObservation(coverage="no_verified_fill")
    if (row.get("fill_state") in ("filled", "partial")
            and row.get("side") in ("buy", "sell")
            and isinstance(row.get("recorded_at"), datetime)
            and type(row.get("is_live")) is bool):
        return BotExecutionObservation(
            coverage="linked_ledger_fill", environment="live" if row["is_live"] else "paper",
            side=row["side"], recorded_at=row["recorded_at"], fill_status=row["fill_state"])
    return BotExecutionObservation(coverage="unavailable")


class BotToolAdapter:
    def __init__(self, session=None):
        self.repository = BotRepository(session) if session is not None else None
        self.bot_service = BotService(session) if session is not None else None

    async def execute_linked_bot(self, *, bot: dict, resolution_source: str, **_kwargs):
        market_id = bot.get("market_id")
        own_symbol = (bot.get("bot_saved_symbol") if "bot_saved_symbol" in bot
                      else bot.get("symbol"))
        base = str(own_symbol or "").upper()
        market_base = str(bot.get("market_asset_symbol") or "").upper()
        quote = str(bot.get("quote_currency") or "").upper()
        venue = str(bot.get("market_venue") or "").upper()
        saved_pair = (f"{market_base}/{quote}" if type(market_id) is int and market_id > 0
                      and (not base or saved_symbol_matches_market(base, market_base, quote)) and venue
                      and bot.get("market_active") is True else None)
        parent_ids = (bot.get("strategy_market_id"), bot.get("setup_market_id"))
        parent_base = str(bot.get("setup_symbol") or "").upper()
        linked_status = ("verified" if saved_pair and all(value == market_id for value in parent_ids)
                         and saved_symbol_matches_market(parent_base, market_base, quote)
                         and (not bot.get("strategy_saved_symbol") or saved_symbol_matches_market(
                             bot["strategy_saved_symbol"], market_base, quote)) else
                         "conflict" if any(value is not None and value != market_id for value in parent_ids)
                         or parent_base and base and (
                             not saved_symbol_matches_market(parent_base, market_base, quote)
                             if saved_pair else parent_base != base)
                         or saved_pair and bot.get("strategy_saved_symbol") and not saved_symbol_matches_market(
                             bot["strategy_saved_symbol"], market_base, quote) else "unknown")
        payload = LinkedBotData(
            bot_id=bot.get("id"),
            name=bot.get("name"),
            symbol=(market_base if saved_pair else base or None),
            market_id=market_id,
            quote_currency=quote if saved_pair else None,
            pair=saved_pair,
            pair_identity="verified" if saved_pair else "unknown",
            linked_plan_pair_status=linked_status,
            strategy_id=bot.get("strategy_id"),
            strategy_name=bot.get("strategy_name"),
            setup_id=bot.get("setup_id"),
            setup_name=bot.get("setup_name"),
            **_config_flags(bot),
            mode=bot.get("mode"),
            risk_profile=bot.get("risk_profile"),
            budget_total_eur=bot.get("budget_total_eur"),
            budget_limit_enabled=(float(bot["budget_total_eur"]) > 0) if bot.get("budget_total_eur") is not None else None,
            paper_initial_cash_eur=bot.get("paper_initial_cash_eur"),
        )
        return {
            "data": payload,
            "summary": {"title": "linked_bot", "bot_id": payload.bot_id, "strategy_id": payload.strategy_id},
            "as_of": display_source_moment(bot.get("updated_at")),
            "resolution_source": resolution_source,
            "source": "bot_configs",
            "schema_name": "LinkedBotData",
            "entity_type": "bot",
            "entity_id": str(payload.bot_id),
            "asset": payload.symbol,
        }

    async def execute_status(self, *, bot: dict, user_id: int | None = None, **_kwargs):
        # Fetch a fresh configuration and the latest attested fill in one
        # statement. Never use the page instrument or latest decision as a fill.
        if user_id is not None and (type(user_id) is not int or user_id < 1
                                    or type(bot.get("user_id", user_id)) is not int
                                    or bot.get("user_id", user_id) != user_id):
            raise LookupError("bot_owner_mismatch")
        flags = _config_flags(bot)
        observation = BotExecutionObservation(coverage="unavailable")
        earlier = None
        bot_posting = None
        statement_at = None
        # A local adapter clock is not the time of an owner database read.
        observed_at = bot.get("config_read_at") if user_id is not None else None
        if not isinstance(observed_at, datetime) or observed_at.utcoffset() is None:
            observed_at = None
        keys = ("setup_id", "strategy_id", "market_id")
        if (self.repository is not None and type(user_id) is int and user_id > 0
                and type(bot.get("id")) is int and bot["id"] > 0
                and all(type(bot.get(key)) is int and bot[key] > 0 for key in keys)
                and flags["is_active"] is not None and flags["is_live"] is not None):
            linked = await self.execute_linked_bot(bot=bot, resolution_source="owner_status")
            if linked["data"].linked_plan_pair_status == "verified":
                row = await self.repository.get_plan_execution_observation(
                    user_id=user_id, bot_id=bot["id"], setup_id=bot["setup_id"],
                    strategy_id=bot["strategy_id"], market_id=bot["market_id"], live=bot["is_live"])
                if (not row or row.get("is_active") is not bot.get("is_active")
                        or ("is_live" in row and row["is_live"] is not bot.get("is_live"))):
                    raise LookupError("bot_config_changed")
                observed_at = row["observed_at"]
                if not isinstance(observed_at, datetime) or observed_at.utcoffset() is None:
                    raise LookupError("bot_observation_clock_unknown")
                statement_at = observed_at
                bot = {**bot, **{k: row.get(k) for k in ("last_run", "mode", "cadence", "risk_profile")}}
                observation = execution_evidence({**row, "is_live": flags["is_live"]})
                if observation.coverage == "unavailable" and row.get("fill_state") == "unverified":
                    candidate = execution_evidence({
                        "is_live": flags["is_live"], "side": row.get("preceding_verified_side"),
                        "recorded_at": row.get("preceding_verified_at"),
                        "fill_state": row.get("preceding_verified_state"),
                    })
                    if candidate.coverage == "linked_ledger_fill":
                        earlier = candidate
                    if (flags["is_live"] is False
                            and isinstance(row.get("unbound_paper_at"), datetime)
                            and row.get("unbound_paper_side") in ("buy", "sell")):
                        bot_posting = {"side": row["unbound_paper_side"],
                                       "recorded_at": row["unbound_paper_at"]}
        raw_run = bot.get("last_run")
        last_run = display_source_moment(raw_run)
        latest = None
        if self.repository is not None and user_id is not None and bot.get("id") is not None:
            decision = await self.repository.get_latest_bot_decision(user_id, int(bot["id"]))
            if decision and decision.get("bot_id") != bot["id"]:
                raise LookupError("bot_decision_mismatch")
            # A bot history entry may outlive a binding. Preserve its own
            # foreign keys without borrowing its action for the selected plan.
            if decision and not all(
                type(bot.get(k)) is int and bot[k] > 0 and type(decision.get(k)) is int
                and decision[k] == bot[k] for k in keys
            ):
                latest = {"decision_id": decision["id"], "current_parent": "unverified",
                          **{"decision_" + key: decision.get(key) for key in keys}}
                decision = None
            if decision and (flags["is_live"] is None or
                             decision.get("saved_environment") == "conflict" or
                             (decision.get("saved_environment") in ("paper", "live")
                              and (decision["saved_environment"] == "live") != flags["is_live"]) or
                             (decision.get("decision_kind") == "paper_exit" and flags["is_live"]) or
                             (decision.get("decision_kind") == "live_manual_assessment" and not flags["is_live"])):
                latest = {"decision_id": decision["id"], "current_parent": "environment_conflict",
                          **{"decision_" + key: decision.get(key) for key in keys}}
                decision = None
            if decision:
                scores = decision.get("scores_json") or {}
                if isinstance(scores, str):
                    try:
                        scores = json.loads(scores)
                    except ValueError:
                        scores = {}
                if not isinstance(scores, dict):
                    scores = {}
                is_exit = decision.get("decision_kind") == "paper_exit"
                # General assessments have no mode of their own. An owner-bound
                # order can corroborate that mode; never use current Live/Paper
                # settings to assign a different safety lifetime to old data.
                environment = decision.get("saved_environment")
                if is_exit:
                    environment = "paper"
                elif decision.get("decision_kind") == "live_manual_assessment":
                    environment = "live"
                expected_env = "live" if flags["is_live"] else "paper"
                safety = None if is_exit or environment != expected_env else self.bot_service._safety_contract({
                    "id": decision["id"], "bot_id": decision["bot_id"],
                    "status": decision["status"], "created_at": decision.get("decision_ts"),
                    "guardrails_result": scores.get("guardrails_result"),
                    "guardrails_checked_at": scores.get("guardrails_checked_at"),
                    "requested_amount_eur": scores.get("requested_amount_eur"),
                    "execution_failure": scores.get("execution_failure"),
                    "strategy_reason": scores.get("strategy_reason"),
                }, environment == "live")
                saved_reason = bounded_decision_reason(next(iter(
                    BotService._display_reasons(decision.get("reason_json"))
                ), None))
                guardrail_reason = bounded_decision_reason(safety["reason"]) if safety else None
                latest = {
                    "decision_id": decision["id"], "action": decision["action"],
                    "decision_setup_id": decision.get("setup_id"),
                    "decision_strategy_id": decision.get("strategy_id"),
                    "decision_market_id": decision.get("market_id"),
                    "decision_kind": decision.get("decision_kind") or "assessment",
                    "decision_environment": environment if environment in ("paper", "live") else "unverified",
                    "persistence_status": decision["status"],
                    "decision_at": display_source_moment(decision.get("decision_ts")),
                    "decision_at_amsterdam": amsterdam_source_moment(decision.get("decision_ts")),
                    "decision_source_time_raw": (decision["decision_ts"].isoformat()
                                                 if isinstance(decision.get("decision_ts"), datetime)
                                                 else decision.get("decision_ts")),
                    "decision_time_basis": "legacy_naive_utc_convention",
                    "decision_time_zone_verified": False,
                    "exit_trigger": scores.get("trigger") if is_exit else None,
                    "execution_failure": scores.get("execution_failure") if is_exit else None,
                    "safety_state": safety["state"] if safety else None,
                    "reason_code": safety["reason_code"] if safety else None,
                    "decision_reason": saved_reason,
                    "guardrail_reason": guardrail_reason,
                    "reason": saved_reason or guardrail_reason,
                    "next_step": safety["next_step"] if safety else None,
                    "safety_checked_at": display_source_moment(safety["checked_at"]) if safety else None,
                }
        payload = BotStatusData(
            bot_id=bot.get("id"),
            setup_id=bot.get("setup_id"), strategy_id=bot.get("strategy_id"),
            market_id=bot.get("market_id"), last_execution=observation,
            latest_attested_booking=earlier, paper_bot_booking=bot_posting,
            last_run_source_raw=raw_run.isoformat() if isinstance(raw_run, datetime) else None,
            read_at=observed_at,
            read_basis="owner_statement" if observed_at else "adapter_only",
            **flags,
            last_run=last_run if isinstance(last_run, datetime) else None,
            mode=bot.get("mode"),
            cadence=bot.get("cadence"),
            risk_profile=bot.get("risk_profile"),
            latest_decision=latest,
        )
        return {
            "data": payload,
            "summary": {"title": "bot_status", "bot_id": payload.bot_id, "is_active": payload.is_active},
            # Freshness belongs to the owner config statement. An invalid
            # posting or dormant worker does not make that statement stale.
            "as_of": (statement_at if statement_at is not None
                      else last_run if isinstance(last_run, datetime)
                      else display_source_moment(bot.get("updated_at"))),
            "source": "bot_configs",
            "schema_name": "BotStatusData",
            "entity_type": "bot_status",
            "entity_id": str(payload.bot_id),
            "asset": (bot.get("bot_saved_symbol") if "bot_saved_symbol" in bot
                      else bot.get("symbol")),
        }
