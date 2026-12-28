import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { createScopedRequestGate } from '../services/scopedRequestGate';

/** Never display or commit a response from a previous asset/pair selection. */
export function useAnalysisResource<T>({ resourceKey, fallbackData, fetcher, enabled = true }: {
  resourceKey: string; fallbackData: T; fetcher: () => Promise<T>; enabled?: boolean;
}) {
  const gate = useRef(createScopedRequestGate()).current;
  const selection = useMemo(() => ({ key: resourceKey }), [resourceKey]);
  useLayoutEffect(() => {
    gate.activate(selection);
    return () => gate.retire(selection);
  }, [gate, selection]);
  const [snapshot, setSnapshot] = useState<{
    selection: typeof selection; data: T; ready: boolean; error: Error | null;
    loading: boolean; refreshing: boolean; updatedAt: string;
  } | null>(null);
  const load = useCallback(async (mode: 'initial' | 'refresh' | 'silent') => {
    if (!enabled || !gate.isCurrent(selection)) return;
    const ticket = gate.beginRequest(selection);
    if (mode !== 'silent') setSnapshot(previous => ({ selection, data: previous?.selection === selection ? previous.data : fallbackData,
      ready: previous?.selection === selection && previous.ready, error: null,
      loading: mode === 'initial', refreshing: mode === 'refresh', updatedAt: previous?.updatedAt || '' }));
    try {
      const data = await fetcher();
      if (!gate.accepts(ticket)) return;
      setSnapshot({ selection, data, ready: true, error: null, loading: false, refreshing: false,
        updatedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) });
    } catch (error) {
      if (!gate.accepts(ticket)) return;
      setSnapshot(previous => ({ selection, data: previous?.selection === selection ? previous.data : fallbackData,
        ready: previous?.selection === selection && previous.ready,
        error: error instanceof Error ? error : new Error('Analysis unavailable'), loading: false, refreshing: false,
        updatedAt: previous?.updatedAt || '' }));
      if (mode === 'silent') throw error;
    }
    // Fallback is intentionally not a dependency: callers may pass a fresh [].
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, fetcher, gate, selection]);
  useEffect(() => { void load('initial'); }, [load]);
  const current = snapshot?.selection === selection ? snapshot : null;
  return { data: current?.data ?? fallbackData, ready: current?.ready ?? false,
    error: current?.error ?? null, loading: enabled && (current?.loading ?? true),
    refreshing: current?.refreshing ?? false, isStale: Boolean(current?.error),
    updatedAt: current?.updatedAt ?? '', refresh: () => load('refresh'), refreshSilent: () => load('silent') };
}
