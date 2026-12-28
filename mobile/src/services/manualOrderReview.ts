export type OrderIntent = {
  bot_id: number; symbol: string; side: 'buy' | 'sell'; quantity: number;
  price: number; price_currency: string; idempotency_key: string;
  risk_acknowledged: boolean; setup_block_acknowledged: boolean;
  missing_indicator_acknowledged: boolean;
  live_preflight_token?: string; live_preflight_action_id?: string;
};
export type OrderPreview = Record<string, unknown> & {
  ok?: boolean; blocked?: boolean; code?: string; message?: string;
  is_live?: boolean; requires_exact_live_binding?: boolean;
  preflight_record_persisted?: boolean; preflight_record_id?: string;
  paper_preview_token?: string; price?: number; quantity?: number;
  price_currency?: string; gross_eur?: number; notional_eur?: number;
};

/** Same fail-closed contract as desktop lib/bot/manualOrderReadiness.mjs. */
export function orderReviewReady(preview: OrderPreview | null, live: boolean, exact: boolean) {
  if (!preview || preview.ok !== true || preview.blocked || preview.code === 'EXACT_MARKET_EXECUTION_PENDING') return false;
  if (preview.is_live !== live || !Number.isFinite(preview.price) || Number(preview.price) <= 0
    || !Number.isFinite(preview.quantity) || Number(preview.quantity) <= 0) return false;
  if (live && preview.requires_broker_binding) {
    const binding=preview.broker_binding as Record<string,unknown>|null;
    if(!binding||![binding.broker_connection_id,binding.broker_credential_version].every(value=>typeof value==='number'&&Number.isSafeInteger(value)&&value>0)
      || !['bitvavo','bybit'].includes(String(binding.broker_name))||binding.broker_region!=='eu') return false;
  }
  if (live && exact && (preview.preflight_record_persisted !== true || !preview.preflight_record_id)) return false;
  if (!live && (!preview.paper_preview_token || preview.price_currency !== 'EUR')) return false;
  return true;
}

export function reviewedOrderPayload(intent: OrderIntent, preview: OrderPreview) {
  return {
    ...intent, quantity: preview.quantity, price: preview.price,
    price_currency: preview.price_currency, value_eur: preview.gross_eur ?? preview.notional_eur,
    paper_preview_token: preview.paper_preview_token,
    live_preflight_record_id: preview.preflight_record_id,
  };
}
