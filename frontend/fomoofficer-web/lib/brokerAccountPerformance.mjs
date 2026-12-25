/** Display only a complete, dated, account-bound backend result; never infer zero. */
export function canShowBrokerResult(input) {
  if (!input || typeof input !== "object" || Array.isArray(input)) return false;
  const known = value => typeof value === "number" && Number.isFinite(value);
  if (input.coverage_complete !== true || !["ready", "stale"].includes(input.status)
      || input.currency !== "EUR" || input.scope !== "broker_spot_account"
      || input.basis !== "cashflow_adjusted_equity" || !/^[a-f0-9]{64}$/.test(input.account_binding || "")) return false;
  const start = Date.parse(input.start_at), end = Date.parse(input.end_at);
  if (!Number.isFinite(start) || !Number.isFinite(end) || end <= start) return false;
  const values = [input.opening_equity_eur, input.closing_equity_eur, input.deposits_eur, input.withdrawals_eur];
  if (!values.every(value => known(value) && value >= 0) || !known(input.result_eur)) return false;
  return Math.abs(input.closing_equity_eur - input.opening_equity_eur - input.deposits_eur + input.withdrawals_eur - input.result_eur) <= 0.01;
}

/** fetchAuth already returns parsed JSON, not a native Response object. */
export async function readBrokerAccountResult(fetcher, current, signal) {
  const data = await fetcher("/api/portfolio/account-performance", {forceFresh:true, signal});
  if (!current()) return null;
  if (data?.sync_required === true) {
    const synced = await fetcher("/api/portfolio/account-performance/sync", {method:"POST", signal});
    return current() ? synced : null;
  }
  return data;
}
