"""One owner-scoped portfolio projection for FINN, web, and mobile.

Budget limits never stand in for cash. Live broker holdings count once at the
account level; only explicitly allocated free EUR cash is attributed to bots.
"""

from __future__ import annotations

from datetime import datetime, timezone
from math import isfinite
import re

from backend.schemas.finn_v2_evidence_schema import PortfolioBotData, PortfolioData, PortfolioGlobalData
from backend.services.finn_v2_tool_adapters.setup_market_identity import saved_symbol_matches_market


def canonical_portfolio_selector(asset: str | None,
                                 quote_currency: str | None = None) -> tuple[str | None, str | None]:
    """Keep a requested pair exact while filtering bot rows by base asset."""
    selected = str(asset or "").strip().upper() or None
    quote = str(quote_currency or "").strip().upper() or None
    component = r"[A-Z0-9][A-Z0-9._-]{0,30}"
    if selected and "/" in selected:
        parts = selected.split("/")
        if len(parts) != 2 or not all(re.fullmatch(component, part) for part in parts):
            raise ValueError("portfolio_pair_invalid")
        selected, pair_quote = parts
        if quote is not None and quote != pair_quote:
            raise ValueError("portfolio_pair_conflict")
        quote = pair_quote
    if (selected is not None and not re.fullmatch(component, selected)
            or quote is not None and not re.fullmatch(component, quote)
            or quote is not None and selected is None):
        raise ValueError("portfolio_pair_invalid")
    return selected, quote


def _nonnegative_finite_ledger_amount(value):
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
        return number if isfinite(number) and number >= 0 else None
    except (TypeError, ValueError, OverflowError):
        return None


