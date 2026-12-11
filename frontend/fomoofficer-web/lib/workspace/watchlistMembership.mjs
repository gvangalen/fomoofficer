export function watchlistCacheKey(userId) {
  return userId == null ? null : `watchlist:user:${userId}`;
}

export function createWatchlistRequestTracker() {
  const generations = new Map();
  return {
    next(key) {
      const generation = (generations.get(key) || 0) + 1;
      generations.set(key, generation);
      return generation;
    },
    isCurrent(key, generation) {
      return generations.get(key) === generation;
    },
  };
}

export function ownerScopedWatchlistValues(state, ownerId, field) {
  return state?.ownerId === ownerId && Array.isArray(state[field]) ? state[field] : [];
}

export function watchlistRowKey(row) {
  const marketId = row?.market_id ?? row?.marketId;
  if (marketId !== null && marketId !== undefined && marketId !== "") {
    return `market:${marketId}`;
  }
  const symbol = String(row?.symbol || "").trim().toUpperCase();
  return symbol ? `symbol:${symbol}` : null;
}

// The selected pair card and its saved watchlist row must describe one market
// snapshot. A different market ID is a different instrument, even when its
// symbol and quote currency happen to match.
export function selectedMarketWatchlistRow(saved, row, workspace) {
  const savedMarketId = saved?.market_id ?? saved?.marketId;
  const activeMarketId = workspace?.market_id;
  if (savedMarketId == null || activeMarketId == null ||
      String(savedMarketId) !== String(activeMarketId) ||
      String(saved?.symbol || "").toUpperCase() !== String(workspace?.symbol || "").toUpperCase()) {
    return row;
  }
  return {
    ...(row || {}),
    symbol: saved.symbol,
    market_id: activeMarketId,
    quote_currency: workspace.quote_currency,
    tradingview_symbol: workspace.asset?.tradingview_symbol || row?.tradingview_symbol,
    price: workspace.quote?.price ?? null,
    change_24h: workspace.quote?.change_24h ?? null,
    score: workspace.daily?.benchmark_score ?? null,
  };
}

export function reconcileWatchlistMembership(savedItems, workspaceRows, previousRows = []) {
  const byKey = (rows) => new Map((Array.isArray(rows) ? rows : [])
    .map((row) => [watchlistRowKey(row), row])
    .filter(([key]) => key));
  const workspaceByKey = byKey(workspaceRows);
  const previousByKey = byKey(previousRows);
  const seen = new Set();

  return (Array.isArray(savedItems) ? savedItems : []).flatMap((saved) => {
    const key = watchlistRowKey(saved);
    if (!key || seen.has(key)) return [];
    seen.add(key);
    return [{
      saved,
      workspace: workspaceByKey.get(key) || null,
      previous: previousByKey.get(key) || null,
    }];
  });
}
