function validScore(value) {
  if (value === null || value === undefined || value === "") return null;
  const score = Number(value);
  return Number.isFinite(score) && score >= 0 && score <= 100 ? score : null;
}

export function isActiveWatchlistRow(row, { symbol, quoteCurrency, marketId }) {
  if (String(row?.symbol || "").toUpperCase() !== String(symbol || "").toUpperCase()) return false;
  if (!row?.quoteCurrency || !quoteCurrency
      || String(row.quoteCurrency).toUpperCase() !== String(quoteCurrency).toUpperCase()) return false;
  return row.marketId == null || (marketId != null && Number(row.marketId) === Number(marketId));
}

/** Keep the active row on the same score basis as the active analysis card. */
export function watchlistScorePresentation({
  rowScore, active = false, activeWorkspaceReady = false,
  activeScore = null, indicativeScore = null, isDailyBenchmark = true,
}) {
  if (active && activeWorkspaceReady) {
    const current = validScore(activeScore);
    if (current !== null) {
      return { score: current, basis: isDailyBenchmark ? "daily" : "selected_period" };
    }
    if (!isDailyBenchmark) {
      const daily = validScore(rowScore);
      return daily === null
        ? { score: null, basis: "unavailable" }
        : { score: daily, basis: "daily" };
    }
    const indicative = isDailyBenchmark ? validScore(indicativeScore) : null;
    return indicative === null
      ? { score: null, basis: "unavailable" }
      : { score: indicative, basis: "indicative" };
  }
  const daily = validScore(rowScore);
  return daily === null
    ? { score: null, basis: "unavailable" }
    : { score: daily, basis: "daily" };
}
