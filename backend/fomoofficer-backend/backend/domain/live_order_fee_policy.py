"""Conservative admission bounds for the supported Live fee contract.

The actual exchange fee is booked from identified settled fills. Reserve the
same upper bound that reconciliation accepts, not the current indicative tier.
"""
from decimal import Decimal, ROUND_CEILING

LIVE_MAX_FEE_RATE = Decimal("0.10")


def live_buy_cash_ceiling(quantity, limit_price) -> Decimal:
    gross = Decimal(str(quantity)) * Decimal(str(limit_price))
    if not gross.is_finite() or gross <= 0:
        raise ValueError("Invalid live order value")
    return (gross * (1 + LIVE_MAX_FEE_RATE)).quantize(Decimal("0.01"), rounding=ROUND_CEILING)


def live_sell_quantity_ceiling(quantity) -> Decimal:
    base = Decimal(str(quantity))
    if not base.is_finite() or base <= 0:
        raise ValueError("Invalid live order quantity")
    return base * (1 + LIVE_MAX_FEE_RATE)


def live_pending_cash_ceiling(notional) -> Decimal:
    gross = Decimal(str(notional))
    if not gross.is_finite() or gross < 0:
        raise ValueError("Invalid pending live order value")
    return (gross * (1 + LIVE_MAX_FEE_RATE)).quantize(Decimal("0.01"), rounding=ROUND_CEILING)
