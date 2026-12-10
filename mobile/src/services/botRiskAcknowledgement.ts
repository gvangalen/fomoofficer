type BotRiskAcknowledgement = {
  message: string;
  reasons: string[];
};

export function botRiskAcknowledgement(error: unknown): BotRiskAcknowledgement | null {
  if (!error || typeof error !== 'object' || !('status' in error)
      || error.status !== 409 || !('payload' in error)) return null;
  const payload = error.payload;
  if (!payload || typeof payload !== 'object' || !('detail' in payload)) return null;
  const detail = payload.detail;
  if (!detail || typeof detail !== 'object' || !('code' in detail)
      || detail.code !== 'BOT_RISK_ACK_REQUIRED') return null;
  const event = 'behavioral_event' in detail ? detail.behavioral_event : null;
  const reasons = event && typeof event === 'object' && 'reasons' in event && Array.isArray(event.reasons)
    ? event.reasons.filter((reason): reason is string => typeof reason === 'string' && reason.trim().length > 0)
    : [];
  if (reasons.length === 0) return null;
  return {
    message: 'message' in detail && typeof detail.message === 'string' ? detail.message : '',
    reasons,
  };
}

export function botUpdateErrorMessage(error: unknown): string {
  if (error && typeof error === 'object' && 'payload' in error
      && error.payload && typeof error.payload === 'object'
      && 'detail' in error.payload) {
    const detail = error.payload.detail;
    if (typeof detail === 'string' && detail.trim()) return detail;
    if (detail && typeof detail === 'object' && 'message' in detail
        && typeof detail.message === 'string' && detail.message.trim()) return detail.message;
  }
  return error instanceof Error ? error.message : 'Bot opslaan mislukt.';
}
