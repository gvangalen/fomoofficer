export type AnalysisPeriod = 'day' | 'week' | 'month' | 'quarter';
export type AnalysisPeriods = Record<'market' | 'macro' | 'technical', AnalysisPeriod>;
export const periodHours: Record<AnalysisPeriod, number> = { day: 24, week: 168, month: 720, quarter: 2160 };
