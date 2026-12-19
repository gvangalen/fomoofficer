export type IndicatorCategory = 'market' | 'macro' | 'technical';
export type IndicatorRule = { range_min: number; range_max: number; score: number | string; trend?: string | null; [key: string]: unknown };
export type IndicatorConfig = { indicator: string; category: IndicatorCategory; score_mode: 'standard' | 'contrarian' | 'custom'; weight: number; rules: IndicatorRule[] };
export function exactIndicatorScope(marketId: number, category: IndicatorCategory, pair: string) {
  if (!Number.isSafeInteger(marketId) || marketId <= 0 || !['market', 'macro', 'technical'].includes(category)) throw new Error('Ongeldige exacte markt.');
  const match = /^([A-Z0-9._-]{1,20})\/(EUR|USDT)$/.exec(pair.trim().toUpperCase());
  if (!match) throw new Error('Kies een exact handelspaar (EUR of USDT).');
  return { market_id: marketId, category, symbol: match[1], quote_currency: match[2] };
}
export function indicatorCatalog(value: unknown, symbol: string) {
  if (!Array.isArray(value) || value.length > 256) throw new Error('Indicatorcatalogus niet beschikbaar.');
  const seen = new Set<string>();
  return value.flatMap(item => {
    if (!item || typeof item !== 'object') return [];
    const name = String(item.name || '').trim().toLowerCase();
    if (!/^[a-z0-9_-]{1,80}$/.test(name) || seen.has(name) || item.active === false) return [];
    if (Array.isArray(item.asset_symbols) && item.asset_symbols.length && !item.asset_symbols.includes(symbol)) return [];
    seen.add(name);
    return [{ name, label: String(item.display_name || item.label || name).slice(0, 120) }];
  });
}
export function indicatorWrite(marketId: number, category: IndicatorCategory, indicator: string, mode: 'add' | 'edit', config: IndicatorConfig, weightInput: string) {
  if (!Number.isSafeInteger(marketId) || marketId <= 0 || !['market', 'macro', 'technical'].includes(category) || !/^[a-z0-9_-]{1,80}$/.test(indicator) || config.indicator !== indicator || config.category !== category) throw new Error('Indicator hoort niet bij deze selectie.');
  if (!['standard', 'contrarian', 'custom'].includes(config.score_mode) || !['add', 'edit'].includes(mode)) throw new Error('Ongeldige scoremodus.');
  const weight = Number(weightInput.replace(',', '.'));
  if (!weightInput.trim() || !Number.isFinite(weight) || weight < 0 || weight > 3) throw new Error('Gewicht moet tussen 0 en 3 liggen.');
  if (config.rules.length > 5) throw new Error('Onverwachte scoreregels.');
  const rules = config.rules.map(rule => ({ ...rule }));
  if (config.score_mode === 'custom') {
    if (rules.length !== 5) throw new Error('Custom scoring vereist vijf bestaande regels.');
    rules.forEach((rule, index) => {
      if (rule.range_min !== index * 20 || rule.range_max !== (index + 1) * 20 || !/^\d{1,3}$/.test(String(rule.score)) || Number(rule.score) > 100) throw new Error('Elke vaste scoreband vereist een score van 0 tot 100.');
      if (rule.trend != null && (typeof rule.trend !== 'string' || rule.trend.length > 80)) throw new Error('Trend is te lang.');
      rule.score = Number(rule.score);
    });
  }
  return { market_id: marketId, category, indicator, mode, score_mode: config.score_mode, weight, rules };
}
