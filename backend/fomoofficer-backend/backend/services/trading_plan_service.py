"""One owner-bound setup and its sole execution rules, across chat and forms."""
from __future__ import annotations

import logging
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import text

from backend.schemas.trading_schema import SetupCreateSchema, StrategyCreateSchema
from backend.services.plan_guard import PlanWrite, may_copy_plan, require_plan_write, require_unused_plan
from backend.services.setup_service import SetupService
from backend.services.strategy_service import StrategyService

logger = logging.getLogger(__name__)


class TradingPlanService:
    def __init__(self, session, *, setups=None, strategies=None):
        self.session = session
        self.setups = setups or SetupService(session)
        self.strategies = strategies or StrategyService(session)

    async def inventory(self, user_id: int) -> list[dict]:
        # One statement, one snapshot. Neither a top-N score nor the newest
        # strategy establishes identity. Keep pre-cutover ambiguity explicit.
        rows = (await self.session.execute(text("""
            SELECT p.*, p.xmin::text AS parent_rev, tm.quote_currency, tm.venue, tm.is_active AS market_active,
                   tm.asset_symbol AS market_asset_symbol,
                   EXISTS(SELECT FROM plan_link_review h
                          WHERE h.setup_id=p.id AND h.user_id=p.user_id) AS on_hold,
                   x.links, x.rules, x.child_rev
              FROM setups p
              LEFT JOIN trading_markets tm ON tm.id = p.market_id
              LEFT JOIN LATERAL (
                 SELECT count(*) AS links, min(s.xmin::text) AS child_rev,
                        CASE WHEN count(*)=1 THEN (jsonb_agg(to_jsonb(s)))->0 END AS rules
                 FROM strategies s WHERE s.setup_id=p.id
              ) x ON true
             WHERE p.user_id=:uid ORDER BY p.created_at DESC, p.id DESC
        """), {"uid": user_id})).mappings()
        allow_copy = may_copy_plan(user_id)
        plans = []
        for row in rows:
            setup = self.setups._format_setup(row)
            child = row["rules"]
            state = "draft"
            rules = None
            if row.get("on_hold") or row["links"] > 1:
                state = "conflict"
            elif child:
                if (child["user_id"] != user_id or child["setup_id"] != row["id"]
                        or child["market_id"] != row["market_id"]
                        or any(str(child.get(key) or "").strip().casefold() !=
                               str(row.get(key) or "").strip().casefold()
                               for key in ("symbol", "timeframe", "setup_type"))):
                    state = "conflict"
                else:
                    # Expose only the existing safe form projection, never raw JSON.
                    rules = self.strategies._format_strategy_row({
                        **child, "setup_name": row["name"], "setup_market_id": row["market_id"],
                        "setup_symbol": row["symbol"], "setup_timeframe": row["timeframe"],
                        **{key: row.get(key) for key in (
                            "market_asset_symbol", "market_active", "market_venue", "market_quote_currency"
                        )},
                        "market_quote_currency": row.get("quote_currency"),
                        "market_venue": row.get("venue"),
                    })
                    metadata = child.get("data") or {}
                    if rules and isinstance(metadata, dict) and metadata.get("execution_ready") is not False:
                        state = "paired"
            reference = f"{row['parent_rev']}.{row['child_rev'] or '0'}"
            setup["plan_revision"] = reference
            if rules:
                rules["plan_revision"] = reference
                rules["execution_ready"] = state == "paired"
            plans.append({"plan_id": row["id"], "revision": reference,
                          "setup": setup, "strategy": rules,
                          "strategy_id": rules["id"] if rules else None, "state": state,
                          "can_copy": allow_copy})
        return plans

    async def draft(self, user_id: int, setup: dict) -> dict:
        """Incomplete, explicitly deferred input can only become a draft."""
        require_plan_write(PlanWrite.DRAFT, user_id)
        if not isinstance(setup, dict):
            raise HTTPException(422, "Vul de planvoorwaarden in.")
        fields = dict(setup)
        if any(fields.get(k) is not None for k in (
            "strategy", "id", "setup_id", "user_id", "strategy_id", "bot_id", "market_id", "execution_ready",
            "entry", "base_amount", "decision_curve", "entry_signal", "targets", "stop_loss",
            "order_id", "account_id", "broker_connection_id", "is_live", "is_active",
        )):
            raise HTTPException(422, "Bewaar de setup en de strategie samen in Mijn Plan.")
        try:
            payload = SetupCreateSchema(**fields)
        except ValidationError as exc:
            raise HTTPException(422, "Controleer je planvoorwaarden.") from exc
        saved = await self.setups.save_setup(payload, fields, user_id)
        return {**saved, "plan_id": saved["setup_id"], "strategy_id": None, "state": "draft"}

    async def complete(self, user_id: int, fields: dict) -> dict:
        """Fill only the empty slot of a known plan, never append or replace."""
        require_plan_write(PlanWrite.DRAFT, user_id)
        if not isinstance(fields, dict):
            raise HTTPException(422, "Vul de planstrategie in.")
        rules = StrategyService.normalize_strategy_payload(dict(fields))
        for key in ("user_id", "id", "strategy_id", "bot_id", "is_live", "is_active",
                    "order_id", "account_id", "broker_connection_id", "execution_ready",
                    "draft_reason", "decision_curve_id"):
            if rules.pop(key, None) is not None:
                raise HTTPException(422, "Voltooi het concept zonder bestaande koppelingen over te nemen.")
        try:
            schema = StrategyCreateSchema(**rules)
        except ValidationError as exc:
            raise HTTPException(422, "Controleer de strategie bij dit plan.") from exc
        saved = await self.strategies.save_strategy(
            schema, rules, user_id, allow_incomplete_trade_draft=False,
        )
        return {**saved, "plan_id": schema.setup_id, "state": "paired"}

    async def create(self, user_id: int, setup: dict, strategy: dict, *, commit: bool = True) -> dict:
        """Caller supplies rules only. Always derive both IDs on the server."""
        require_plan_write(PlanWrite.DRAFT, user_id)
        setup = dict(setup)
        strategy = StrategyService.normalize_strategy_payload(dict(strategy))
        for fields in (setup, strategy):
            for key in (
                "id", "setup_id", "user_id", "strategy_id", "bot_id", "is_live", "market_id",
                "strategy", "payload", "draft", "setupId", "decisionCurveId", "userId", "strategyId",
                "order_id", "broker_connection_id", "account_id", "is_active",
                "execution_ready", "draft_reason", "decision_curve_id",
            ):
                if fields.pop(key, None) is not None:
                    raise HTTPException(422, "Een nieuw plan kan geen bestaande koppeling overnemen.")
        try:
            # Preserve the surrounding confirmation when a domain check fails.
            async with self.session.begin_nested():
                parent = await self.setups.save_setup(
                    SetupCreateSchema(**setup), setup, user_id, commit=False,
                )
                strategy["setup_id"] = parent["setup_id"]
                child = await self.strategies.save_strategy(
                    StrategyCreateSchema(**strategy), strategy, user_id, commit=False,
                )
                if not child.get("strategy_id"):
                    raise ValueError("saved_plan_identity_missing")
                _, linked_id, revision = await self.binding(user_id, setup_id=parent["setup_id"])
                if linked_id != child["strategy_id"]:
                    raise ValueError("saved_plan_identity_missing")
        except ValidationError as exc:
            raise HTTPException(422, "Controleer de voorwaarden en bedragen van je plan.") from exc
        if commit:
            await self.session.commit()
            await self.after_create(user_id, child)
        return {**parent, "plan_id": parent["setup_id"], "strategy_id": child["strategy_id"],
                "strategy": child, "state": "paired", "revision": revision}

    async def after_create(self, user_id: int, child: dict):
        await self.setups._mark_setup_step_completed_best_effort(user_id)
        try:
            from backend.infrastructure.repositories.onboarding_repository import OnboardingRepository
            await OnboardingRepository(self.session).mark_step_completed(user_id, "default", "strategy")
        except Exception:
            logger.warning("Plan saved, onboarding marker unavailable")
        # A saved plan is independent of bot creation or activation.
        if child.get("symbol"):
            SetupService._notify_coach_feed(user_id, child["symbol"], child.get("market_id"))

    async def binding(self, user_id: int, *, setup_id: int | None = None,
                      strategy_id: int | None = None) -> tuple[int, int | None, str]:
        """Resolve the reviewed pair. Read only, no most-recent fallback."""
        if (setup_id is None) == (strategy_id is None):
            raise HTTPException(422, "Kies één plan.")
        predicate = "p.id=:id" if setup_id is not None else "s.id=:id"
        rows = (await self.session.execute(text("""
            SELECT p.id, s.id, p.xmin::text, s.xmin::text
            FROM setups p LEFT JOIN strategies s ON s.setup_id=p.id AND s.user_id=p.user_id
            WHERE p.user_id=:uid AND NOT EXISTS (
                SELECT FROM plan_link_review h WHERE h.setup_id=p.id AND h.user_id=p.user_id
            ) AND """ + predicate),
            {"id": setup_id if setup_id is not None else strategy_id, "uid": user_id})).all()
        if not rows:
            raise HTTPException(404, "Plan niet gevonden")
        if len(rows) != 1:
            raise HTTPException(409, "Controleer eerst de koppeling van dit plan.")
        parent, child, parent_rev, child_rev = rows[0]
        return parent, child, f"{parent_rev}.{child_rev or '0'}"

    async def edit_part(self, user_id: int, *, setup_id=None, strategy_id=None,
                        fields: dict, revision: str | None):
        parent, child, _ = await self.binding(user_id, setup_id=setup_id, strategy_id=strategy_id)
        if not revision:
            raise HTTPException(409, "Open het actuele plan in Mijn Plan om te wijzigen.")
        return await self.change(
            user_id, parent, child, fields if setup_id else {}, fields if strategy_id else {},
            revision=revision,
        )

    async def check_review(self, user_id: int, operation: str, change: dict):
        if operation not in {"update_setup", "update_strategy", "delete_setup"}:
            return
        review = change.get("plan_revision")
        if not review:
            raise ValueError("proposal_target_changed")
        target = "setup_id" if operation in {"update_setup", "delete_setup"} else "strategy_id"
        if type(change.get(target)) is not int or change[target] <= 0:
            raise ValueError("proposal_target_changed")
        try:
            setup, strategy, _ = await self.binding(user_id, **{target: change[target]})
            require_plan_write(PlanWrite.EDIT, user_id)
            if operation == "delete_setup" and strategy is not None:
                raise ValueError("proposal_target_changed")
            await self._lock(user_id, setup, strategy, review)
        except HTTPException as error:
            raise ValueError("proposal_target_changed") from error

    async def _lock(self, user_id: int, setup_id: int, strategy_id: int | None, revision: str):
        args = {"setup": setup_id, "uid": user_id}
        owner = await self.session.execute(text("""
            SELECT CASE WHEN EXISTS (
                SELECT FROM plan_link_review h WHERE h.user_id=:uid AND h.setup_id=:setup
            ) THEN 'held' ELSE xmin::text END FROM setups WHERE id=:setup AND user_id=:uid FOR UPDATE
        """), args)
        parent_revision = owner.scalar_one_or_none()
        if parent_revision == "held":
            raise HTTPException(409, "Deze historische koppeling moet eerst worden beoordeeld.")
        if parent_revision is None:
            raise HTTPException(404, "Plan niet gevonden")
        links = await self.session.execute(text("""
            SELECT id, xmin::text FROM strategies WHERE setup_id=:setup AND user_id=:uid FOR UPDATE
        """), args)
        children = links.all()
        if [row[0] for row in children] != ([] if strategy_id is None else [strategy_id]):
            raise HTTPException(409, "De koppeling is gewijzigd. Open Mijn Plan opnieuw.")
        current = f"{parent_revision}.{children[0][1] if children else '0'}"
        if current != revision:
            raise HTTPException(409, "Je plan is intussen veranderd. Lees beide onderdelen opnieuw.")
        await require_unused_plan(self.session, setup_id, strategy_id)

    async def change(self, user_id: int, setup_id: int, strategy_id: int | None,
                     setup: dict, strategy: dict, *, revision: str) -> dict:
        require_plan_write(PlanWrite.EDIT, user_id)
        if not setup and not strategy:
            raise HTTPException(422, "Het plan bevat geen wijziging.")
        async with self.session.begin_nested():
            await self._lock(user_id, setup_id, strategy_id, revision)
            saved = {}
            if setup:
                saved = await self.setups.update_setup(setup_id, dict(setup), user_id, commit=False)
            if strategy:
                if strategy_id is None:
                    raise HTTPException(409, "Vul de strategie eerst in.")
                saved.update(await self.strategies.update_strategy(strategy_id, dict(strategy), user_id, commit=False))
            _, _, current_revision = await self.binding(user_id, setup_id=setup_id)
        await self.session.commit()
        return {**saved, "plan_id": setup_id, "setup_id": setup_id, "strategy_id": strategy_id,
                "revision": current_revision}

    async def remove(self, user_id: int, setup_id: int, strategy_id: int | None, *, revision: str):
        require_plan_write(PlanWrite.EDIT, user_id)
        async with self.session.begin_nested():
            await self._lock(user_id, setup_id, strategy_id, revision)
            if strategy_id is not None:
                await self.strategies.delete_strategy(strategy_id, user_id, inside_plan=True)
            await self.setups.delete_setup(setup_id, user_id, commit=False)
        await self.session.commit()
        return {"plan_id": setup_id, "message": "Plan verwijderd"}
