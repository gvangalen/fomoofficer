export function isManualOrderExecutionBlocked(preview) {
  return Boolean(
    preview?.blocked || preview?.ok !== true
    || preview?.code === "EXACT_MARKET_EXECUTION_PENDING"
    || (preview?.is_live && preview?.requires_exact_live_binding && preview?.preflight_record_persisted !== true)
    || (preview?.is_live && preview?.requires_exact_live_binding && !preview?.preflight_record_id)
  );
}

export function canConfirmManualOrder(preview, liveIntentConfirmed, loading) {
  if (!preview || loading || isManualOrderExecutionBlocked(preview)) return false;
  return !preview.is_live || Boolean(liveIntentConfirmed);
}
