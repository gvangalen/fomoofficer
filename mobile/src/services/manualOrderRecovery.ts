export type PendingManualOrder = { idempotencyKey: string; orderId: number | null };
export function terminalManualOrder(status: unknown) {
  return typeof status === 'string' && ['filled', 'cancelled', 'canceled', 'rejected'].includes(status);
}
export function parsePendingManualOrder(value: string): PendingManualOrder {
  const data = JSON.parse(value);
  if (!data || typeof data.idempotencyKey !== 'string' || data.idempotencyKey.length < 8
    || data.idempotencyKey.length > 128 || (data.orderId !== null && (!Number.isInteger(data.orderId) || data.orderId <= 0))) throw new Error('Ongeldige opgeslagen orderstatus. Neem contact op met support voordat je een nieuwe order plaatst.');
  return { idempotencyKey: data.idempotencyKey, orderId: data.orderId };
}
