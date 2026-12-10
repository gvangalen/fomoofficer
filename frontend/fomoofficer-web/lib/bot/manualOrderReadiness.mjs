export function isManualOrderExecutionBlocked(preview) {
  return Boolean(
    preview?.blocked || preview?.ok !== true
    || preview?.code === "EXACT_MARKET_EXECUTION_PENDING"
  );
}

export function canConfirmManualOrder(preview, liveIntentConfirmed, loading) {
  if (!preview || loading || isManualOrderExecutionBlocked(preview)) return false;
  return !preview.is_live || Boolean(liveIntentConfirmed);
}
