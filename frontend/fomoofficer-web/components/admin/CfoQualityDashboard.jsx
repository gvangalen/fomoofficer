"use client";

import Link from "next/link";
import { useAuth } from "@/components/auth/AuthProvider";
import { rememberSelfAssessmentRun, clearSelfAssessmentHandoff } from "@/lib/cfoSelfAssessmentPresentation.mjs";
import { adminRoutes } from "@/lib/adminRoutes.mjs";
import React, { useEffect, useMemo, useState } from "react";
import { Activity, CheckCircle2, ChevronDown, ChevronUp, RefreshCw, ShieldCheck } from "lucide-react";
import { useTranslation } from "@/app/providers/I18nProvider";
import { fetchCfoQualityCase, fetchCfoQualityCases, fetchCfoQualityOverview } from "@/lib/api/cfoQuality";
import { CFO_QUALITY_DATASETS, CFO_QUALITY_METHODS, qualityCaseRef, qualityCount, qualityPercent, qualityQuery, qualityStatus, qualityVersion } from "@/lib/cfoQualityPresentation.mjs";

const STAGES = ["understanding", "sources", "coaching", "presentation"];
const LIMIT = 25;
const panelClass = "min-w-0 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6";
const inputClass = "w-full min-w-0 rounded-lg border border-slate-200 bg-white px-3 py-2.5 text-sm text-slate-900 focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100";
const buttonClass = "inline-flex items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-slate-700 hover:border-blue-400 hover:text-blue-700 disabled:cursor-not-allowed disabled:opacity-40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-600";

function number(value, locale) {
  const n = qualityCount(value);
  return n === null ? "—" : new Intl.NumberFormat(locale).format(n);
}

function rate(numerator, denominator, locale, missing) {
  return qualityPercent(numerator, denominator, locale) ?? missing;
}

function date(value, locale, dayOnly = false) {
  if (typeof value !== "string") return null;
  if (dayOnly && /^\d{4}-\d{2}-\d{2}$/.test(value)) value += "T00:00:00Z";
  if (!/(Z|[+-]\d{2}:\d{2})$/.test(value) || !Number.isFinite(Date.parse(value))) return null;
  return new Intl.DateTimeFormat(locale, { dateStyle: "medium", ...(dayOnly ? {} : { timeStyle: "short" }), timeZone: "UTC" }).format(new Date(value));
}

function Counts({ numerator, denominator, locale }) {
  return <span className="font-mono text-xs tabular-nums text-slate-500">{number(numerator, locale)} / {number(denominator, locale)}</span>;
}

function Status({ value, copy }) {
  const status = qualityStatus(value);
  const colors = {
    PASS: "border-emerald-200 bg-emerald-50 text-emerald-800",
    FAIL: "border-rose-200 bg-rose-50 text-rose-800",
    UNKNOWN: "border-slate-200 bg-slate-100 text-slate-600",
    NOT_APPLICABLE: "border-slate-200 bg-white text-slate-500",
  };
  return <span className={`inline-flex rounded-full border px-2.5 py-1 text-xs font-medium ${colors[status]}`}>{copy.statuses[status]}</span>;
}

function Metric({ label, value, children, highlight = false }) {
  return <div className={`min-w-0 rounded-xl border p-4 ${highlight ? "border-blue-200 bg-blue-50" : "border-slate-200 bg-white"}`}>
    <p className="text-sm font-medium text-slate-600">{label}</p>
    <p className="mt-2 break-words text-2xl font-bold tracking-tight text-slate-950">{value}</p>
    {children && <div className="mt-2 text-xs text-slate-500">{children}</div>}
  </div>;
}

function Empty({ children }) {
  return <p className="rounded-xl bg-slate-50 px-4 py-6 text-sm text-slate-600">{children}</p>;
}

function RequestError({ copy, onRetry, denied = false }) {
  return <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4">
    <p className="text-sm text-rose-800">{denied ? copy.forbidden : copy.loadError}</p>
    <button type="button" className={buttonClass} onClick={onRetry}>{copy.retry}</button>
  </div>;
}

