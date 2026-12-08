"""Read-only market identity for saved setups without a trading-market row."""

from backend.services.asset_catalog_service import DEFAULT_ASSET_CATALOG


def setup_quote_currency(row: dict) -> str | None:
    stored = row.get("quote_currency")
    if stored:
        return stored
    # Stock and ETF setups predate pair-scoped storage. Their catalog quote is
    # authoritative only when there is no market row or conflicting quote.
    if row.get("market_id") is not None:
        return None
    catalog = DEFAULT_ASSET_CATALOG.get(str(row.get("symbol") or "").upper()) or {}
    if catalog.get("asset_class") not in {"stock", "etf"}:
        return None
    return catalog.get("quote_currency") or None


def setup_pair(row: dict) -> str | None:
    symbol, quote = row.get("symbol"), setup_quote_currency(row)
    return f"{symbol}/{quote}" if symbol and quote else None
