export const profileGroups = [
  ['trader_types', 'traderTypes', 'traderTypes'], ['primary_timeframes', 'timeframes', 'timeframes'],
  ['asset_focus', 'assetFocus', 'assetFocus'], ['investment_goals_list', 'goals', 'goals'],
  ['experience_levels', 'experienceLevels', 'experience'], ['risk_profiles', 'riskProfiles', 'risk'],
  ['behavior_flags', 'behaviorFlags', 'behavior'],
] as const;
export type ProfileField = typeof profileGroups[number][0];
export type TraderProfile = Record<ProfileField, string[]> & { trader_context: string };
const list = (value: unknown) => Array.isArray(value) ? value.filter((item): item is string => typeof item === 'string' && Boolean(item)) : typeof value === 'string' && value.trim() ? [value] : [];
export function readTraderProfile(preferences: Record<string, unknown>): TraderProfile {
  return {
    trader_types: list(preferences.trader_types ?? preferences.trader_type),
    primary_timeframes: list(preferences.primary_timeframes), asset_focus: list(preferences.asset_focus),
    investment_goals_list: list(preferences.investment_goals_list ?? preferences.investment_goals),
    experience_levels: list(preferences.experience_levels ?? preferences.experience_level),
    risk_profiles: list(preferences.risk_profiles ?? preferences.risk_profile),
    behavior_flags: list(preferences.behavior_flags ?? preferences.behavior_flag),
    trader_context: typeof preferences.trader_context === 'string' ? preferences.trader_context.slice(0, 1000) : '',
  };
}
export function writeTraderProfile(form: TraderProfile) {
  if (profileGroups.slice(0, 6).some(([field]) => !form[field].length)) throw new Error('incomplete_profile');
  return { ...form, trader_type: form.trader_types[0] || '', investment_goals: form.investment_goals_list[0] || '',
    experience_level: form.experience_levels[0] || '', risk_profile: form.risk_profiles[0] || '',
    trader_context: form.trader_context.trim().slice(0, 1000) };
}
export function validProfileTimeZone(value: string) {
 try { if(!value.trim()) return false; new Intl.DateTimeFormat('en-US',{timeZone:value.trim()}).format(); return true; } catch { return false; }
}
