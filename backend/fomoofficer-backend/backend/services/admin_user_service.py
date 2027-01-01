from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from typing import List, Dict, Any, Optional
from sqlalchemy import select, update, func, text
from sqlalchemy.ext.asyncio import AsyncSession
from backend.infrastructure.models import AuthPasswordResetToken, AuthRefreshSession, SystemLog, User
from backend.schemas.admin_schema import AdminRoleChange
from backend.services.admin_user_delete_service import is_protected_account
import logging

logger = logging.getLogger(__name__)


def _utc_iso(value):
    if value is None:
        return None
    return value.replace(tzinfo=timezone.utc).isoformat() if value.tzinfo is None else value.isoformat()

class AdminUserService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get_user_usage(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Aggregate a user's current-month AI usage without reading conversation content."""
        exists = (await self.db.execute(
            text("SELECT id FROM users WHERE id = :user_id"), {"user_id": user_id}
        )).scalar()
        if exists is None:
            return None

        rows = (await self.db.execute(text("""
            SELECT
                CASE
                    WHEN purpose IN ('finn_trade_review', 'finn_trade_review_question') THEN 'trade_review'
                    WHEN purpose LIKE '%report%' THEN 'reports'
                    WHEN purpose LIKE 'locale_%' THEN 'translation'
                    WHEN purpose LIKE '%strategy%' OR purpose LIKE '%setup%' THEN 'strategy_setup'
                    WHEN purpose LIKE 'finn_%' OR purpose LIKE 'chat_%' OR purpose LIKE 'assistant_%' THEN 'finn_chat'
                    WHEN purpose LIKE 'admin_%' THEN 'admin_tools'
                    ELSE 'other'
                END AS feature,
                CASE
                    WHEN request_source IN ('live_user', 'background_job', 'qa_user', 'staging_user', 'admin_tool')
                    THEN request_source ELSE 'other'
                END AS source,
                timestamp >= current_date AS today,
                COUNT(*)::int AS requests,
                COALESCE(SUM(prompt_tokens), 0)::bigint AS input_tokens,
                COALESCE(SUM(completion_tokens), 0)::bigint AS output_tokens,
                COUNT(*) FILTER (WHERE COALESCE(cost, 0) = 0 AND
                    COALESCE(prompt_tokens, 0) + COALESCE(completion_tokens, 0) > 0)::int AS unpriced_requests,
                COALESCE(SUM(cost), 0) AS cost_eur
            FROM ai_usage_logs
            WHERE user_id = :user_id
              AND timestamp >= date_trunc('month', current_date)
              AND timestamp < current_date + interval '1 day'
            GROUP BY 1, 2, 3
        """), {"user_id": user_id})).mappings().all()

        def add_bucket(target: Dict[str, Dict[str, Any]], category: str, row: Any) -> None:
            bucket = target.setdefault(category, {
                "category": category, "requests": 0, "input_tokens": 0,
                "output_tokens": 0, "cost_eur": 0.0,
            })
            bucket["requests"] += int(row["requests"] or 0)
            bucket["input_tokens"] += int(row["input_tokens"] or 0)
            bucket["output_tokens"] += int(row["output_tokens"] or 0)
            bucket["cost_eur"] += float(row["cost_eur"] or 0)

        by_feature: Dict[str, Dict[str, Any]] = {}
        by_source: Dict[str, Dict[str, Any]] = {}
        total = {"requests_month": 0, "requests_today": 0,
                 "input_tokens_month": 0, "output_tokens_month": 0,
                 "unpriced_requests_month": 0,
                 "cost_month_eur": 0.0, "cost_today_eur": 0.0}
        for row in rows:
            add_bucket(by_feature, row["feature"], row)
            add_bucket(by_source, row["source"], row)
            total["requests_month"] += int(row["requests"] or 0)
            total["input_tokens_month"] += int(row["input_tokens"] or 0)
            total["output_tokens_month"] += int(row["output_tokens"] or 0)
            total["unpriced_requests_month"] += int(row["unpriced_requests"] or 0)
            total["cost_month_eur"] += float(row["cost_eur"] or 0)
            if row["today"]:
                total["requests_today"] += int(row["requests"] or 0)
                total["cost_today_eur"] += float(row["cost_eur"] or 0)
        return {
            "user_id": user_id, **total,
            "by_feature": sorted(by_feature.values(), key=lambda item: item["cost_eur"], reverse=True),
            "by_source": sorted(by_source.values(), key=lambda item: item["cost_eur"], reverse=True),
        }

    async def get_users_page(
        self,
        *,
        offset: int = 0,
        limit: int = 50,
        search: str = "",
        plan: str = "all",
        user_id: Optional[int] = None,
        account_view: str = "all",
    ) -> Dict[str, Any]:
        """Return a bounded user page with usage aggregated only for those users."""
        filters = ["(:search = '' OR u.email ILIKE :search OR u.first_name ILIKE :search)"]
        if account_view not in {"all", "regular", "test"}:
            raise ValueError("Invalid account view")
        if account_view != "all":
            test_address = "(LOWER(u.email) ~ :test_domains)"
            filters.append(test_address if account_view == "test" else f"NOT {test_address}")
        if plan != "all":
            filters.append("u.ai_plan = :plan")
        if user_id is not None:
            filters.append("u.id = :user_id")
        where_clause = " AND ".join(filters)
        params = {
            "search": f"%{search.strip()}%" if search.strip() else "",
            "plan": plan,
            "test_domains": r"@(?:[^@]+[.])?(?:example|invalid|test)$",
            "user_id": user_id,
            "offset": offset,
            "limit": limit,
        }
        total = (await self.db.execute(
            text(f"SELECT COUNT(*) FROM users u WHERE {where_clause}"), params
        )).scalar() or 0
        rows = (await self.db.execute(text(f"""
            SELECT
                u.id, u.email, u.first_name, u.last_name, u.role, u.is_active,
                (u.email_verified_at IS NOT NULL) AS email_verified,
                u.ai_plan, u.ai_requests_used_day, u.ai_requests_limit_day,
                u.ai_usage_current, u.subscription_status, u.last_login_at,
                u.created_at,
                COALESCE(usage.usage_month_eur, 0) AS usage_month_eur,
                COALESCE(usage.usage_today_eur, 0) AS usage_today_eur,
                COALESCE(usage.background_usage_month_eur, 0) AS background_usage_month_eur,
                COALESCE(usage.interactive_usage_month_eur, 0) AS interactive_usage_month_eur,
                COALESCE(usage.blocked_requests_month, 0) AS blocked_requests_month,
                COALESCE(usage.blocked_estimated_cost_month_eur, 0) AS blocked_estimated_cost_month_eur,
                COALESCE(usage.unpriced_requests_month, 0) AS unpriced_requests_month,
                usage.last_ai_activity_at,
                usage.last_interactive_ai_at,
                usage.last_background_ai_at,
                usage.last_other_ai_at,
                activity.last_app_activity_at,
                COALESCE(activity.active_days_30d, 0) AS active_days_30d
            FROM (
                SELECT * FROM users u
                WHERE {where_clause}
                ORDER BY u.created_at DESC NULLS LAST, u.id DESC
                LIMIT :limit OFFSET :offset
            ) u
            LEFT JOIN LATERAL (
                SELECT
                    COALESCE(SUM(l.cost) FILTER (WHERE l.timestamp >= date_trunc('month', current_date)), 0) AS usage_month_eur,
                    COALESCE(SUM(l.cost) FILTER (WHERE l.timestamp >= current_date), 0) AS usage_today_eur,
                    COALESCE(SUM(l.cost) FILTER (WHERE l.timestamp >= date_trunc('month', current_date) AND l.request_source = 'background_job'), 0) AS background_usage_month_eur,
                    COALESCE(SUM(l.cost) FILTER (WHERE l.timestamp >= date_trunc('month', current_date) AND l.request_source IN ('live_user', 'staging_user', 'qa_user', 'admin_tool')), 0) AS interactive_usage_month_eur,
                    COUNT(*) FILTER (WHERE l.timestamp >= date_trunc('month', current_date) AND l.status = 'quota_blocked') AS blocked_requests_month,
                    COALESCE(SUM(l.estimated_cost_if_full) FILTER (WHERE l.timestamp >= date_trunc('month', current_date) AND l.status = 'quota_blocked'), 0) AS blocked_estimated_cost_month_eur,
                    COUNT(*) FILTER (WHERE l.timestamp >= date_trunc('month', current_date)
                        AND COALESCE(l.cost, 0) = 0
                        AND COALESCE(l.prompt_tokens, 0) + COALESCE(l.completion_tokens, 0) > 0) AS unpriced_requests_month,
                    MAX(l.timestamp) AS last_ai_activity_at,
                    MAX(l.timestamp) FILTER (WHERE l.request_source IN ('live_user', 'staging_user', 'qa_user')) AS last_interactive_ai_at,
                    MAX(l.timestamp) FILTER (WHERE l.request_source = 'background_job') AS last_background_ai_at,
                    MAX(l.timestamp) FILTER (WHERE l.request_source IS NULL OR l.request_source NOT IN
                        ('live_user', 'staging_user', 'qa_user', 'background_job')) AS last_other_ai_at
                FROM ai_usage_logs l
                WHERE l.user_id = u.id
            ) usage ON TRUE
            LEFT JOIN LATERAL (
                SELECT MAX(e.created_at) AS last_app_activity_at,
                    COUNT(DISTINCT (e.created_at AT TIME ZONE 'UTC')::date)
                        FILTER (WHERE e.created_at >= now() - interval '30 days') AS active_days_30d
                FROM finn_product_events e
                WHERE e.user_id = u.id AND e.event_name = 'app_activity' AND e.surface = 'web'
            ) activity ON TRUE
            ORDER BY u.created_at DESC NULLS LAST, u.id DESC
        """), params)).mappings().all()

        items = []
        for row in rows:
            items.append({
                "id": row["id"],
                "email": row["email"],
                "first_name": row["first_name"],
                "last_name": row["last_name"],
                "role": row["role"],
                "email_verified": row.get("email_verified") is True,
                "is_active": row["is_active"],
                "ai_plan": row["ai_plan"],
                "ai_requests_used_day": row["ai_requests_used_day"] or 0,
                "ai_requests_limit_day": row["ai_requests_limit_day"] or 0,
                "ai_usage_current": float(row["ai_usage_current"] or 0),
                "usage_month_eur": float(row["usage_month_eur"] or 0),
                "usage_today_eur": float(row["usage_today_eur"] or 0),
                "background_usage_month_eur": float(row["background_usage_month_eur"] or 0),
                "interactive_usage_month_eur": float(row["interactive_usage_month_eur"] or 0),
                "blocked_requests_month": int(row["blocked_requests_month"] or 0),
                "blocked_estimated_cost_month_eur": float(row["blocked_estimated_cost_month_eur"] or 0),
                "unpriced_requests_month": int(row["unpriced_requests_month"] or 0),
                "subscription_status": row["subscription_status"] or "active",
                "last_login_at": _utc_iso(row["last_login_at"]),
                "last_ai_activity_at": _utc_iso(row["last_ai_activity_at"]),
                "last_interactive_ai_at": _utc_iso(row["last_interactive_ai_at"]),
                "last_background_ai_at": _utc_iso(row["last_background_ai_at"]),
                "last_other_ai_at": _utc_iso(row["last_other_ai_at"]),
                "last_app_activity_at": _utc_iso(row["last_app_activity_at"]),
                "active_days_30d": int(row["active_days_30d"] or 0),
                "created_at": row["created_at"].isoformat() if row["created_at"] else None,
            })
        return {"items": items, "total": int(total), "offset": offset, "limit": limit}

    async def get_all_users_overview(self) -> List[Dict[str, Any]]:
        """
        Haalt een lijst op van alle gebruikers met hun AI-statistieken en status.
        """
        try:
            stmt = text("""
                SELECT
                    u.id,
                    u.email,
                    u.first_name,
                    u.last_name,
                    u.role,
                    (u.email_verified_at IS NOT NULL) AS email_verified,
                    u.is_active,
                    u.ai_plan,
                    COALESCE(u.ai_requests_used_day, 0) as ai_requests_used_day,
                    COALESCE(u.ai_requests_limit_day, 0) as ai_requests_limit_day,
                    COALESCE(u.ai_usage_current, 0) as ai_usage_current,
                    u.subscription_status,
                    u.last_login_at,
                    u.created_at,
                    COALESCE(SUM(l.cost) FILTER (WHERE l.timestamp >= date_trunc('month', current_date)), 0) as usage_month_eur,
                    COALESCE(SUM(l.cost) FILTER (WHERE l.timestamp >= current_date), 0) as usage_today_eur,
                    COALESCE(SUM(l.cost) FILTER (
                        WHERE l.timestamp >= date_trunc('month', current_date)
                        AND COALESCE(l.request_source, 'unclassified') = 'background_job'
                    ), 0) as background_usage_month_eur,
                    COALESCE(SUM(l.cost) FILTER (
                        WHERE l.timestamp >= date_trunc('month', current_date)
                        AND COALESCE(l.request_source, 'unclassified') IN ('live_user', 'staging_user', 'qa_user', 'admin_tool')
                    ), 0) as interactive_usage_month_eur,
                    COALESCE(SUM(CASE WHEN l.timestamp >= date_trunc('month', current_date) AND l.status = 'quota_blocked' THEN 1 ELSE 0 END), 0) as blocked_requests_month,
                    COALESCE(SUM(CASE WHEN l.timestamp >= date_trunc('month', current_date) AND l.status = 'quota_blocked' THEN COALESCE(l.estimated_cost_if_full, 0) ELSE 0 END), 0) as blocked_estimated_cost_month_eur,
                    MAX(l.timestamp) as last_ai_activity_at
                FROM users u
                LEFT JOIN ai_usage_logs l ON l.user_id = u.id
                GROUP BY u.id
                ORDER BY u.created_at DESC
            """)
            result = await self.db.execute(stmt)
            users = result.mappings().all()

            user_list = []
            for u in users:
                user_list.append({
                    "id": u["id"],
                    "email": u["email"],
                    "first_name": u["first_name"],
                    "last_name": u["last_name"],
                    "role": u["role"],
                    "email_verified": u.get("email_verified") is True,
                    "is_active": u["is_active"],
                    "ai_plan": u["ai_plan"],
                    "ai_requests_used_day": u["ai_requests_used_day"] or 0,
                    "ai_requests_limit_day": u["ai_requests_limit_day"] or 0,
                    "ai_usage_current": float(u["ai_usage_current"] or 0),
                    "usage_month_eur": float(u["usage_month_eur"] or 0),
                    "usage_today_eur": float(u["usage_today_eur"] or 0),
                    "interactive_usage_month_eur": float(u["interactive_usage_month_eur"] or 0),
                    "background_usage_month_eur": float(u["background_usage_month_eur"] or 0),
                    "blocked_requests_month": int(u["blocked_requests_month"] or 0),
                    "blocked_estimated_cost_month_eur": float(u["blocked_estimated_cost_month_eur"] or 0),
                    "subscription_status": u["subscription_status"] or "active",
                    "last_login_at": u["last_login_at"].isoformat() if u["last_login_at"] else None,
                    "last_ai_activity_at": u["last_ai_activity_at"].isoformat() if u["last_ai_activity_at"] else None,
                    "created_at": u["created_at"].isoformat() if u["created_at"] else None
                })
            
            return user_list

        except Exception as e:
            logger.error(f"❌ Error in get_all_users_overview: {e}", exc_info=True)
            raise

    async def change_role(
        self, user_id: int, *, actor_id: int, session_id: str | None, change: AdminRoleChange,
    ) -> dict:
        if not session_id or change.actor_id != actor_id or user_id == actor_id:
            raise HTTPException(403, detail={"code": "ROLE_FORBIDDEN"})

        # A concurrent demotion cannot leave a stale actor in charge. Take both
        # locks in ID order, then lock sessions (same order as refresh).
        async with self.db.begin():
            accounts = (await self.db.scalars(
                select(User).where(User.id.in_([actor_id, user_id])).order_by(User.id)
                .with_for_update().execution_options(populate_existing=True)
            )).all()
            by_id = {user.id: user for user in accounts}
            actor, target = by_id.get(actor_id), by_id.get(user_id)
            if (actor is None or actor.role != "admin" or actor.is_active is not True
                    or actor.email_verified_at is None or actor.deletion_requested_at is not None
                    or actor.email_verification_blocked_at is not None or is_protected_account(actor)):
                raise HTTPException(403, detail={"code": "ROLE_FORBIDDEN"})
            session = await self.db.scalar(
                select(AuthRefreshSession).where(
                    AuthRefreshSession.user_id == actor_id, AuthRefreshSession.jti == session_id,
                    AuthRefreshSession.revoked_at.is_(None), AuthRefreshSession.rotated_at.is_(None),
                ).with_for_update().execution_options(populate_existing=True)
            )
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            # Only the session established by a recent credential login can
            # change roles. Refreshing an old browser must not count as login.
            if (session is None or session.expires_at <= now or session.created_at is None
                    or actor.last_login_at is None
                    or not timedelta(0) <= now - actor.last_login_at <= timedelta(minutes=30)
                    or session.created_at != actor.last_login_at):
                raise HTTPException(409, detail={"code": "ROLE_SIGN_IN_AGAIN"})

            rotated_from = await self.db.scalar(
                select(AuthRefreshSession.id).where(
                    AuthRefreshSession.user_id == actor_id,
                    AuthRefreshSession.replaced_by_jti == session_id,
                ).limit(1)
            )
            if rotated_from is not None:
                raise HTTPException(409, detail={"code": "ROLE_SIGN_IN_AGAIN"})

            if target is None:
                raise HTTPException(404, detail={"code": "ACCOUNT_NOT_FOUND"})
            if (target.role != change.expected_role or target.email != change.confirm_email
                    or target.role == change.role):
                raise HTTPException(409, detail={"code": "ROLE_STALE"})
            prefs = target.ai_preferences if isinstance(target.ai_preferences, dict) else {}
            if is_protected_account(target) or prefs.get("finn_temp_qa"):
                raise HTTPException(409, detail={"code": "ACCOUNT_PROTECTED"})
            if change.role == "admin" and (
                target.is_active is not True or target.email_verified_at is None
                or target.email_verification_blocked_at is not None or target.deletion_requested_at is not None
            ):
                raise HTTPException(409, detail={"code": "ROLE_NOT_ELIGIBLE"})

            target.role = change.role
            await self.db.execute(
                update(AuthRefreshSession).where(
                    AuthRefreshSession.user_id == user_id, AuthRefreshSession.revoked_at.is_(None),
                ).values(revoked_at=now, revoked_reason="role_changed")
            )
            await self.db.execute(
                update(AuthPasswordResetToken).where(
                    AuthPasswordResetToken.user_id == user_id,
                    AuthPasswordResetToken.used_at.is_(None), AuthPasswordResetToken.revoked_at.is_(None),
                ).values(revoked_at=now, revoked_reason="role_changed")
            )
            self.db.add(SystemLog(
                level="info", source="admin", user_id=actor_id,
                message="Account role changed", endpoint="/api/admin/users/{user_id}/role",
                metadata_json={"action": "change_role", "target_user_id": user_id,
                               "from": change.expected_role, "to": change.role},
            ))
            result = {"id": target.id, "role": target.role,
                      "email_verified": target.email_verified_at is not None}
        return result

    async def update_user_admin(self, user_id: int, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Update specifieke velden van een gebruiker door een admin.
        Toegestane velden: ai_plan, ai_requests_limit_day, is_active, subscription_status.
        """
        if "role" in updates:
            raise ValueError("Use the dedicated role endpoint")
        try:
            allowed_fields = [
                "ai_plan", 
                "ai_requests_limit_day", 
                "is_active", 
                "subscription_status"
            ]
            
            filtered_updates = {k: v for k, v in updates.items() if k in allowed_fields}
            
            if not filtered_updates:
                return None

            locked = await self.db.execute(
                select(User).where(User.id == user_id).with_for_update()
            )
            target = locked.scalars().first()
            if target is None:
                return None
            if target.email_verified_at is None:
                if filtered_updates.get("is_active") is True:
                    raise ValueError("Verify email before activating this account")
                if filtered_updates.get("is_active") is False:
                    filtered_updates["email_verification_blocked_at"] = datetime.now(timezone.utc).replace(tzinfo=None)

            stmt = (
                update(User)
                .where(User.id == user_id)
                .values(**filtered_updates)
                .returning(User)
            )
            
            result = await self.db.execute(stmt)
            updated_user = result.scalars().first()
            
            if updated_user:
                await self.db.commit()
                return {
                    "id": updated_user.id,
                    "email": updated_user.email,
                    "ai_plan": updated_user.ai_plan,
                    "is_active": updated_user.is_active,
                    "subscription_status": updated_user.subscription_status
                }
            
            return None

        except Exception as e:
            logger.error(f"❌ Error in update_user_admin: {e}", exc_info=True)
            await self.db.rollback()
            raise
