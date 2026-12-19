export type SearchAsset = { symbol: string; asset_class: string; display_name?: string; tradingview_symbol?: string };
export type SearchMarket = { pair: string; quote_currency: string; status: string };
export function selectableSearchMarkets(symbol: string, rows: SearchMarket[]) {
  return rows.filter(row => row.status === 'available' && ['EUR', 'USDT'].includes(row.quote_currency) && row.pair === `${symbol}/${row.quote_currency}`);
}
export function verifiedSearchMarketId(symbol: string, quote: string, value: { market_id?: number; pair?: string; quote_currency?: string }) {
  if (!Number.isSafeInteger(value.market_id) || Number(value.market_id) <= 0 || value.pair !== `${symbol}/${quote}` || value.quote_currency !== quote) throw new Error('Het bevestigde handelspaar komt niet overeen. Probeer opnieuw.');
  return value.market_id as number;
}
