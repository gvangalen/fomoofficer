export type Allocation = { cash: number; stocks: number; crypto: number };
export const allocationKeys = ['cash', 'stocks', 'crypto'] as const;
export function validAllocation(value: Allocation) {
  return allocationKeys.every(key => Number.isInteger(value[key]) && value[key] >= 0 && value[key] <= 100) && allocationKeys.reduce((sum,key) => sum+value[key],0) === 100;
}
export function confirmedAllocationGoal(value: Allocation) {
  if (!validAllocation(value)) throw new Error('De drie percentages moeten samen 100% zijn.');
  return `Gewenste verdeling: ${value.cash}% cash, ${value.stocks}% aandelen/ETF’s, ${value.crypto}% crypto.`;
}
export function cashPreferenceKey(environment: 'live' | 'paper') { return environment === 'live' ? 'live_cash_alert_below_pct' : 'paper_cash_alert_below_pct'; }
export function parseAllocationGoal(goal: string): Allocation | null {
  const match=goal.match(/^(?:Gewenste verdeling|Desired allocation|Gewünschte Verteilung): (\d+)% (?:cash|Geldbestand), (\d+)% (?:aandelen\/ETF’s|stocks\/ETFs|Aktien\/ETFs), (\d+)% (?:crypto|Krypto)\.$/);
  const value=match ? {cash:Number(match[1]),stocks:Number(match[2]),crypto:Number(match[3])}:null;
  return value && validAllocation(value) ? value : null;
}
