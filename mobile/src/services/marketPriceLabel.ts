/** Display only a verified quote; never silently relabel a market as USD. */
export function marketPriceLabel(value: number | null | undefined, quote: string | null | undefined, locale: string): string {
  if (typeof value !== 'number' || !Number.isFinite(value) || !quote?.trim()) return '—';
  const unit = quote.trim().toUpperCase();
  const options = { minimumFractionDigits: 0, maximumFractionDigits: Math.abs(value) < 1 ? 6 : 2 };
  if (unit === 'EUR' || unit === 'USD') return new Intl.NumberFormat(locale, { ...options, style: 'currency', currency: unit }).format(value);
  return `${new Intl.NumberFormat(locale, options).format(value)} ${unit}`;
}
