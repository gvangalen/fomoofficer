type AssetScope = { symbol: string; market_id?: number | null; quote_currency?: string | null };

/** Resolve the same backend-ranked match and exact market scope as the badge. */
export function analysisSetupId(source: unknown, asset: AssetScope): number | null {
  let matches: unknown;
  if (Array.isArray(source)) {
    // The symbol endpoint also contains exact-pair setups. The legacy badge does not.
    if (asset.quote_currency || asset.market_id != null) return null;
    matches = source.filter(match => match && typeof match === 'object'
      && match.symbol === asset.symbol && match.market_id == null);
  } else if (source && typeof source === 'object' && 'setup_matches' in source) {
    const workspace = source as { symbol?: unknown; quote_currency?: unknown; market_id?: unknown; setup_matches?: unknown };
    if (!asset.quote_currency || workspace.symbol !== asset.symbol || workspace.quote_currency !== asset.quote_currency
      || (asset.market_id != null && workspace.market_id !== asset.market_id)) return null;
    matches = workspace.setup_matches;
  }
  if (!Array.isArray(matches)) return null;
  const match = matches[0];
  if (!match || typeof match !== 'object') return null;
  if (!['matches', 'outside_conditions'].includes(match.status)) return null;
  return typeof match.setup_id === 'number' && Number.isSafeInteger(match.setup_id) && match.setup_id > 0
    ? match.setup_id : null;
}
