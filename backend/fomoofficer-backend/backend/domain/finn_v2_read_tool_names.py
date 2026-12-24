"""Side-effect-free names for the experimental owner-bound READ tool surface.

Both product enforcement and protected QA evidence consume this one set.
Importing the names must not initialize the action catalog or runtime schema.
"""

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