export default function CfoQualityDashboard({ initialFilters, onFilterChange } = {}) {
  const { t, locale } = useTranslation();
  const copy = t.adminCfoQuality;
  const { user } = useAuth();
  const [filters, setFilters] = useState(initialFilters ?? { days: 30, release: "", dataset: "runtime_technical", method: "all" });
  const [offset, setOffset] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [overview, setOverview] = useState(null);
  const [cases, setCases] = useState(null);
  const [selectedCase, setSelectedCase] = useState(null);
  const [detail, setDetail] = useState(null);
  const filterKey = qualityQuery(filters);
  const casesKey = `${filterKey}:${offset}`;
  const currentOverview = overview?.key === filterKey ? overview : null;
  const currentCases = cases?.key === casesKey ? cases : null;
  const data = currentOverview?.data;

  useEffect(() => {
    const controller = new AbortController(); let active = true;
    setOverview({ key: qualityQuery(filters), loading: true });
    fetchCfoQualityOverview(filters, { signal: controller.signal }).then(
      (data) => { if (active) setOverview({ key: qualityQuery(filters), data, loading: false }); },
      (error) => { if (active) setOverview({ key: qualityQuery(filters), loading: false, error: true, denied: error?.status === 401 || error?.status === 403 }); },
    );
    return () => { active = false; controller.abort(); };
  }, [filters, refresh]);

  useEffect(() => {
    const controller = new AbortController(); let active = true;
    const key = `${qualityQuery(filters)}:${offset}`;
    setCases({ key, loading: true });
    fetchCfoQualityCases({ ...filters, offset, limit: LIMIT }, { signal: controller.signal }).then(
      (data) => { if (active) setCases({ key, loading: false, data }); },
      () => { if (active) setCases({ key, loading: false, error: true }); },
    );
    return () => { active = false; controller.abort(); };
  }, [filters, offset, refresh]);

  useEffect(() => {
    if (!selectedCase) { setDetail(null); return; }
    const controller = new AbortController(); let active = true;
    setDetail({ caseId: selectedCase, loading: true });
    fetchCfoQualityCase(selectedCase, { signal: controller.signal }).then(
      (data) => { if (active) setDetail({ caseId: selectedCase, data, loading: false }); },
      () => { if (active) setDetail({ caseId: selectedCase, error: true, loading: false }); },
    );
    return () => { active = false; controller.abort(); };
  }, [selectedCase]);

  const stages = useMemo(() => STAGES.map((stage) => data?.reviews?.steps?.find((row) => row.stage === stage) || { stage }), [data]);
  function updateFilter(field, value) {
    setSelectedCase(null); setDetail(null); setOffset(0);
    const next = { ...filters, [field]: value, ...(field === "dataset" && value === "runtime_technical" ? { method: "all" } : {}) };
    setFilters(next);
    onFilterChange?.(next);
  }
  function reload() { setSelectedCase(null); setDetail(null); setRefresh((v) => v + 1); }

  const reviews = data?.reviews;
  const technical = data?.technical;
  const technicalAvailable = filters.dataset === "runtime_technical" && data?.availability?.technical === "available";
  const reviewsAvailable = data?.availability?.reviews === "available";
  const hasReviews = reviewsAvailable && qualityCount(reviews?.selected_questions) > 0;
  const items = Array.isArray(currentCases?.data?.items) ? currentCases.data.items : [];
  const total = qualityCount(currentCases?.data?.total);
  const currentDetail = detail?.caseId === selectedCase ? detail : null;
  useEffect(() => {
    if (selectedCase) document.getElementById("quality-case-detail")?.focus();
  }, [selectedCase]);
  const releaseOptions = [...new Set([filters.release, ...(data?.options?.releases || [])])].filter((value) => qualityVersion(value));

  return <section className="mx-auto min-h-[65vh] max-w-[1700px] px-4 py-6 sm:px-8 sm:py-8" aria-labelledby="cfo-quality-title">
    <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
      <div className="min-w-0">
        <div className="flex items-center gap-3"><span className="rounded-xl bg-blue-50 p-2.5 text-blue-700"><ShieldCheck size={23} aria-hidden="true" /></span><h1 id="cfo-quality-title" className="text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">{copy.title}</h1></div>
        <p className="mt-3 text-sm text-slate-500">{copy.subtitle}</p>
      </div>
      <Link href={adminRoutes.selfAssessment} prefetch={false} onClick={clearSelfAssessmentHandoff} className={buttonClass}>{t.adminSelfAssessment.title}</Link>
      <button type="button" onClick={reload} className={buttonClass}><RefreshCw size={15} aria-hidden="true" />{copy.refresh}</button>
    </div>

    <div className={`${panelClass} mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4`}>
      <label className="min-w-0 text-sm font-medium text-slate-600">{copy.period}<select className={`${inputClass} mt-2`} value={filters.days} onChange={(event) => updateFilter("days", Number(event.target.value))}>{[7, 30, 90].map((days) => <option key={days} value={days}>{copy.days[days]}</option>)}</select></label>
      <label className="min-w-0 text-sm font-medium text-slate-600">{copy.dataset}<select className={`${inputClass} mt-2`} value={filters.dataset} onChange={(event) => updateFilter("dataset", event.target.value)}>{CFO_QUALITY_DATASETS.map((value) => <option key={value} value={value}>{copy.datasets[value]}</option>)}</select></label>
      <label className="min-w-0 text-sm font-medium text-slate-600">{copy.release}<select className={`${inputClass} mt-2`} value={filters.release} onChange={(event) => updateFilter("release", event.target.value)}><option value="">{copy.allReleases}</option>{releaseOptions.map((value) => <option key={value} value={value}>{qualityVersion(value)}</option>)}</select></label>
      <label className="min-w-0 text-sm font-medium text-slate-600">{copy.method}<select className={`${inputClass} mt-2`} value={filters.method} disabled={filters.dataset === "runtime_technical"} onChange={(event) => updateFilter("method", event.target.value)}>{CFO_QUALITY_METHODS.map((value) => <option key={value} value={value}>{copy.methods[value]}</option>)}</select></label>
      <p className="text-sm leading-6 text-slate-500 sm:col-span-2 xl:col-span-4">{filters.dataset === "qa" ? copy.qaScope : filters.dataset === "synthetic" ? copy.syntheticScope : copy.runtimeScope}</p>
    </div>

    {!currentOverview || currentOverview.loading ? <p role="status" className="py-10 text-center text-sm text-slate-500">{copy.loading}</p> : currentOverview.error ? <RequestError copy={copy} onRetry={reload} denied={currentOverview.denied} /> : <>
      <section className={`${panelClass} mb-6`} aria-labelledby="quality-technical-title">
        <h2 id="quality-technical-title" className="mb-4 flex items-center gap-2 text-lg font-bold text-slate-900"><Activity size={19} aria-hidden="true" />{copy.technical}</h2>
        {technicalAvailable ? <>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Metric label={copy.totalRuns} value={number(technical?.total_runs, locale)} />
            <Metric label={copy.metadataCoverage} value={rate(technical?.metadata_present, technical?.total_runs, locale, copy.unknown)}><Counts numerator={technical?.metadata_present} denominator={technical?.total_runs} locale={locale} /></Metric>
            <Metric label={copy.terminalRuns} value={number(technical?.terminal_runs, locale)}><span>{copy.inProgressRuns}: {number(technical?.in_progress_runs, locale)}</span></Metric>
            <Metric label={copy.failedRuns} value={number(technical?.failed_runs, locale)} />
          </div>
          {qualityCount(technical?.total_runs) === 0 && <p className="mt-4 text-sm text-slate-500">{copy.noRuns}</p>}
          {technical?.signals && technical.terminal_runs > 0 && <>
            <p className="mt-4 text-sm text-slate-600">{copy.turnSignals?.count} <Counts numerator={technical.observed_turns} denominator={technical.terminal_runs} locale={locale} /></p>
            <TurnSignals copy={copy} data={technical.signals} locale={locale} summary />
          </>}
          {Number.isFinite(technical?.average_latency_ms) && technical.average_latency_ms >= 0 && <p className="mt-4 text-sm text-slate-500">{copy.latency}: {new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(technical.average_latency_ms)} ms</p>}
        </> : <Empty>{copy.technicalUnavailable}</Empty>}
      </section>

      <section className={`${panelClass} mb-6`} aria-labelledby="quality-review-title">
        <h2 id="quality-review-title" className="mb-4 flex items-center gap-2 text-lg font-bold text-slate-900"><CheckCircle2 size={19} aria-hidden="true" />{copy.assessments}</h2>
        {!reviewsAvailable ? <Empty>{copy.qualityUnavailable}</Empty> : <>
          <div className="mb-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <Metric label={copy.selectedQuestions} value={number(reviews?.selected_questions, locale)} />
            <Metric label={copy.assessmentCoverage} value={rate(reviews?.fully_assessed_questions, reviews?.selected_questions, locale, copy.unassessed)}><Counts numerator={reviews?.fully_assessed_questions} denominator={reviews?.selected_questions} locale={locale} /></Metric>
            <Metric label={copy.allFour} value={rate(reviews?.all_four_pass_questions, reviews?.fully_assessed_questions, locale, copy.unassessed)} highlight><Counts numerator={reviews?.all_four_pass_questions} denominator={reviews?.fully_assessed_questions} locale={locale} /><p className="mt-1">{copy.allFourDenominator}</p></Metric>
            <Metric label={copy.confirmedSuccess} value={rate(reviews?.all_four_pass_questions, reviews?.selected_questions, locale, copy.unassessed)}><Counts numerator={reviews?.all_four_pass_questions} denominator={reviews?.selected_questions} locale={locale} /></Metric>
          </div>
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">{stages.map((stage) => <article key={stage.stage} className="rounded-xl border border-slate-200 p-4">
            <h3 className="text-sm font-semibold text-slate-700">{copy.stages[stage.stage]}</h3>
            <p className="mt-3 text-2xl font-bold text-slate-950">{rate(stage.PASS, stage.assessed, locale, copy.unassessed)}</p>
            <p className="mt-1"><Counts numerator={stage.PASS} denominator={stage.assessed} locale={locale} /></p>
            <dl className="mt-4 space-y-1.5 text-xs">{[["PASS", copy.passed], ["FAIL", copy.failed], ["UNKNOWN", copy.unknownCount], ["NOT_APPLICABLE", copy.notApplicableCount]].map(([key, label]) => <div key={key} className="flex justify-between gap-3"><dt className="text-slate-500">{label}</dt><dd className="font-mono text-slate-700">{number(stage[key], locale)}</dd></div>)}</dl>
          </article>)}</div>
          {!hasReviews && <div className="mt-4"><Empty>{copy.noReviews}<span className="mt-1 block">{copy.noReviewsHint}</span></Empty></div>}
        </>}
      </section>

      <div className="mb-6 grid gap-6 xl:grid-cols-2">
        <section className={panelClass} aria-labelledby="quality-evidence-title"><h2 id="quality-evidence-title" className="mb-4 text-lg font-bold text-slate-900">{copy.evidence}</h2><dl className="space-y-3">{[["publication_parity", copy.publicationParity], ["client_receipt", copy.clientReceipt], ["ui_observation", copy.uiObservation]].map(([key, label]) => <div key={key} className="flex flex-wrap items-center justify-between gap-2"><dt className="text-sm text-slate-600">{label}</dt><dd><Status value={technical?.[key]} copy={copy} /></dd></div>)}</dl><p className="mt-4 text-xs leading-5 text-slate-500">{copy.evidenceHint}</p></section>
        <section className={panelClass} aria-labelledby="quality-failure-title"><h2 id="quality-failure-title" className="mb-1 text-lg font-bold text-slate-900">{copy.firstFailures}</h2><p className="mb-4 text-xs text-slate-500">{copy.firstFailureHint}</p>{Array.isArray(reviews?.first_observed_failures) && reviews.first_observed_failures.length ? <ul className="space-y-3">{reviews.first_observed_failures.filter((row) => STAGES.includes(row.stage)).map((row) => <li key={row.stage} className="flex justify-between gap-3 text-sm"><span className="text-slate-600">{copy.stages[row.stage]}</span><span className="font-mono font-semibold text-rose-700">{number(row.count, locale)}</span></li>)}</ul> : <Empty>{copy.noFailures}</Empty>}</section>
      </div>

      <div className="mb-6 grid gap-6 xl:grid-cols-2">
        <section className={panelClass} aria-labelledby="quality-trend-title"><h2 id="quality-trend-title" className="mb-4 text-lg font-bold text-slate-900">{copy.trends}</h2><ReviewRows rows={data?.trends} kind="week" copy={copy} locale={locale} runtimeTechnical={filters.dataset === "runtime_technical"} /></section>
        <section className={panelClass} aria-labelledby="quality-release-title"><h2 id="quality-release-title" className="mb-1 text-lg font-bold text-slate-900">{copy.releaseComparison}</h2><p className="mb-4 text-xs leading-5 text-slate-500">{data?.comparison?.status === "DESCRIPTIVE_ONLY" ? copy.descriptiveComparison : copy.notComparable}</p><ReviewRows rows={data?.releases} kind="release" copy={copy} locale={locale} runtimeTechnical={filters.dataset === "runtime_technical"} /></section>
      </div>
    </>}

    {!currentOverview?.denied && <section className={panelClass} aria-labelledby="quality-cases-title">
      <h2 id="quality-cases-title" className="mb-4 text-lg font-bold text-slate-900">{copy.cases}</h2>
      {!currentCases || currentCases.loading ? <p role="status" className="py-6 text-sm text-slate-500">{copy.loading}</p> : currentCases.error ? <RequestError copy={copy} onRetry={reload} /> : !items.length ? <Empty>{copy.noCases}</Empty> : <>
        <div className="relative max-w-full overflow-x-auto"><table className="w-full text-left text-sm" data-quality-cases=""><thead className="border-b border-slate-200 text-xs text-slate-500"><tr><th className="py-3 pr-4 font-medium">{copy.case}</th><th className="py-3 pr-4 font-medium">{copy.date}</th><th className="py-3 pr-4 font-medium">{copy.release}</th><th className="py-3 pr-4 font-medium">{copy.outcome}</th><th className="py-3 pr-4 font-medium">{copy.assessments}</th><th className="py-3 font-medium"><span className="sr-only">{copy.details}</span></th></tr></thead><tbody className="divide-y divide-slate-100">{items.filter((row) => qualityCaseRef(row.case_id)).map((row) => <tr key={row.case_id}>
          <th scope="row" className="max-w-[200px] py-4 pr-4 text-xs font-medium text-slate-700"><span className="block break-all">{row.case_id}</span><span className="mt-1 block text-slate-400">{copy.datasets[row.dataset] || copy.unknown}</span></th>
          <td data-field={copy.date} className="whitespace-nowrap py-4 pr-4 text-xs text-slate-500">{date(row.observed_at, locale, row.observed_precision === "day") || copy.unknown}{row.observed_precision === "day" && <span className="mt-1 block text-slate-400">{copy.dateOnly}</span>}</td>
          <td data-field={copy.release} className="py-4 pr-4 font-mono text-xs text-slate-600">{qualityVersion(row.release_sha) || copy.unknown}</td>
          <td data-field={copy.outcome} className="py-4 pr-4"><Status value={row.outcome} copy={copy} /></td>
          <td data-field={copy.assessments} className="py-4 pr-4"><div className="flex gap-1.5">{STAGES.map((stage) => <span key={stage} title={`${copy.stages[stage]}: ${copy.statuses[qualityStatus(row.steps?.find((item) => item.stage === stage)?.status)]}`} className={`inline-flex h-6 w-6 items-center justify-center rounded-full text-xs font-semibold ${row.steps?.find((item) => item.stage === stage)?.status === "PASS" ? "bg-emerald-50 text-emerald-800" : row.steps?.find((item) => item.stage === stage)?.status === "FAIL" ? "bg-rose-50 text-rose-800" : "bg-slate-100 text-slate-500"}`}><span aria-hidden="true">{STAGES.indexOf(stage) + 1}</span><span className="sr-only">{copy.stages[stage]}: {copy.statuses[qualityStatus(row.steps?.find((item) => item.stage === stage)?.status)]}</span></span>)}</div></td>
          <td className="py-4"><button type="button" className={buttonClass} aria-expanded={selectedCase === row.case_id} aria-controls="quality-case-detail" onClick={() => setSelectedCase((current) => current === row.case_id ? null : row.case_id)}>{selectedCase === row.case_id ? copy.close : copy.details}{selectedCase === row.case_id ? <ChevronUp size={14} aria-hidden="true" /> : <ChevronDown size={14} aria-hidden="true" />}</button></td>
        </tr>)}</tbody></table></div>
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4"><p className="text-xs text-slate-500">{copy.page} {number(Math.floor(offset / LIMIT) + 1, locale)} · {number(total, locale)} {copy.results}</p><div className="flex gap-2"><button type="button" className={buttonClass} disabled={offset === 0} onClick={() => { setSelectedCase(null); setOffset((n) => Math.max(0, n - LIMIT)); }}>{copy.previous}</button><button type="button" className={buttonClass} disabled={total === null || offset + LIMIT >= total || offset + LIMIT > 10000} onClick={() => { setSelectedCase(null); setOffset((n) => n + LIMIT); }}>{copy.next}</button></div></div>
      </>}
      {selectedCase && <div id="quality-case-detail" tabIndex={-1} className="mt-5 rounded-xl border border-blue-100 bg-blue-50/40 p-4 sm:p-5">{!currentDetail || currentDetail.loading ? <p role="status" className="text-sm text-slate-500">{copy.loading}</p> : currentDetail.error ? <p role="alert" className="text-sm text-rose-700">{copy.caseError}</p> : <CaseDetail value={currentDetail.data} copy={copy} locale={locale} ownerId={user?.id} selfCopy={t.adminSelfAssessment} />}</div>}
      <p className="mt-5 text-xs leading-5 text-slate-500">{copy.noPrivateContent}</p>
    </section>}
  </section>;
}

