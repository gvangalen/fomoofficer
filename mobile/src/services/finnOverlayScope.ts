/** Undefined inherits the current page; explicit null is deliberately neutral. */
export function resolveFinnOverlayScope(
  current: { asset: string; quoteCurrency?: string | null },
  requested: { symbol?: string | null; quoteCurrency?: string | null },
): { symbol: string | null; quoteCurrency: string | null } {
  const symbol = requested.symbol === undefined ? current.asset : requested.symbol;
  if (symbol === null) return { symbol: null, quoteCurrency: null };
  const quoteCurrency = requested.quoteCurrency === undefined
    ? symbol === current.asset ? current.quoteCurrency ?? null : null
    : requested.quoteCurrency;
  return { symbol, quoteCurrency };
}

/** A previously selected quote cannot invent a market missing from known listings. */
export function availableMarketQuotes(knownQuotes: string[], retained?: string | null): string[] {
  const known = Array.from(new Set(knownQuotes.map((quote) => quote.trim().toUpperCase()).filter(Boolean))).sort();
  return known.length ? known : retained?.trim() ? [retained.trim().toUpperCase()] : [];
}
