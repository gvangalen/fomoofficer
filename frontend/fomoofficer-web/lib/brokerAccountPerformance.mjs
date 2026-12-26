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
export async function readBrokerAccountResult(fetcher, current, signal, onRead, account) {
  const query = account ? `?broker_connection_id=${account.connectionId}&broker_credential_version=${account.credentialVersion}` : "";
  if (account && (![account.connectionId, account.credentialVersion].every(value => Number.isSafeInteger(value) && value > 0))) throw new Error("invalid_broker_selection");
  const data = await fetcher(`/api/portfolio/account-performance${query}`, {forceFresh:true, signal});
  if (!current()) return null;
  onRead?.(data);
  if (!current()) return null;
  if (data?.sync_required === true) {
    try {
      const synced = await fetcher(`/api/portfolio/account-performance/sync${query}`, {method:"POST", signal});
      if (!current()) return null;
      if (canShowBrokerResult(data) && synced?.status === "syncing" && synced.reason === null
          && synced.sync_required === true && synced.account_binding === data.account_binding
          && synced.currency === data.currency && synced.scope === data.scope && synced.basis === data.basis) return data;
      return synced;
    } catch (error) {
      if (!current()) return null;
      const transportFailure = error?.status === 0 || (error?.status === undefined
        && ["TypeError", "TimeoutError"].includes(error?.name));
      if (transportFailure && canShowBrokerResult(data)) return data;
      throw error;
    }
  }
  return data;
}
