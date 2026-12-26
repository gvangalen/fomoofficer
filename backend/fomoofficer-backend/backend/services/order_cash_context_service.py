"""Read-only cash consequences for manual order previews, never an execution gate."""
import math
import re
from backend.infrastructure.repositories.user_repository import UserRepository
from backend.services.finn_v2_tool_adapters.portfolio_tool_adapter import PortfolioToolAdapter

_GOALS = (
    r"Gewenste verdeling: (\d+)% cash, (\d+)% aandelen/ETF[’']s, (\d+)% crypto\.",
    r"Desired allocation: (\d+)% cash, (\d+)% stocks/ETFs, (\d+)% crypto\.",
    r"Gewünschte Verteilung: (\d+)% Geldbestand, (\d+)% Aktien/ETFs, (\d+)% Krypto\.",
)


def confirmed_cash_target(goal):
    for pattern in _GOALS:
        match = re.fullmatch(pattern, str(goal or "").strip())
        if match:
            values = [int(value) for value in match.groups()]
            if sum(values) == 100 and all(0 <= value <= 100 for value in values):
                return values[0]
    return None


def _number(value):
    if value is None or isinstance(value, bool):
        raise ValueError("missing amount")
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError("invalid amount")
    return value


def _position_mark(portfolio, preview, live):
    if live:
        symbol = str(preview.get("exchange_pair") or "").split("/")[0]
        if "broker_holdings" not in portfolio:
            raise ValueError("missing holdings")
        rows = [row for row in portfolio["broker_holdings"] if row.get("asset") == symbol]
        if not rows:
            return None
        row = rows[0]
        qty, value = _number(row.get("quantity")), _number(row.get("value_eur"))
    else:
        rows = [row for row in portfolio.get("bots", []) if row.get("bot_id") == preview.get("bot_id")]
        if len(rows) != 1:
            raise ValueError("missing bot valuation")
        row = rows[0]
        qty, value = _number(row.get("position_qty")), _number(row.get("position_value_eur"))
    if preview.get("side") == "sell" and _number(preview.get("quantity")) > qty + 1e-9:
        raise ValueError("sale exceeds snapshot holding")
    if qty == 0:
        if value != 0:
            raise ValueError("invalid position valuation")
        return None
    if value <= 0:
        raise ValueError("invalid position price")
    return value / qty


def cash_consequence(portfolio, preview, preferences):
    environment = "live" if preview.get("is_live") else "paper"
    unavailable = {"status": "unavailable", "environment": environment}
    try:
        if portfolio.get("environment") != environment or (not portfolio.get("valuation_available") and not (environment=="live" and "broker_accounts" in portfolio)):
            return unavailable
        if environment == "live" and "broker_accounts" in portfolio:
            binding=preview.get("broker_binding") or {}
            selected=[account for account in portfolio["broker_accounts"]
                if account.get("broker_connection_id")==binding.get("broker_connection_id")
                and account.get("broker_credential_version")==binding.get("broker_credential_version")
                and account.get("broker_name")==binding.get("broker_name")
                and account.get("broker_region")==binding.get("broker_region")]
            if len(selected)!=1 or selected[0].get("status")!="complete":return unavailable
            account=selected[0]
            portfolio={**portfolio,"valuation_available":True,"valuation_as_of":account.get("as_of"),
                "global":{"cash_balance":account.get("cash_eur"),"total_equity":account.get("equity_eur")},
                "broker_holdings":account.get("holdings",[])}
        cash = _number(portfolio["global"]["cash_balance"])
        equity = _number(portfolio["global"]["total_equity"])
        if equity <= 0 or cash > equity + 0.01:
            return unavailable
        live = environment == "live"
        # Never relabel USDT/USD as EUR. Only the server-verified
        # EUR pair from preflight is compatible with the EUR portfolio projection.
        if live and not str(preview.get("exchange_pair") or "").endswith("/EUR"):
            return unavailable
        gross = _number(preview.get("notional_eur") if live else preview.get("gross_eur"))
        fee = 0 if live else _number(preview.get("fee_eur"))
        mark = _position_mark(portfolio, preview, live)
        quantity = _number(preview.get("quantity"))
        if preview.get("side") == "buy":
            after_cash = cash - gross
            added_value = quantity * mark if mark is not None else gross - fee
            after_equity = equity - gross + added_value
        elif preview.get("side") == "sell":
            if mark is None:
                return unavailable
            after_cash = cash + gross - fee
            after_equity = equity + gross - fee - quantity * mark
        else:
            return unavailable
        if (not math.isfinite(after_equity) or not math.isfinite(after_cash)
                or after_equity <= 0 or after_cash < 0 or after_cash > after_equity + 0.01):
            return unavailable
        # Advisory comparisons use the same two-decimal precision as the notice.
        # Execution cash/budget checks remain independent and unchanged.
        after_pct = round(100 * (after_cash / after_equity), 2)
        target = confirmed_cash_target(preferences.get("portfolio_goal"))
        floor = _number(preferences.get(f"{environment}_cash_alert_below_pct", 0))
        if floor > 99:
            return unavailable
        return {"status": "available", "environment": environment,
                "current_cash_pct": round(100 * (cash / equity), 2),
                "projected_cash_pct": round(after_pct, 2), "target_cash_pct": target,
                "alert_below_pct": floor if floor else None,
                "below_target": target is not None and after_pct < target - 0.000001,
                "below_alert": floor > 0 and after_pct < floor - 0.000001,
                "fees_included": not live, "as_of": portfolio.get("valuation_as_of")}
    except (ValueError, TypeError, KeyError, OverflowError):
        return unavailable


async def add_order_cash_context(session, user_id, preview, *, bot_id=None):
    if preview.get("blocked") or preview.get("ok") is not True:
        return preview
    environment = "live" if preview.get("is_live") else "paper"
    try:
        user = await UserRepository(session).get_by_id(user_id)
        if user is None:
            return {**preview, "portfolio_cash_context": {"status": "unavailable"}}
        result = await PortfolioToolAdapter(session).execute(user_id=user_id, environment=environment)
        data = result["data"]
        portfolio = data.dict(by_alias=True) if hasattr(data, "dict") else data
        context = cash_consequence(portfolio, {**preview, "bot_id": bot_id or preview.get("bot_id")}, getattr(user, "ai_preferences", {}) or {})
    except Exception:
        # Additional coaching cannot silently turn a failed valuation into a
        # safe balance, or change any existing order execution decision.
        context = {"status": "unavailable", "environment": environment}
    return {**preview, "portfolio_cash_context": context}
