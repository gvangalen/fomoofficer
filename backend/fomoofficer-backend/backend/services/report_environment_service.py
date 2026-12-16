"""One owner-scoped trading environment per report; Live read failures are not Paper activity."""
from copy import deepcopy
from sqlalchemy import text


async def owner_live_configuration(session, user_id):
    """Return presence only, never exchange credentials. Unknown stays Live, not simulated."""
    try:
        result = await session.execute(text("""
            SELECT EXISTS (SELECT 1 FROM exchange_keys WHERE user_id=:user_id AND is_active=TRUE)
                OR EXISTS (SELECT 1 FROM bot_configs WHERE user_id=:user_id AND is_live=TRUE)
                OR EXISTS (SELECT 1 FROM setups WHERE user_id=:user_id AND LOWER(account_type)='live')
                OR EXISTS (SELECT 1 FROM live_portfolio_value_snapshots WHERE user_id=:user_id
                           AND valuation_version=3 AND equity_eur>0)
        """), {"user_id": user_id})
        return bool(result.scalar_one())
    except Exception:
        return None


def row_environment(row):
    mode = str(row.get("account_type") or "").lower()
    if mode in {"live", "paper"}:
        return mode
    if row.get("is_live") is True:
        return "live"
    if row.get("is_live") is False:
        return "paper"
    return None


def report_environment(context):
    if context.get("report_environment") in {"live", "paper"}:
        return context["report_environment"]
    if context.get("report_live_configured") is True or context.get("report_live_presence_unknown"):
        return "live"
    live = (context.get("report_portfolios") or {}).get("live") or {}
    if live.get("valuation_available") is True or live.get("exchange_name"):
        return "live"
    rows = (context.get("report_bot_status") or {}).get("bots") or []
    for asset in context.get("assets") or []:
        rows = [*rows, *(asset.get("bots") or []), *(asset.get("setups") or [])]
    return "live" if any(row_environment(row) == "live" for row in rows) else "paper"


def scope_report_context(context):
    """Copy so frozen inputs are immutable. Never select a strategy's fixed/custom as its account mode."""
    result = deepcopy(context)
    environment = report_environment(context)
    result["report_environment"] = environment
    result["report_paper_fallback"] = environment == "paper"
    portfolios = result.get("report_portfolios") or {}
    result["report_portfolios"] = {environment: portfolios.get(environment) or {"valuation_status": "unavailable"}}
    status = result.get("report_bot_status") or {}
    result["report_bot_status"] = {**status, "environment": environment,
        "bots": [row for row in status.get("bots") or [] if row_environment(row) == environment]}
    for asset in result.get("assets") or []:
        all_bots = asset.get("bots") or []
        bots = [row for row in all_bots if row_environment(row) == environment]
        linked_strategies = {row.get("strategy_id") for row in bots if row.get("strategy_id") is not None}
        setups = [row for row in asset.get("setups") or []
                  if row_environment(row) == environment or environment == "paper" and row_environment(row) is None]
        setup_ids = {row.get("id") for row in setups if row.get("id") is not None}
        parent_scopes = {row.get("id"): row_environment(row) for row in asset.get("setups") or []}
        strategies = [row for row in asset.get("strategies") or []
                      if row_environment(row) in {None, environment}
                      and parent_scopes.get(row.get("setup_id")) in {None, environment}
                      and (row_environment(row) == environment or row.get("id") in linked_strategies
                           or row.get("setup_id") in setup_ids)]
        # A Live bot may point to a legacy setup without account_type. Keep only
        # that proven link, never other unclassified or explicitly Paper plans.
        linked_setups = {row.get("setup_id") for row in strategies if row.get("setup_id") is not None}
        setups += [row for row in asset.get("setups") or [] if row.get("id") in linked_setups
                   and row.get("id") not in setup_ids and row_environment(row) is None]
        setup_ids = {row.get("id") for row in setups}
        for row in [*setups, *strategies]:
            row["account_type"] = environment  # Persist the proven scope through report freezing.
        asset.update(setups=setups, strategies=strategies, bots=bots)
        benchmark = asset.get("benchmark") or {}
        benchmark["matches"] = [row for row in benchmark.get("matches") or [] if row.get("setup_id") in setup_ids]
        asset["benchmark"] = benchmark
    return result
