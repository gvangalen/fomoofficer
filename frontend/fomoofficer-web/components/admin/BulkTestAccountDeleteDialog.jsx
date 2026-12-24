"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useAuth } from "@/components/auth/AuthProvider";
import OverlayShell from "@/components/ui/OverlayShell";
import { deleteAdminTestUser } from "@/lib/api/admin";
import { deleteTestAccountSelection } from "@/lib/adminTestAccounts";

export default function BulkTestAccountDeleteDialog({ targets, copy, onClose }) {
  const { user } = useAuth();
  const [confirmation, setConfirmation] = useState("");
  const [acknowledged, setAcknowledged] = useState(false);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState(0);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(false);
  const busyRef = useRef(false);
  const completedRef = useRef(0);
  const attemptedRef = useRef(false);
  const resultsCloseRef = useRef(null);
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;
  const aliveRef = useRef(true);
  const actorRef = useRef(user?.id);
  const currentActorRef = useRef(user);
  currentActorRef.current = user;
  useEffect(() => {
    aliveRef.current = true;
    return () => { aliveRef.current = false; };
  }, []);
  useEffect(() => {
    if (results) resultsCloseRef.current?.focus();
  }, [results]);
  const canContinue = () => aliveRef.current && currentActorRef.current?.role === "admin"
    && currentActorRef.current?.id === actorRef.current;
  const phrase = copy.bulk.phrase.replace("{count}", targets.length);
  const isCloseBlocked = useCallback(() => busyRef.current, []);
  const close = useCallback(() => {
    if (!busyRef.current) onCloseRef.current(completedRef.current, attemptedRef.current);
  }, []);

  const submit = async (event) => {
    event.preventDefault();
    if (busyRef.current || attemptedRef.current || results || !canContinue() || !acknowledged || confirmation.trim() !== phrase) return;
    busyRef.current = true;
    attemptedRef.current = true;
    setBusy(true);
    try {
      const outcomes = await deleteTestAccountSelection(targets,
        (id, email) => deleteAdminTestUser(id, email, { preventReplay: true }),
        (done) => { if (aliveRef.current) setProgress(done); }, canContinue);
      completedRef.current = outcomes.filter((item) => item.outcome === "deleted").length;
      if (aliveRef.current) setResults(outcomes);
    } catch {
      if (aliveRef.current) setError(true);
    } finally {
      busyRef.current = false;
      if (aliveRef.current) setBusy(false);
    }
  };

  return (
    <OverlayShell isOpen onClose={close} isCloseBlocked={isCloseBlocked} labelledBy="bulk-delete-title"
      rootClassName="z-50" backdropClassName="bg-slate-900/40"
      positionClassName="relative flex min-h-full items-center justify-center p-4"
      panelClassName="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-3xl bg-white p-6 shadow-2xl">
      <h2 id="bulk-delete-title" className="text-xl font-bold text-slate-900">{copy.bulk.title.replace("{count}", targets.length)}</h2>
      {results ? (
        <>
          <p role="status" className="mt-3 text-sm text-slate-700">{copy.bulk.summary.replace("{deleted}", completedRef.current).replace("{total}", targets.length)}</p>
          <p className="mt-2 text-sm text-slate-600">{copy.bulk.resultHelp}</p>
          <ul className="mt-4 max-h-64 space-y-3 overflow-y-auto text-sm">
            {results.map((item) => <li key={item.id} className="border-b border-slate-100 pb-3">
              <span className="block break-all font-semibold text-slate-900">{item.email}</span>
              <span className={item.outcome === "deleted" ? "text-emerald-700" : "text-amber-800"}>
                {copy.bulk.outcomes[item.outcome]}
                {item.code && copy.errors[item.code] ? ` · ${copy.errors[item.code]}` : ""}
              </span>
            </li>)}
          </ul>
          <button ref={resultsCloseRef} type="button" onClick={close} className="mt-5 rounded-xl border px-4 py-3 text-sm font-bold">{copy.bulk.closeResults}</button>
        </>
      ) : (
        <form onSubmit={submit}>
          <p className="mt-3 text-sm text-slate-600">{copy.bulk.body}</p>
          <ul className="mt-4 max-h-48 space-y-2 overflow-y-auto rounded-xl border border-slate-200 p-3 text-sm font-semibold text-slate-900">
            {targets.map((target) => <li key={target.id} className="break-all">{target.email}</li>)}
          </ul>
          <label htmlFor="bulk-delete-confirmation" className="mt-5 block text-sm text-slate-700">{copy.bulk.confirmLabel.replace("{phrase}", phrase)}</label>
          <input id="bulk-delete-confirmation" autoFocus autoComplete="off" required disabled={busy}
            value={confirmation} onChange={(event) => setConfirmation(event.target.value)}
            className="mt-2 w-full rounded-xl border border-slate-300 p-3 text-sm" />
          <label className="mt-4 flex items-start gap-3 text-sm text-slate-600">
            <input type="checkbox" required checked={acknowledged} disabled={busy} onChange={(event) => setAcknowledged(event.target.checked)} className="mt-1" />
            {copy.bulk.acknowledge}
          </label>
          {busy && <p role="status" aria-live="polite" className="mt-3 text-sm text-slate-700">{copy.bulk.progress.replace("{done}", progress).replace("{total}", targets.length)}</p>}
          {error && <p role="alert" className="mt-3 text-sm text-rose-700">{copy.bulk.resultHelp}</p>}
          <div className="mt-6 flex justify-end gap-3">
            <button type="button" disabled={busy} onClick={close} className="rounded-xl border px-4 py-3 text-sm font-bold disabled:opacity-40">{copy.cancel}</button>
            <button type="submit" disabled={busy || error || !acknowledged || confirmation.trim() !== phrase}
              className="rounded-xl bg-rose-700 px-4 py-3 text-sm font-bold text-white disabled:opacity-40">
              {busy ? copy.saving : copy.bulk.remove.replace("{count}", targets.length)}
            </button>
          </div>
        </form>
      )}
    </OverlayShell>
  );
}
