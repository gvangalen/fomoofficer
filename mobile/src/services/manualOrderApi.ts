import { apiClient, ApiError } from './apiClient';
import type { OrderIntent, OrderPreview } from './manualOrderReview';

export const manualOrderApi = {
  paperPrice(botId: number) {
    return apiClient.get<{ bot_id: number; symbol: string; price_eur: number; source_observed_at: string }>(`/api/bot/${botId}/paper-price-eur`);
  },
  async preview(intent: OrderIntent, live: boolean) {
    try {
      return await apiClient.post<OrderPreview>(live ? '/api/orders/manual/preflight' : '/api/orders/preview', intent);
    } catch (error) {
      if (live && error instanceof ApiError && error.status === 409) {
        const detail = (error.payload as { detail?: unknown })?.detail;
        if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
          return { ...detail, ok: false, blocked: true, is_live: true } as OrderPreview;
        }
      }
      throw error;
    }
  },
  execute(payload: ReturnType<typeof import('./manualOrderReview').reviewedOrderPayload>) {
    return apiClient.post<Record<string, unknown>>('/api/orders/manual', payload);
  },
  exchangeCheck(orderId: number) {
    return apiClient.get<Record<string, unknown>>(`/api/orders/manual/${orderId}/exchange-check`);
  },
  status(botId: number, idempotencyKey: string) {
    return apiClient.get<{ found: boolean; status: string; order_id: number | null }>('/api/orders/manual/status', { bot_id: botId, idempotency_key: idempotencyKey });
  },
  assess(botId: number, live: boolean) {
    return live
      ? apiClient.post<Record<string, unknown>>(`/api/bot/${botId}/live-assessment`, {})
      : apiClient.post<Record<string, unknown>>('/api/bot/paper/reassess', { bot_id: botId, paper_only: true });
  },
};
