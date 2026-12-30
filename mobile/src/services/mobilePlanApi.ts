import { apiClient } from './apiClient';
export type SavedPlanRecord = Record<string, unknown>;
export type SavedPlan = {
  plan_id: number;
  revision: string;
  setup: SavedPlanRecord;
  strategy: SavedPlanRecord | null;
  strategy_id: number | null;
  state: 'draft' | 'paired' | 'conflict';
  can_copy?: boolean;
};

export type PlanCopyDocument = {
  source: { plan_id: number; market: string; name: string; amount_eur: number | null;
    bots: { id: number; is_active: boolean; is_live: boolean }[] };
  destination: string;
  market: { currency?: string | null };
  setup: { name: string; setup_type: string; timeframe: string; dca_frequency?: string;
    dca_trigger_mode?: string; dca_day?: number | string; dca_month_day?: number; [field: string]: unknown };
  strategy: { base_amount: number | null; execution_mode: string;
    decision_curve?: { input: string; interpolation?: string; weights_policy?: string;
      min_multiplier: number; max_multiplier: number; points: { x: number; y: number }[] } };
  existing: { market: string; name: string; plan_id?: number; draft_ref?: string }[];
  missing: string[];
  executable: false;
  exact_amount_review: boolean;
  rule_hash?: string;
};
export type CopyDraft = { draft_ref: string; document: PlanCopyDocument };
export type CopyReview = CopyDraft & { intent: SavedPlanRecord; proof: string };

export const mobilePlanApi = {
  discardCopy: (ref: string) => apiClient.delete<{ discarded: boolean }>(`/api/plans/copies/${encodeURIComponent(ref)}`),
  pendingCopies: () => apiClient.get<CopyDraft[]>('/api/plans/copies'),
  previewCopy: (fields: SavedPlanRecord) => apiClient.post<CopyReview>('/api/plans/copies/preview', fields),
  storeCopy: ({ intent, proof, draft_ref }: CopyReview, separate: boolean) =>
    apiClient.post<CopyDraft>('/api/plans/copies', { intent, proof, draft_ref, separate }),
  confirmCopy: (ref: string, fields: SavedPlanRecord) =>
    apiClient.post<{ plan_id: number }>(`/api/plans/copies/${encodeURIComponent(ref)}/confirm`, fields),
  plans: () => apiClient.get<SavedPlan[]>('/api/plans'),
  savePlan: (setup: SavedPlanRecord, strategy: SavedPlanRecord) =>
    apiClient.post('/api/plans', { setup, strategy }),
  changePlan: (setupId: number, strategyId: number, revision: string, setup: SavedPlanRecord, strategy: SavedPlanRecord) =>
    apiClient.patch(`/api/plans/${setupId}`, { setup, strategy, revision, strategy_id: strategyId }),
  removePlan: (setupId: number, revision: string, strategyId?: number) =>
    apiClient.delete(`/api/plans/${setupId}`, { revision, ...(strategyId == null ? {} : { strategy_id: strategyId }) }),
  setups: () => apiClient.get<SavedPlanRecord[]>('/api/setups'),
  setup: (id: number) => apiClient.get<SavedPlanRecord>(`/api/setups/${id}`),
  saveSetup: (data: SavedPlanRecord, id: number, revision: string) =>
    apiClient.patch(`/api/plans/${id}`, { setup: data, strategy: {}, strategy_id: null, revision }),
  strategies: () => apiClient.post<SavedPlanRecord[]>('/api/strategies/query?format=mobile', {}),
  fullStrategies: () => apiClient.post<SavedPlanRecord[]>('/api/strategies/query', {}),
  completePlan: (data: SavedPlanRecord) => apiClient.post('/api/strategies', data),
};