function ReviewRows({ rows, kind, copy, locale, runtimeTechnical }) {
  if (!Array.isArray(rows) || rows.length === 0) return <Empty>{kind === "week" ? copy.noTrend : copy.noReleaseData}</Empty>;
  return <div className="relative max-h-96 max-w-full overflow-auto"><table className="w-full text-left text-xs"><thead className="sticky top-0 bg-white text-slate-500"><tr><th className="py-3 pr-4 font-medium">{kind === "week" ? copy.periodUtc : copy.release}</th><th className="py-3 pr-4 font-medium">{copy.questions}</th><th className="py-3 pr-4 font-medium">{copy.quality}</th><th className="py-3 font-medium">{copy.coverage}</th></tr></thead><tbody className="divide-y divide-slate-100">{rows.map((row, index) => <tr key={kind === "week" ? row.period || index : row.release_sha || index}><th scope="row" className="whitespace-nowrap py-3 pr-4 font-medium text-slate-700">{kind === "week" ? date(row.period, locale, true) || copy.unknown : qualityVersion(row.release_sha) || copy.unknown}</th><td className="py-3 pr-4 text-slate-600">{number(runtimeTechnical ? row.technical_runs : row.reviews?.selected_questions, locale)}<span className="mt-1 block text-slate-400">{number(row.reviews?.reviewed_questions, locale)} {copy.assessed}</span></td><td className="py-3 pr-4 font-semibold text-slate-700">{rate(row.reviews?.all_four_pass_questions, row.reviews?.fully_assessed_questions, locale, "—")}<span className="mt-1 block font-normal"><Counts numerator={row.reviews?.all_four_pass_questions} denominator={row.reviews?.fully_assessed_questions} locale={locale} /></span></td><td className="py-3 text-slate-600">{rate(row.reviews?.fully_assessed_questions, row.reviews?.selected_questions, locale, "—")}</td></tr>)}</tbody></table></div>;
}