def project_portfolio(
    payload: dict, *, asset: str | None = None, quote_currency: str | None = None,
    environment: str | None = None
) -> PortfolioData:
    if environment not in (None, "paper", "live"):
        raise ValueError("Unknown portfolio environment")
    symbol, quote = canonical_portfolio_selector(asset, quote_currency)
    pair_unknown = bool(quote is not None and any(
        str(row.get("symbol") or "").strip().upper() == symbol
        and not row.get("saved_pair")
        and (environment is None or bool(row.get("is_live")) == (environment == "live"))
        for row in payload.get("bots", [])))
    pair_unverified_paper_facts = []
    if quote is not None and symbol is not None and environment == "paper":
        for row in payload.get("bots", []):
            if (str(row.get("symbol") or "").strip().upper() != symbol
                    or row.get("is_live") is not False or row.get("saved_pair") is not None
                    or row.get("portfolio_initialized") is not True
                    or row.get("unverified_ledger") or row.get("asset_identity_conflict")
                    or type(row.get("bot_id")) is not int or row["bot_id"] <= 0):
                continue
            cash = _nonnegative_finite_ledger_amount(row.get("cash"))
            quantity = _nonnegative_finite_ledger_amount(row.get("qty"))
            if cash is None or quantity is None:
                continue
            pair_unverified_paper_facts.append({
                "bot_id": row["bot_id"], "base_asset": symbol,
                "pair_identity": "unknown", "fact_scope": "single_paper_bot_ledger",
                "cash_eur": cash,
                "position_qty": quantity,
            })
    if environment == "live" and "broker_context" in payload:
        return _project_multi_broker(payload,asset=symbol,quote_currency=quote,
                                     pair_unknown=pair_unknown)
    rows = [
        row for row in payload.get("bots", [])
        if (symbol is None or str(row.get("symbol") or "").strip().upper() == symbol)
        and (quote is None or str(row.get("saved_pair") or "").strip().upper() == f"{symbol}/{quote}")
        and (environment is None or bool(row.get("is_live")) == (environment == "live"))
    ]
    read_at = payload.get("read_at") or datetime.now(timezone.utc)
    mixed = len({bool(row.get("is_live")) for row in rows}) > 1
    live = bool(rows) and all(bool(row.get("is_live")) for row in rows)
    account = payload.get("live_account") if environment == "live" else None
    allocation_rows = payload.get("live_allocations") or {}
    live_allocations = {int(key): float(value) for key, value in allocation_rows.items()}
    account_positions = (account or {}).get("positions") or {}
    account_prices = (account or {}).get("prices_eur") or {}
    broker_qty_by_symbol: dict[str, float] = {}
    for row in rows:
        if row.get("is_live"):
            key = str(row.get("symbol") or "").strip().upper()
            broker_qty_by_symbol[key] = broker_qty_by_symbol.get(key, 0) + float(row.get("qty") or 0)
    quantity_reconciled = bool(account) and all(
        isfinite(qty) and qty >= -1e-9 and qty <= float(account_positions.get(key) or 0) + 1e-9
        for key, qty in broker_qty_by_symbol.items()
    )
    allocations_reconciled = bool(account) and all(
        isfinite(amount) and amount >= 0 for amount in live_allocations.values()
    ) and sum(live_allocations.values()) <= float(account["cash_eur"]) + 0.005
    unverified = any(row.get("unverified_ledger", False) or
                     row.get("asset_identity_conflict", False) for row in rows)
    funded_rows = [row for row in rows if row.get("portfolio_initialized", True)]
    # An empty Paper bot contributes zero. It must remain visibly unfunded,
    # but it cannot erase the known cash held by another Paper bot.
    initialized = bool(funded_rows) and not unverified and all(
        row.get("portfolio_initialized", True) for row in funded_rows
    )
    priced = initialized and all(row.get("price_available", True) for row in funded_rows)
    budget = sum(float(row.get("budget_total") or 0) for row in rows)

    # Paper cash is a funded virtual ledger balance. Live bot cash is not a
    # broker account balance and may be shared across several bots.
    paper_cash_rows = [_nonnegative_finite_ledger_amount(row.get("cash"))
                       for row in funded_rows]
    cash = (sum(paper_cash_rows)
            if initialized and not mixed and not live
            and all(value is not None for value in paper_cash_rows) else None)
    invested = sum(float(row.get("invested") or 0) for row in funded_rows) if initialized else None
    realized = sum(float(row.get("realized_pnl") or 0) for row in funded_rows) if initialized else None
    position_value = (
        sum(float(row.get("position_value") or 0) for row in funded_rows)
        if priced else None
    )
    equity = cash + position_value if cash is not None and position_value is not None else None
    unrealized = position_value - invested if position_value is not None and invested is not None else None
    if environment == "live" and not account:
        invested = realized = position_value = unrealized = None

    allocations: dict[str, float] = {}
    if equity is not None and equity > 0:
        allocations["Cash"] = round(100 * cash / equity, 2)
        for row in rows:
            key = str(row.get("symbol") or "").strip().upper()
            if key:
                allocations[key] = allocations.get(key, 0) + 100 * float(row.get("position_value") or 0) / equity
        allocations = {key: round(value, 2) for key, value in allocations.items()}

    bots = []
    for row in rows:
        row_initialized = (bool(row.get("portfolio_initialized", True))
                           and not bool(row.get("unverified_ledger", False))
                           and not bool(row.get("asset_identity_conflict", False)))
        row_priced = row_initialized and bool(row.get("price_available", True))
        row_live = bool(row.get("is_live"))
        bot_id = int(row.get("bot_id") or 0)
        row_cash = (
            live_allocations.get(bot_id) if account and allocations_reconciled else None
        ) if row_live else (
            _nonnegative_finite_ledger_amount(row.get("cash")) if row_initialized else None)
        row_symbol = str(row.get("symbol") or "").strip().upper()
        row_qty = float(row.get("qty") or 0)
        if row_live:
            row_priced = not bool(row.get("unverified_ledger")) and bool(account) and quantity_reconciled and row_qty >= 0 and (
                row_qty == 0 or (row_initialized and row_symbol in account_prices)
            )
            row_position = row_qty * float(account_prices.get(row_symbol) or 0) if row_priced else None
        else:
            row_position = float(row.get("position_value") or 0) if row_priced else None
        row_invested = float(row.get("invested") or 0) if row_initialized and (not row_live or row_priced) else None
        row_realized = float(row.get("realized_pnl") or 0) if row_initialized and (not row_live or row_priced) else None
        row_unrealized = row_position - row_invested if row_position is not None and row_invested is not None else None
        stored = row.get("linked_strategy_symbol")
        parent_verified = (row.get("linked_plan_pair_status") == "verified"
                           and type(row.get("market_id")) is int and row["market_id"] > 0
                           and "linked_strategy_symbol" in row
                           and (not stored or (row.get("saved_pair") and "/" in row["saved_pair"]
                                and saved_symbol_matches_market(stored, *row["saved_pair"].split("/", 1)))))
        bots.append(PortfolioBotData(
            market_id=row["market_id"] if parent_verified else None,
            broker_connection_id=row.get("broker_connection_id"),
            broker_credential_version=row.get("broker_credential_version"),
            broker_binding_status=("bound" if account and row_live
                and row.get("broker_connection_id")==account.get("connection_id")
                and row.get("broker_credential_version")==account.get("broker_credential_version") else
                "required" if row_live else None),
            bot_id=row.get("bot_id"), name=row.get("name"), symbol=row.get("symbol"),
            saved_pair=row.get("saved_pair"),
            saved_pair_identity=("verified" if row.get("saved_pair")
                                 and not row.get("asset_identity_conflict")
                                 and not row.get("unverified_ledger") else "unknown"),
            linked_plan_pair_status=row.get("linked_plan_pair_status") or "unknown",
            strategy_id=row.get("strategy_id"), strategy_name=row.get("strategy_name"),
            setup_id=row.get("setup_id"), setup_name=row.get("setup_name"), mode=row.get("mode"),
            equity=(row_cash + row_position if row_cash is not None and row_position is not None else None),
            cash_eur=row_cash, position_value_eur=row_position,
            cash_scope=("live_display_allocation" if row_live else "single_paper_bot_ledger")
                if row_cash is not None else "unavailable",
            position_qty=(float(row.get("qty") or 0) if row_initialized else None),
            invested_eur=row_invested, realized_pnl_eur=row_realized,
            unrealized_pnl_eur=row_unrealized,
            result_eur=(row_realized + row_unrealized if row_realized is not None and row_unrealized is not None else None),
            portfolio_initialized=row_initialized, valuation_available=(row_priced and row_cash is not None),
            valuation_status=(
                "asset_identity_conflict" if row.get("asset_identity_conflict") else
                "unverified_ledger" if row.get("unverified_ledger") else
                "unreconciled_live" if row_live and not row_priced else
                "unallocated_live_cash" if row_live and row_cash is None else
                "unfunded" if not row_initialized else
                "missing_cash" if not row_live and row_cash is None else
                "missing_price" if not row_priced else "available"
            ),
            budget_total_eur=float(row.get("budget_total") or 0),
            budget_limit_enabled=float(row.get("budget_total") or 0) > 0,
            paper_cash_eur=None if row_live else row_cash, is_active=row.get("is_active"),
            operational_status=("active" if row["is_active"] else "paused") if row.get("is_active") is not None else None,
            is_live=row_live,
            price_as_of=account.get("as_of") if row_live and account and row_qty else row.get("price_as_of"),
            price_quote_currency="EUR" if row_live and row_priced else row.get("price_quote_currency"),
            source_price_as_of=account.get("as_of") if row_live and account and row_qty else row.get("source_price_as_of"),
            fx_as_of=None if row_live else row.get("fx_as_of"),
            fx_eur_per_unit=None if row_live else row.get("fx_eur_per_unit"),
        ))

    if account and symbol is None:
        cash = float(account["total_eur"])
        position_value = (float(account["position_value_eur"])
                          if account["position_value_eur"] is not None else None)
        equity = cash + position_value if position_value is not None else None
        # Broker holdings may include manual positions. Ledger P&L is not an
        # account-wide result and must not be displayed as one.
        invested = realized = unrealized = None
        allocations = {}
        if equity is not None and equity > 0:
            allocations["Cash"] = round(100 * cash / equity, 2)
            for key, qty in account_positions.items():
                allocations[key] = round(100 * qty * account_prices[key] / equity, 2)

    held = [row for row in rows if float(row.get("qty") or 0) != 0]
    price_times = [row.get("price_as_of") for row in held]
    if account and symbol is None and equity is not None:
        valuation_as_of = account["as_of"]
    elif equity is not None and held and all(price_times):
        valuation_as_of = min(
            value if value.tzinfo else value.replace(tzinfo=timezone.utc)
            for value in price_times
        )
    elif equity is not None and not held:
        valuation_as_of = read_at
    else:
        valuation_as_of = None

    if account and symbol is None:
        status = "available" if equity is not None else "missing_price"
    elif not rows and pair_unknown:
        status = "saved_pair_identity_incomplete"
    elif not rows:
        status = "empty"
    elif live:
        status = "unreconciled_live"
    elif unverified:
        status = "unverified_ledger"
    elif not initialized:
        status = "unfunded"
    elif not priced:
        status = "missing_price"
    elif mixed:
        status = "mixed_environments"
    elif cash is None:
        status = "missing_cash"
    elif len(funded_rows) != len(rows):
        status = "partially_unfunded"
    else:
        status = "available"

    global_data = PortfolioGlobalData(
        currency="EUR", total_equity=equity, cash_balance=cash,
        invested_value=invested, current_position_value=position_value,
        realized_pnl=realized, unrealized_pnl=unrealized,
        total_budget_limit=budget, allocations_pct=allocations,
    )
    broker_holdings = (
        [
            {
                "asset": key,
                "quantity": qty,
                "value_eur": qty * account_prices[key] if key in account_prices else None,
            }
            for key, qty in sorted(account_positions.items())
        ]
        if account and symbol is None else []
    )
    return PortfolioData.parse_obj({
        "global": global_data.dict(), "bots": [bot.dict() for bot in bots],
        "pair_unverified_paper_facts": pair_unverified_paper_facts,
        "broker_holdings": broker_holdings,
        "read_at": read_at, "valuation_as_of": valuation_as_of,
        "valuation_available": equity is not None,
        "valuation_status": status, "environment": environment,
        "aggregate_scope": ("pair_filtered" if quote is not None else
                            "asset_filtered" if symbol is not None else
                            "owner_environment" if environment is not None else
                            "owner_all_environments"),
        "aggregate_basis": ("live_broker_accounts" if account and symbol is None else
                            "paper_bot_ledgers" if environment == "paper" else
                            "live_bot_rows" if environment == "live" else "selected_bot_rows"),
        "available_cash_scope": ("owner_broker_accounts" if account and symbol is None
                                 and account.get("cash_eur") is not None else "unavailable"),
        "pair_match_completeness": ("unknown_marketless_owner_rows" if pair_unknown else
                                    "attested" if quote is not None else "not_applicable"),
        "unallocated_cash_eur": (
            round(max(0, float(account["cash_eur"]) - sum(live_allocations.values())), 2)
            if account and allocations_reconciled and symbol is None else None
        ),
        "available_cash_eur": float(account["cash_eur"]) if account and symbol is None else None,
        "reserved_cash_eur": round(float(account["total_eur"]) - float(account["cash_eur"]), 2) if account and symbol is None else None,
        "exchange_name": account.get("exchange_name") if account and symbol is None else None,
        "balance_time_basis": account.get("balance_time_basis") if account and symbol is None else None,
        "covered_scopes": [
            "paper_bot_portfolio_valuation" if rows and not live and not mixed else "bot_ledger",
            "broker_account_total" if account and symbol is None else "budget", "exposure",
        ],
        "excluded_scopes": (["trade_transaction_history", "tax_records", "tax_calculations"]
                            if account and symbol is None else
                            ["broker_account_total", "trade_transaction_history", "tax_records", "tax_calculations"]),
    })


