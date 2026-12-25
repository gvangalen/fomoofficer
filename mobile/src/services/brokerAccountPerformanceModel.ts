/** Display only a complete, dated, account-bound backend result; never infer zero. */
export function canShowBrokerResult(input: unknown): boolean {
  if (!input || typeof input !== "object" || Array.isArray(input)) return false;
  const data = input as Record<string, unknown>;
  const known = (value: unknown): value is number => typeof value === "number" && Number.isFinite(value);
  if (data.coverage_complete !== true || !["ready", "stale"].includes(String(data.status))
      || data.currency !== "EUR" || data.scope !== "broker_spot_account"
      || data.basis !== "cashflow_adjusted_equity" || !/^[a-f0-9]{64}$/.test(String(data.account_binding || ""))) return false;
  const start = Date.parse(String(data.start_at)), end = Date.parse(String(data.end_at));
  if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return false;
  const values = [data.opening_equity_eur, data.closing_equity_eur, data.deposits_eur, data.withdrawals_eur];
  if (!values.every(value => known(value) && value >= 0) || !known(data.result_eur)) return false;
  return Math.abs(Number(data.closing_equity_eur) - Number(data.opening_equity_eur) - Number(data.deposits_eur) + Number(data.withdrawals_eur) - data.result_eur) <= 0.01;
}
