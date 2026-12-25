"use client";
import { useEffect, useRef, useState } from "react";
import { Info } from "lucide-react";
import { fetchAuth } from "@/lib/api/auth";
import { formatCurrency, formatDateTime } from "@/lib/i18n";
import { canShowBrokerResult } from "@/lib/brokerAccountPerformance.mjs";
import copies from "@/lib/brokerAccountPerformanceCopy.json";

export default function BrokerAccountResult({ ownerId, locale }) {
  const [snapshot, setSnapshot] = useState(null);
  const identity = useRef(null);
  if (identity.current?.owner !== ownerId) identity.current = { owner: ownerId };
  const token = identity.current;
  useEffect(() => {
    if (!ownerId) return;
    let retired = false, timer;
    const controller = new AbortController();
    const current = () => !retired && identity.current === token;
    async function poll() {
      try {
        if (document.visibilityState === "hidden") return;
        let response = await fetchAuth("/api/portfolio/account-performance", {forceFresh:true, signal:controller.signal});
        if (!current()) return;
        let data = await response.json();
        if (data.sync_required) {
          response = await fetchAuth("/api/portfolio/account-performance/sync", {method:"POST", signal:controller.signal});
          if (!current()) return;
          data = await response.json();
        }
        if (current()) setSnapshot({token, data});
      } catch { if (current()) setSnapshot({token, data:null, error:true}); }
      finally { if (current()) timer = setTimeout(poll, 30000); }
    }
    void poll();
    return () => { retired = true; clearTimeout(timer); controller.abort(); };
  }, [ownerId, token]);
  const data = snapshot?.token === token ? snapshot.data : null;
  const copy = copies[locale?.slice(0,2)] || copies.en;
  const known = value => typeof value === "number" && Number.isFinite(value);
  const verified = canShowBrokerResult(data);
  const money = value => known(value) ? formatCurrency(value, locale, "EUR", {maximumFractionDigits:2}) : "—";
  const date = value => value ? formatDateTime(new Date(value), locale, {dateStyle:"short",timeStyle:"short"}) : "—";
  const status = snapshot?.token === token && snapshot.error ? copy.reasons.history_unavailable : !data || data.sync_required ? copy.syncing : copy.reasons[data.reason] || (data.status === "stale" ? copy.stale : copy.unknown);
  return <div className="min-w-0">
    <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">{copy.result}
      <details className="relative"><summary aria-label={copy.details} className="list-none cursor-pointer p-1"><Info size={15}/></summary>
        <div className="fixed inset-x-4 bottom-24 z-50 mt-2 rounded-xl sm:absolute sm:inset-x-auto sm:bottom-auto sm:right-0 sm:w-72 border border-slate-200 bg-white p-4 shadow-lg dark:border-slate-700 dark:bg-slate-900">
          <h3 className="font-semibold text-slate-900 dark:text-slate-100">{copy.title}</h3>
          <dl className="mt-3 space-y-2">{[[copy.since,date(data?.start_at)],[copy.through,date(data?.end_at)],
            [copy.opening,money(data?.opening_equity_eur)],[copy.closing,money(data?.closing_equity_eur)],
            [copy.deposits,money(data?.deposits_eur)],[copy.withdrawals,money(data?.withdrawals_eur)],
            ...(data?.fees_complete?(Object.keys(data.fees_by_currency||{}).length?[]:[[copy.fees,money(0)]]):[[copy.fees,"—"]]),
            ...Object.entries(data?.fees_by_currency || {}).map(([currency,value])=>[`${copy.fees} ${currency}`,String(value)])].map(([label,value])=><div key={label} className="flex justify-between gap-3"><dt>{label}</dt><dd className="text-right">{value}</dd></div>)}</dl>
          {!verified ? <p className="mt-3">{status}</p> : null}
        </div>
      </details>
    </div>
    <div className="mt-1 text-xl font-bold tabular-nums sm:text-2xl">{money(verified ? data.result_eur : null)}</div>
    <div className="mt-1 text-xs text-slate-500">{verified ? `${copy.since} ${formatDateTime(new Date(data.start_at), locale, {dateStyle:"medium"})}` : status}</div>
    {verified && data.status === "stale" ? <div className="text-xs text-slate-500">{copy.through} {date(data.end_at)}</div> : null}
  </div>;
}
