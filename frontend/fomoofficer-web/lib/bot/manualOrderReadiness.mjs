export function validBrokerBinding(binding) {
  return binding && [binding.broker_connection_id,binding.broker_credential_version].every(value=>Number.isSafeInteger(value)&&value>0)
    && ["bitvavo","bybit"].includes(binding.broker_name) && binding.broker_region==="eu";
}
export function isManualOrderExecutionBlocked(preview) {
  return Boolean(
    preview?.blocked || preview?.ok !== true
    || (preview?.is_live && preview?.requires_broker_binding && !validBrokerBinding(preview.broker_binding))
    || preview?.code === "EXACT_MARKET_EXECUTION_PENDING"
    || (preview?.is_live && preview?.requires_exact_live_binding && preview?.preflight_record_persisted !== true)
    || (preview?.is_live && preview?.requires_exact_live_binding && !preview?.preflight_record_id)
  );
}

export function canConfirmManualOrder(preview, liveIntentConfirmed, loading) {
  if (!preview || loading || isManualOrderExecutionBlocked(preview)) return false;
  return !preview.is_live || Boolean(liveIntentConfirmed);
}
