// A bot can appear inline and in a sheet at the same time. Serialize both
// controllers, including the durable recovery read, before any order send.
const active = new Set<string>();
export function acquireManualOrder(key: string) {
  if (active.has(key)) return false;
  active.add(key);
  return true;
}
export function releaseManualOrder(key: string) { active.delete(key); }
