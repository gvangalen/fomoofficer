/** Decisions are bot-scoped; an asset-wide first decision is never a substitute. */
export function automationBotDecision(rows: unknown, botId: number, symbol: string, quote: string | null) {
  if (!Array.isArray(rows)) return undefined;
  return rows.find((row): row is Record<string, unknown> => {
    if (!row || typeof row !== 'object' || row.bot_id !== botId || row.symbol !== symbol) return false;
    const source = row.market_quote_source_ref;
    const directQuote = row.quote_currency;
    const sourceQuote = source?.quote_currency;
    if (directQuote && sourceQuote && directQuote !== sourceQuote) return false;
    const actualQuote = directQuote || sourceQuote;
    return quote ? actualQuote === quote : !actualQuote;
  });
}
