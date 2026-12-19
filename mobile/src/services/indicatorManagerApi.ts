import { apiClient } from './apiClient';
import type { IndicatorCategory, IndicatorConfig } from './indicatorManagerModel';
const endpoint = '/api/workspace/exact-market/indicator-config';
const query = (marketId: number, category: IndicatorCategory, indicator: string) => ({ market_id: marketId, category, indicator });
export const indicatorManagerApi = {
  catalog(category: IndicatorCategory) {
    return apiClient.get<unknown>(category === 'market' ? '/api/market/indicator_names' : `/api/${category}/indicators`);
  },
  workspace(symbol: string, quote_currency: string) {
    return apiClient.get<{ market_id: number; categories?: Record<string, { rows?: { name?: string; indicator?: string }[] }> }>('/api/workspace/exact-market', { symbol, quote_currency });
  },
  get(marketId: number, category: IndicatorCategory, indicator: string) {
    return apiClient.get<IndicatorConfig>(endpoint, query(marketId, category, indicator));
  },
  save(payload: unknown) { return apiClient.put<{ status?: string }>(endpoint, payload); },
  remove(marketId: number, category: IndicatorCategory, indicator: string) {
    return apiClient.delete(endpoint, query(marketId, category, indicator));
  },
};
