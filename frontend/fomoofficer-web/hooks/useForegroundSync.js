"use client";
import { createForegroundReadLoop } from "@/lib/foregroundReadLoop.mjs";
import { useEffect, useRef } from "react";

/** Only schedule opted-in GET reads. The guard must be checked before commits. */
export function useForegroundSync(read, enabled, scope, intervalMs = 4000) {
  const latest = useRef(read); latest.current = read;
  const identity = useRef(null);
  // Invalidate before effects, including A → B → A and disable during a read.
  const identityScope = `${enabled}:${scope}`;
  if (identity.current?.scope !== identityScope) identity.current = { scope: identityScope };
  const token = identity.current;
  useEffect(() => {
    if (!enabled) return;
    let retired = false;
    const current = () => !retired && identity.current === token;
    const loop = createForegroundReadLoop({ read: () => latest.current(current), intervalMs,
      visible: () => current() && document.visibilityState !== "hidden",
      schedule: (callback, delay) => setTimeout(callback, delay), cancel: clearTimeout,
    });
    const resume = loop.resume;
    window.addEventListener("focus", resume); document.addEventListener("visibilitychange", resume);
    resume();
    return () => { retired = true; loop.stop(); window.removeEventListener("focus", resume); document.removeEventListener("visibilitychange", resume); };
  }, [enabled, scope, intervalMs, token]);
}
