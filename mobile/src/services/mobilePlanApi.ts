import { apiClient } from './apiClient';
export type SavedPlanRecord = Record<string, unknown>;
export const mobilePlanApi = {
  setups: () => apiClient.get<SavedPlanRecord[]>('/api/setups'),
  setup: (id: number) => apiClient.get<SavedPlanRecord>(`/api/setups/${id}`),
  saveSetup: (data: SavedPlanRecord, id?: number) => id ? apiClient.patch(`/api/setups/${id}`, data) : apiClient.post('/api/setups', data),
  strategies: () => apiClient.post<SavedPlanRecord[]>('/api/strategies/query?format=mobile', {}),
  fullStrategies: () => apiClient.post<SavedPlanRecord[]>('/api/strategies/query', {}),
  saveStrategy: (data: SavedPlanRecord, id?: number) => id ? apiClient.put(`/api/strategies/${id}`, data) : apiClient.post('/api/strategies', data),
  deleteStrategy: (id: number) => apiClient.delete(`/api/strategies/${id}`),
};
