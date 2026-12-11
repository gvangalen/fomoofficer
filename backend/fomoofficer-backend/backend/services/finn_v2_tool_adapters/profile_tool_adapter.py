from __future__ import annotations

from backend.infrastructure.repositories.user_repository import UserRepository
from backend.schemas.finn_v2_evidence_schema import TraderProfileData
from backend.services.trader_profile_service import normalize_trader_context, normalize_trader_profile_preferences


class ProfileToolAdapter:
    def __init__(self, session):
        self.users = UserRepository(session)

    async def execute(self, *, user_id: int, **_kwargs):
        user = await self.users.get_by_id(user_id)
        preferences = getattr(user, "ai_preferences", {}) or {}
        profile = normalize_trader_profile_preferences(preferences)
        trader_context = normalize_trader_context(preferences.get("trader_context"))
        portfolio_goal = normalize_trader_context(preferences.get("portfolio_goal"))
        def alert_limit(key):
            try:
                value = int(preferences.get(key))
                return value if 1 <= value <= 99 else None
            except (TypeError, ValueError):
                return None
        return {
            "data": TraderProfileData(
                trader_profile=profile,
                trader_context=trader_context or None,
                portfolio_goal=portfolio_goal or None,
                paper_cash_alert_below_pct=alert_limit("paper_cash_alert_below_pct"),
                live_cash_alert_below_pct=alert_limit("live_cash_alert_below_pct"),
                has_profile=any(bool(values) for values in profile.values()) or bool(trader_context) or bool(portfolio_goal),
            ),
            "summary": {"title": "profile", "keys": [key for key, value in profile.items() if value] + (["trader_context"] if trader_context else []) + (["portfolio_goal"] if portfolio_goal else [])},
            "as_of": None,
            "source": "users.ai_preferences",
            "schema_name": "TraderProfileData",
            "entity_type": "profile",
        }
