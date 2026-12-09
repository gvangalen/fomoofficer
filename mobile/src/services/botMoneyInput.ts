export function parseBotMoneyInput(value: string): number | null {
  const trimmed = value.trim();
  if (!trimmed) return 0;
  if (!/^\d+(?:[,.]\d{1,2})?$/.test(trimmed)) return null;
  const parsed = Number(trimmed.replace(',', '.'));
  return Number.isFinite(parsed) ? parsed : null;
}

export function formatBotMoneyInput(value: number): string {
  if (!Number.isFinite(value) || value === 0) return '';
  return String(value);
}
