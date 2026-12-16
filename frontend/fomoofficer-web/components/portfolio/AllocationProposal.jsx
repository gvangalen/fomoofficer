"use client";

import { useEffect, useRef, useState } from "react";
import { fetchAllocationProposal, updateAssistantPreferences } from "@/lib/api/ai";
import Link from "next/link";
import { formatDateTime } from "@/lib/i18n";
import { PORTFOLIO_TIME_OPTIONS } from "@/lib/portfolioDateTime.mjs";

export default function AllocationProposal({ copy, locale, savedGoal, onSaved, editor = false, environment = "live" }) {
  const profileHref = `/profile?portfolio=${environment}#portfolio-preferences`;
  const request = useRef(null);
  const [result, setResult] = useState(null);
  const [draft, setDraft] = useState(() => {
    if (!editor || !savedGoal) return null;
    const match = savedGoal.match(/^(?:Gewenste verdeling|Desired allocation|Gewünschte Verteilung): (\d+)% (?:cash|Geldbestand), (\d+)% (?:aandelen\/ETF’s|stocks\/ETFs|Aktien\/ETFs), (\d+)% (?:crypto|Krypto)\.$/);
    return match ? { cash: Number(match[1]), stocks: Number(match[2]), crypto: Number(match[3]) } : null;
  });
  const [error, setError] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [revision, setRevision] = useState(0);
  useEffect(() => {
    if (savedGoal && revision === 0) return;
    let active = true;
    setError(false);
    setResult(null);
    setDraft(null);
    setSaved(false);
    request.current ||= fetchAllocationProposal(locale, environment);
    request.current.then((response) => {
      if (!active) return;
      if (response.status === "ready" && response.proposal?.environment !== environment) {
        setError(true);
        return;
      }
      setResult(response);
      if (response.status === "ready") setDraft(response.proposal);
    }).catch(() => { if (active) setError(true); });
    return () => { active = false; };
  }, [locale, revision, environment]);
  const sourceTime = result?.portfolio_snapshot?.available && result.portfolio_snapshot.as_of
    && Number.isFinite(new Date(result.portfolio_snapshot.as_of).getTime())
    ? formatDateTime(new Date(result.portfolio_snapshot.as_of), locale, PORTFOLIO_TIME_OPTIONS) : null;
  const label = (key) => key === "crypto" && result?.crypto_asset === "BTC" ? copy.bitcoin : copy[key];
  const total = draft ? ["cash", "stocks", "crypto"].reduce((sum, key) => sum + Number(draft[key]), 0) : 0;
  const valid = draft && total === 100 && ["cash", "stocks", "crypto"].every((key) => draft[key] !== "" && Number.isInteger(Number(draft[key])) && Number(draft[key]) >= 0 && Number(draft[key]) <= 100);
  const confirm = async (event) => {
    event.preventDefault();
    if (!valid || saving) return;
    setSaving(true);
    setError(false);
    try {
      const goal = copy.confirmedGoal.replace("{cash}", String(draft.cash)).replace("{stocks}", String(draft.stocks)).replace("{crypto}", String(draft.crypto));
      await updateAssistantPreferences({ portfolio_goal: goal });
      setSaved(true);
      onSaved(goal);
    } catch { setError(true); }
    finally { setSaving(false); }
  };
  if (!editor && savedGoal) return <Link href={profileHref} className="mt-3 inline-block text-sm font-semibold text-blue-600 hover:underline">{copy.adjust}</Link>;
  return <section className="mt-4 rounded-xl border border-blue-100 bg-blue-50/50 p-4 dark:border-blue-900 dark:bg-blue-950/20">
    <h3 className="text-sm font-semibold">{copy.title}</h3>
    <p className="mt-1 text-xs text-slate-500">{copy.forEnvironment.replace("{environment}", environment === "live" ? "Live" : "Paper")}</p>
    {editor && <p className="mt-1 text-xs text-slate-500">{copy.scope}</p>}
    {(!savedGoal || revision > 0) && !result && !error && <p role="status" className="mt-3 text-sm">{copy.loading}</p>}
    {result?.status === "needs_profile" && <p className="mt-3 text-sm">{copy.needsProfile} <Link href={profileHref} className="font-semibold text-blue-600">{copy.openProfile}</Link></p>}
    {result?.status === "unsupported_focus" && <p className="mt-3 text-sm">{copy.unsupportedFocus} <Link href={profileHref} className="font-semibold text-blue-600">{copy.openProfile}</Link></p>}
    {draft && <form onSubmit={confirm} className="mt-3 space-y-3">
      {editor && result?.proposal && <>
        {sourceTime && <p className="text-xs text-slate-500">{copy.snapshot.replace("{environment}", result.portfolio_snapshot.environment === "live" ? "Live" : "Paper").replace("{time}", sourceTime)}</p>}
        <p className="text-sm text-slate-700 dark:text-slate-300">{result.proposal.explanation}</p>
        <p className="text-xs text-slate-500">{copy.assumptions}: {result.proposal.assumptions}</p>
        <p className="text-xs text-slate-500">{copy.sources.replace("{count}", String(result.setup_count))}</p>
      </>}
      {!editor && <>
        <p className="text-sm text-slate-600 dark:text-slate-300">{copy.summary}</p>
        <dl className="grid grid-cols-3 gap-3 py-2">
          {["cash", "stocks", "crypto"].map((key) => <div key={key}>
            <dt className="text-xs text-slate-500">{label(key)}</dt>
            <dd className="mt-1 text-2xl font-semibold tabular-nums text-slate-950 dark:text-white">{draft[key]}%</dd>
          </div>)}
        </dl>
      </>}
      {editor && <fieldset disabled={saving || saved} className="grid grid-cols-3 gap-3">
        {["cash", "stocks", "crypto"].map((key) => <label key={key} className="text-xs font-medium">{label(key)} (%)
          <input type="number" min="0" max="100" step="1" required value={draft[key]}
            onChange={(event) => setDraft((current) => ({ ...current, [key]: event.target.value }))}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white p-2 text-sm dark:border-slate-700 dark:bg-slate-950" />
        </label>)}
      </fieldset>}
      {!valid && <p role="status" className="text-xs text-amber-700">{copy.total.replace("{total}", String(total))}</p>}
      {editor && <p className="text-xs text-slate-500">{copy.confirmHelp}</p>}
      <button disabled={!valid || saving || saved} type="submit" className="rounded-lg bg-blue-600 px-3 py-2 text-sm font-semibold text-white disabled:opacity-50">{saved ? copy.saved : saving ? copy.saving : copy.confirm}</button>
      {!editor && <Link href={profileHref} className="ml-4 inline-block text-sm font-semibold text-blue-600 hover:underline">{copy.adjust}</Link>}
      {saved && <p role="status" className="text-xs text-emerald-700">{copy.saved}</p>}
    </form>}
    {error && <p role="alert" className="mt-3 text-sm text-red-600">{copy.error}</p>}
    {!saving && (editor ? (savedGoal || result || error) : error) && <button type="button" className="mt-3 text-xs font-semibold text-blue-600" onClick={() => { request.current = null; setRevision((value) => value + 1); }}>{copy.refresh}</button>}
  </section>;
}