function TurnSignals({ copy, data, locale, summary = false }) {
  const labels = copy.turnSignals;
  if (!labels || !data) return null;
  const fields = ["sources","handoff","publication","client","clock","booking_time","execution","continuity"];
  const label = (key) => Object.hasOwn(labels, key) ? labels[key] : copy.unknown;
  return <section className="mt-5 border-t border-slate-200 pt-4">
    <h3 className="font-semibold text-slate-900">{labels.title}</h3>
    <p className="mt-1 text-sm leading-6 text-slate-600">{labels.hint}</p>
    <dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
      {fields.map((field) => <div key={field} className="rounded-lg bg-slate-50 p-3">
        <dt className="mb-1 font-semibold text-slate-800">{labels[field]}</dt>
        <dd className="text-slate-600">{summary
          ? Object.entries(data[field] || {}).filter(([, n]) => n > 0).map(([state, n]) =>
            <div key={state} className="flex justify-between gap-2"><span>{label(state)}</span><strong>{number(n, locale)}</strong></div>)
          : label(data[field])}</dd>
      </div>)}
    </dl>
    {!summary && Object.keys(data.reads || {}).length > 0 && <div className="mt-3">
      <h4 className="text-sm font-semibold text-slate-800">{labels.reads}</h4>
      <ul className="mt-1 grid gap-2 text-sm sm:grid-cols-2">{Object.entries(data.reads).map(([route, state]) =>
        <li key={route} className="break-all"><code>{route}</code> · {label(state)}</li>)}</ul>
    </div>}
  </section>;
}

