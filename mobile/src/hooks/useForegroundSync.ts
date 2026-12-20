import { createForegroundReadLoop } from '../services/foregroundReadLoop';
import { useEffect, useRef } from 'react';
import { AppState, Platform } from 'react-native';

/** Read-only foreground synchronization. One request at a time; no catch-up burst. */
export function useForegroundSync(read: () => Promise<unknown>, enabled: boolean, scope: unknown, intervalMs = 4000) {
  const latest = useRef(read); latest.current = read;
  useEffect(() => {
    if (!enabled) return;
    const loop = createForegroundReadLoop({ read: () => latest.current(), intervalMs,
      visible: () => AppState.currentState !== 'background' && AppState.currentState !== 'inactive'
        && (Platform.OS !== 'web' || typeof document === 'undefined' || document.visibilityState !== 'hidden'),
      schedule: (callback, delay) => setTimeout(callback, delay),
      cancel: timer => clearTimeout(timer as ReturnType<typeof setTimeout>),
    });
    const resume = loop.resume;
    const listener = AppState.addEventListener('change', resume);
    if (Platform.OS === 'web' && typeof window !== 'undefined') {
      window.addEventListener('focus', resume); document.addEventListener('visibilitychange', resume);
    }
    resume();
    return () => { loop.stop(); listener.remove();
      if (Platform.OS === 'web' && typeof window !== 'undefined') { window.removeEventListener('focus', resume); document.removeEventListener('visibilitychange', resume); }
    };
  }, [enabled, scope, intervalMs]);
}
