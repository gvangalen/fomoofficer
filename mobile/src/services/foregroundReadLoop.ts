type LoopOptions = {
  read: () => Promise<unknown>; visible: () => boolean;
  schedule: (callback: () => void, delay: number) => unknown;
  cancel: (timer: unknown) => void; intervalMs: number;
};

/** A bounded read loop: visibility/focus events never queue concurrent reads. */
export function createForegroundReadLoop({ read, visible, schedule, cancel, intervalMs }: LoopOptions) {
  let retired = false; let busy = false; let failures = 0; let timer: unknown;
  const clear = () => { if (timer !== undefined) cancel(timer); timer = undefined; };
  const run = async () => {
    clear();
    if (retired || busy || !visible()) return;
    busy = true;
    try { await read(); failures = 0; } catch { failures += 1; }
    finally {
      busy = false;
      if (!retired && visible()) timer = schedule(() => { void run(); }, intervalMs * 2 ** Math.min(failures, 3));
    }
  };
  return { resume: () => { if (visible()) void run(); else clear(); }, stop: () => { retired = true; clear(); } };
}
