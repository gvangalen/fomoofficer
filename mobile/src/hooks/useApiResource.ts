import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react';
import { useAuth } from '../auth/AuthProvider';
import { createScopedRequestGate } from '../services/scopedRequestGate';
import { useForegroundSync } from './useForegroundSync';

type UseApiResourceOptions<T> = {
  fallbackData: T; fetcher: () => Promise<T>; enabled?: boolean;
  /** Opt in only for inexpensive GET resources on the visible screen. */
  synchronize?: boolean;
};

export function useApiResource<T>({ enabled = true, fallbackData, fetcher, synchronize = false }: UseApiResourceOptions<T>) {
  const { user } = useAuth();
  const gate = useRef(createScopedRequestGate()).current;
  const selection = useMemo(() => ({ key: String(user?.id ?? 'signed-out'), fetcher, enabled }), [user?.id, fetcher, enabled]);
  const inflight = useRef<object | null>(null);
  useLayoutEffect(() => { gate.activate(selection); return () => gate.retire(selection); }, [gate, selection]);
  const [snapshot, setSnapshot] = useState<{ selection: typeof selection; data: T; error: Error | null; loading: boolean; refreshing: boolean; updatedAt: string } | null>(null);
  const load = useCallback(async (mode: 'initial' | 'refresh' | 'silent' = 'refresh') => {
    if (!enabled || !gate.isCurrent(selection) || (mode === 'silent' && inflight.current === selection)) return;
    const ticket = gate.beginRequest(selection); inflight.current = selection;
    if (mode !== 'silent') setSnapshot(previous => ({ selection, data: previous?.selection === selection ? previous.data : fallbackData,
      error: null, loading: mode === 'initial', refreshing: mode === 'refresh', updatedAt: previous?.selection === selection ? previous.updatedAt : '' }));
    try {
      const next = await fetcher();
      if (!gate.accepts(ticket)) return;
      setSnapshot(previous => ({ selection, data: previous?.selection === selection && JSON.stringify(previous.data) === JSON.stringify(next) ? previous.data : next,
        error: null, loading: false, refreshing: false, updatedAt: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) }));
    } catch (error) {
      if (!gate.accepts(ticket)) return;
      setSnapshot(previous => ({ selection, data: previous?.selection === selection ? previous.data : fallbackData,
        error: error instanceof Error ? error : new Error('Unable to refresh data'), loading: false, refreshing: false, updatedAt: previous?.selection === selection ? previous.updatedAt : '' }));
      if (mode === 'silent') throw error;
    } finally { if (gate.accepts(ticket)) inflight.current = null; }
    // Fallback values may be fresh array literals, not resource identities.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, fetcher, gate, selection]);
  useEffect(() => { void load('initial'); }, [load]);
  useForegroundSync(() => load('silent'), synchronize && enabled && Boolean(user?.id), selection);
  const current = snapshot?.selection === selection ? snapshot : null;
  return { data: current?.data ?? fallbackData, error: current?.error ?? null, isStale: Boolean(current?.error),
    loading: enabled && (current?.loading ?? true), refreshing: current?.refreshing ?? false,
    updatedAt: current?.updatedAt ?? '', refresh: () => load('refresh') };
}