def _finite_account_sum(accounts,name):
    """Unknown or overflowing combined cash never reaches a public float."""
    from decimal import Decimal,InvalidOperation
    from math import isfinite
    try:
        if not accounts or any(account.get(name) is None for account in accounts):return None
        total=sum((Decimal(str(account[name])) for account in accounts),Decimal(0))
        value=float(total)
        return value if total.is_finite() and isfinite(value) and value>=0 else None
    except (TypeError,ValueError,InvalidOperation,OverflowError):return None


def _project_multi_broker(payload: dict,*,asset=None,quote_currency=None,pair_unknown=False) -> PortfolioData:
    """The same account facts feed desktop, native and CFO READ DTOs."""
    context=payload["broker_context"]
    accounts=context["accounts"]
    combined=context["combined"]
    symbol=str(asset or "").strip().upper() or None
    all_rows=[row for row in payload.get("bots",[]) if row.get("is_live")
              and (symbol is None or str(row.get("symbol") or "").strip().upper()==symbol)
              and (quote_currency is None or str(row.get("saved_pair") or "").strip().upper()
                   == f"{symbol}/{quote_currency}")]
    result_bots=[];covered_bot_ids=set();projected_accounts=[]
    allocations_by_account=payload.get("account_allocations") or {}
    for reading in accounts:
        connection_id=reading["broker_connection_id"]
        version=reading["broker_credential_version"]
        raw=context.get("_raw_accounts",{}).get(connection_id) if reading["status"]=="complete" else None
        selected=[row for row in all_rows if row.get("broker_connection_id")==connection_id
                  and row.get("broker_credential_version")==version]
        subset={"bots":selected,"read_at":payload.get("read_at"),"live_account":raw,
                "live_allocations":allocations_by_account.get(connection_id,{})}
        data=project_portfolio(subset,asset=asset,environment="live")
        projected_accounts.append({**reading,"unallocated_cash_eur":data.unallocated_cash_eur})
        for item in data.bots:
            item.broker_binding_status="bound" if connection_id in context.get("_raw_accounts",{}) else "required"
        result_bots.extend(data.bots)
        covered_bot_ids.update(bot.bot_id for bot in data.bots)
    unbound=[row for row in all_rows if row.get("bot_id") not in covered_bot_ids]
    if unbound:
        result_bots.extend(project_portfolio({"bots":unbound,"read_at":payload.get("read_at")},
                           asset=asset,environment="live").bots)
    known=combined.get("status")=="complete" and asset is None
    equity=combined.get("total_equity") if known else None
    cash=combined.get("cash_balance") if known else None
    position=combined.get("current_position_value") if known else None
    slices={}
    if known and equity is not None and equity>0:
        slices["Cash"]=round(100*cash/equity,2)
        for holding in combined["holdings"]:
            slices[holding["asset"]]=round(100*holding["value_eur"]/equity,2)
    available_cash = _finite_account_sum(projected_accounts, "available_cash_eur") if asset is None else None
    return PortfolioData.parse_obj({"broker_accounts":projected_accounts,"bots":[bot.dict() for bot in result_bots],
        "global":{"currency":"EUR","total_equity":equity,"cash_balance":cash,
                  "current_position_value":position,"realized_pnl":None,"unrealized_pnl":None,
                  "invested_value":None,"allocations_pct":slices,
                  "total_budget_limit":sum(float(row.get("budget_total") or 0) for row in all_rows)},
        "broker_holdings":combined["holdings"] if known else [],
        "environment":"live","valuation_available":known,"valuation_status":(
            "saved_pair_identity_incomplete" if pair_unknown and not result_bots else
            "available" if known else "incomplete_accounts"),
        "pair_match_completeness": ("unknown_marketless_owner_rows" if pair_unknown else
                                    "attested" if quote_currency is not None else "not_applicable"),
        "aggregate_scope": ("pair_filtered" if quote_currency is not None else
                            "asset_filtered" if symbol is not None else "owner_environment"),
        "aggregate_basis": "live_broker_accounts" if known else "live_bot_rows",
        "available_cash_scope": "owner_broker_accounts" if available_cash is not None
                                else "unavailable",
        "read_at":payload.get("read_at"),"valuation_as_of":combined.get("as_of") if known else None,
        "exchange_name":accounts[0]["broker_name"] if len(accounts)==1 else None,
        "available_cash_eur": available_cash,
        **{name:_finite_account_sum(projected_accounts,name) if asset is None else None
           for name in ("reserved_cash_eur","unallocated_cash_eur")},
        "covered_scopes":["broker_accounts","bot_ledger","budget","exposure"],
        "excluded_scopes":["broker_account_result","trade_transaction_history","tax_records","tax_calculations"]})