function CaseDetail({ value, copy, locale, ownerId, selfCopy }) {
  if (!value || !qualityCaseRef(value.case_id)) return <p className="text-sm text-slate-500">{copy.caseError}</p>;
  const technical = value.technical || {};
  const reasonLabel = (reason) => copy.reasons[reason] || copy.reasonUnknown;
  return <>
    <h3 className="break-all text-sm font-semibold text-slate-900">{value.case_id}</h3>
    {value.case_id.startsWith("qa:") && <p className="mt-3 text-sm text-slate-600">{selfCopy?.historicalMissing}</p>}
    {value.case_id.startsWith("run:") && <Link href={adminRoutes.selfAssessment} prefetch={false} className={buttonClass} onClick={(event) => { if (!event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) rememberSelfAssessmentRun(value.case_id, ownerId); }}>{selfCopy?.title}</Link>}
    <dl className="mt-4 grid gap-4 text-xs sm:grid-cols-2 lg:grid-cols-4">
      {[[copy.release, qualityVersion(value.release_sha) || copy.unknown], [copy.date, `${date(value.observed_at, locale, value.observed_precision === "day") || copy.unknown}${value.observed_precision === "day" ? ` · ${copy.dateOnly}` : ""}`], [copy.method, copy.methods[value.method] || copy.unknown], [copy.rubric, value.rubric_version === "four_stage.v1" ? value.rubric_version : copy.unknown]].map(([label, text]) => <div key={label}><dt className="text-slate-500">{label}</dt><dd className="mt-1 break-words font-medium text-slate-700">{text}</dd></div>)}
    </dl>
    <div className="mt-5 grid gap-3 md:grid-cols-2">{STAGES.map((stage) => { const item = value.steps?.find((row) => row.stage === stage); return <div key={stage} className="rounded-lg border border-slate-200 bg-white p-3"><div className="flex flex-wrap items-center justify-between gap-2"><h4 className="text-sm font-medium text-slate-700">{copy.stages[stage]}</h4><Status value={item?.status} copy={copy} /></div><p className="mt-2 text-xs text-slate-500">{reasonLabel(item?.reason_code)}</p></div>; })}</div>
    <p className="mt-4 text-xs text-slate-500">{copy.firstFailures}: <span className="font-semibold text-slate-700">{copy.stages[value.first_observed_failure] || (value.steps?.length === 4 && value.steps.every((item) => ["PASS", "NOT_APPLICABLE"].includes(item.status)) ? copy.noObservedFailure : copy.unknown)}</span></p>
    <dl className="mt-4 grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">{[[copy.technicalStatus, copy.technicalStatuses[technical.run_status] || copy.unknown], [copy.configuredModel, typeof technical.configured_model_id === "string" && /^[A-Za-z][A-Za-z0-9_.:-]{0,79}$/.test(technical.configured_model_id) ? technical.configured_model_id : copy.unknown], [copy.actualModel, copy.unknown], ...(!technical.signals?.v ? [[copy.publicationParity, copy.statuses[qualityStatus(technical.publication_parity)]], [copy.clientReceipt, copy.statuses[qualityStatus(technical.client_receipt)]]] : []), [copy.uiObservation, copy.statuses[qualityStatus(technical.ui_observation)]]].map(([label, text]) => <div key={label}><dt className="text-slate-500">{label}</dt><dd className="mt-1 font-medium text-slate-700">{text}</dd></div>)}</dl>
    {technical.signals?.v && <TurnSignals data={technical.signals} copy={copy} locale={locale} />}
    {value.provenance && <div className="mt-5 border-t border-slate-200 pt-4 text-xs"><p className="font-semibold text-slate-600">{copy.provenance}</p><p className="mt-2 break-all text-slate-500">{copy.reportDigest}: <span className="font-mono">{/^[a-f0-9]{64}$/.test(value.provenance.report_sha256 || "") ? value.provenance.report_sha256 : copy.unknown}</span></p><p className="mt-2 text-slate-500">{copy.evidenceCommit}: <span className="font-mono">{qualityVersion(value.provenance.evidence_commit_sha) || copy.unknown}</span></p></div>}
  </>;
}
