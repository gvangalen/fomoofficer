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

/** Publish the authenticated cached read before awaiting an optional refresh. */
export async function readBrokerAccountResult<T>(
  fetcher: (path: string, options: {signal: AbortSignal; method?: 'POST'}) => Promise<T>,
  current: () => boolean,
  signal: AbortSignal,
  onRead?: (data: T) => void,
  account?: {connectionId:number;credentialVersion:number},
): Promise<T | null> {
  if (account && ![account.connectionId,account.credentialVersion].every(value => Number.isSafeInteger(value) && value > 0)) throw new Error('invalid_broker_selection');
  const query = account ? `?broker_connection_id=${account.connectionId}&broker_credential_version=${account.credentialVersion}` : '';
  const data = await fetcher(`/api/portfolio/account-performance${query}`,  {signal});
  if (!current()) return null;
  onRead?.(data);
  if (!current()) return null;
  if ((data as {sync_required?: boolean} | null)?.sync_required === true) {
    try {
      const synced = await fetcher(`/api/portfolio/account-performance/sync${query}`,  {method: 'POST', signal});
      if (!current()) return null;
      const pending = synced as Record<string, unknown> | null;
      const cached = data as Record<string, unknown>;
      if (canShowBrokerResult(data) && pending?.status === 'syncing' && pending.reason === null
          && pending.sync_required === true && pending.account_binding === cached.account_binding
          && pending.currency === cached.currency && pending.scope === cached.scope && pending.basis === cached.basis) return data;
      return synced;
    } catch (error) {
      if (!current()) return null;
      const failure = error as {status?: unknown; name?: unknown} | null;
      const transportFailure = failure?.status === 0 || (failure?.status === undefined
        && ['TypeError', 'TimeoutError'].includes(String(failure?.name)));
      if (transportFailure && canShowBrokerResult(data)) return data;
      throw error;
    }
  }
  return data;
}
