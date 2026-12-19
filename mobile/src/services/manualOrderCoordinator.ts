// A bot can appear inline and in a sheet at the same time. Serialize both
// controllers, including the durable recovery read, before any order send.
const active = new Set<string>();
export function acquireManualOrder(key: string) {
  if (active.has(key)) return false;
  active.add(key);
  return true;
}
export function releaseManualOrder(key: string) { active.delete(key); }

/** Native needs the process mutex; web also needs a cross-tab exclusive lock. */
export async function acquireBrowserManualOrder(key: string): Promise<() => void> {
  if (typeof document === 'undefined') return () => {};
  if (typeof navigator === 'undefined' || !navigator.locks) throw new Error('Veilige ordervergrendeling is niet beschikbaar in deze browser.');
  return new Promise((resolve, reject) => {
    navigator.locks.request(key, {ifAvailable: true}, lock => {
      if (!lock) {reject(new Error('Een order voor deze bot wordt in een ander venster verwerkt.'));return;}
      return new Promise<void>(release => resolve(release));
    }).catch(reject);
  });
}
