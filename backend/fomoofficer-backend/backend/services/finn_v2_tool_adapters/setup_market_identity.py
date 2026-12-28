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


def saved_symbol_matches_market(symbol: object, asset: str, quote: str) -> bool:
    """Recognize stored base, slash pair, or exchange concatenation only for this market."""
    stored = str(symbol or "").strip().upper()
    return bool(asset and quote and stored in {asset, f"{asset}/{quote}", f"{asset}{quote}"})


def attested_saved_setup_pair(row: dict) -> str | None:
    """Stored, active market identity; a catalog display unit is insufficient."""
    market_id = row.get("market_id")
    symbol = str(row.get("symbol") or "").strip().upper()
    asset = str(row.get("market_asset_symbol") or "").strip().upper()
    quote = str(row.get("quote_currency") or "").strip().upper()
    venue = str(row.get("venue") or "").strip().upper()
    if (type(market_id) is int and market_id > 0
            and saved_symbol_matches_market(symbol, asset, quote)
            and quote and venue and row.get("market_active") is True):
        return f"{asset}/{quote}"
    return None


def decision_market_identity(row: dict) -> tuple[str | None, bool]:
    """Historical decision identity, independent of the current page selection.

    Crypto keeps its exact market-ID proof. Legacy stock/ETF rows can use the
    catalog denomination only with a complete, unchanged owner-scoped parent
    chain and without an explicit conflicting instrument anywhere in it.
    """
    symbol = str(row.get("symbol") or "").upper()
    asset = str(row.get("market_asset_symbol") or "").upper()
    quote = str(row.get("quote_currency") or "").upper()
    market = row.get("decision_market_id")
    market_pair = f"{asset}/{quote}" if market is not None and asset and quote else None
    pair = (symbol if "/" in symbol and (market_pair is None or symbol == market_pair)
            else market_pair if asset == symbol else None)
    ids = [row.get(key) for key in (
        "decision_market_id", "bot_market_id", "strategy_market_id", "setup_market_id")]
    if market is not None:
        market_bound = bool(pair and all(value == market for value in ids))
        catalog = DEFAULT_ASSET_CATALOG.get(symbol.split("/", 1)[0]) or {}
        if catalog.get("asset_class") in {"stock", "etf"}:
            strategy, setup = row.get("decision_strategy_id"), row.get("decision_setup_id")
            market_bound = market_bound and type(strategy) is int and type(setup) is int and (
                strategy == row.get("bot_strategy_id") == row.get("strategy_id")
                and setup == row.get("strategy_setup_id") == row.get("setup_id"))
            canonical = f"{asset}/{catalog.get('quote_currency')}"
            market_bound = market_bound and pair == canonical
            for key in ("symbol", "bot_symbol", "strategy_symbol", "setup_symbol"):
                stored = str(row.get(key) or "").upper()
                if not stored or stored.split("/", 1)[0] != asset or ("/" in stored and stored != canonical):
                    market_bound = False
        return pair, bool(market_bound)
    base = symbol.split("/", 1)[0]
    catalog = DEFAULT_ASSET_CATALOG.get(base) or {}
    if any(value is not None for value in ids) or catalog.get("asset_class") not in {"stock", "etf"}:
        return pair, False
    strategy = row.get("decision_strategy_id")
    setup = row.get("decision_setup_id")
    if (type(strategy) is not int or type(setup) is not int
            or strategy != row.get("bot_strategy_id") or strategy != row.get("strategy_id")
            or setup != row.get("strategy_setup_id") or setup != row.get("setup_id")):
        return pair, False
    canonical = setup_pair({"symbol": base, "market_id": None})
    if not canonical:
        return pair, False
    for key in ("symbol", "bot_symbol", "strategy_symbol", "setup_symbol"):
        stored = str(row.get(key) or "").upper()
        if not stored or stored.split("/", 1)[0] != base or ("/" in stored and stored != canonical):
            return pair, False
    return canonical, True
