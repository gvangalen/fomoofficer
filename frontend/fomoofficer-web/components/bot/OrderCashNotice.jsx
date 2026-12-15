"use client";
import { formatNumber, formatDateTime } from "@/lib/i18n";
import { PORTFOLIO_TIME_OPTIONS } from "@/lib/portfolioDateTime.mjs";

export default function OrderCashNotice({ context, copy, locale }) {
  if (!context) return null;
  if (context.status !== "available") return <p role="status" className="rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">{copy.unavailable}</p>;
  const pct = (value) => `${formatNumber(value, locale, { maximumFractionDigits: 2 })}%`;
  const warning = context.below_target || context.below_alert;
  const moment = context.as_of && new Date(context.as_of);
  return <section role={warning ? "alert" : "status"} className={`rounded-2xl border p-4 text-sm ${warning ? "border-amber-300 bg-amber-50 text-amber-950 dark:bg-amber-950/30 dark:text-amber-100" : "border-slate-200 bg-slate-50 text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"}`}>
    <h3 className="font-semibold">{warning ? copy.warning : copy.title}</h3>
    <p className="mt-2">{copy.projection.replace("{before}", pct(context.current_cash_pct)).replace("{after}", pct(context.projected_cash_pct))}</p>
    <p className="mt-1">{context.target_cash_pct === null ? copy.noTarget : copy.target.replace("{target}", pct(context.target_cash_pct))}</p>
    {context.alert_below_pct !== null && <p className="mt-1">{copy.floor.replace("{floor}", pct(context.alert_below_pct))}</p>}
    {warning && <p className="mt-2 font-semibold">{copy.confirmQuestion}</p>}
    <p className="mt-2 text-xs">{context.fees_included ? copy.feesIncluded : copy.feesExcluded}</p>
    {moment && !Number.isNaN(moment.getTime()) && <p className="mt-1 text-xs">{copy.asOf}: {formatDateTime(moment, locale, PORTFOLIO_TIME_OPTIONS)}</p>}
  </section>;
}
