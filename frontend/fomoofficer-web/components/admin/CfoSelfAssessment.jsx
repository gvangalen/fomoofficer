"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { useAuth } from '@/components/auth/AuthProvider';
import { useTranslation } from '@/app/providers/I18nProvider';
import { adminRoutes } from '@/lib/adminRoutes.mjs';
import { emptySelfAssessment, selfAssessmentDraft, selfAssessmentDirty, selfAssessmentProgress, selfAssessmentSourceRunId, takeSelfAssessmentRun, SELF_ASSESSMENT_STAGES, SELF_ASSESSMENT_STATUSES } from '@/lib/cfoSelfAssessmentPresentation.mjs';
import { fetchOwnAssessmentCases, designateAssessmentCase, fetchOwnAssessmentCase, saveOwnAssessment, withdrawOwnAssessment } from '@/lib/api/cfoSelfAssessment';

const panel = 'min-w-0 rounded-2xl border border-slate-200 bg-white p-5 sm:p-6';
const button = 'rounded-lg border border-slate-300 px-4 py-2.5 text-sm font-semibold disabled:opacity-40 focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-600';
const input = 'mt-2 w-full min-w-0 rounded-lg border border-slate-300 bg-white p-3 text-sm text-slate-950 focus:outline-blue-600';

export default function CfoSelfAssessment() {
  const { t, locale } = useTranslation(); const c = t.adminSelfAssessment;
  const { user } = useAuth();
  const [items, setItems] = useState([]); const [total, setTotal] = useState(0); const [offset, setOffset] = useState(0);
  const [selected, setSelected] = useState(null); const [detail, setDetail] = useState(null);
  const [draft, setDraft] = useState(emptySelfAssessment); const [run, setRun] = useState('');
  const [expected, setExpected] = useState(''); const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false); const [loading, setLoading] = useState(true); const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null); const [refresh, setRefresh] = useState(0); const [remove, setRemove] = useState(false);
  const detailHeading = useRef(null); const casesHeading = useRef(null); const removalHeading = useRef(null); const withdrawalTrigger = useRef(null);
  const attempt = useRef(null); const generation = useRef(0);
  useEffect(() => { const ownRun = takeSelfAssessmentRun(user?.id); if (ownRun) setRun(ownRun); }, [user?.id]);
  const dirty = detail && selfAssessmentDirty(detail.review?.steps, draft);
  useEffect(() => { if (detail) detailHeading.current?.focus(); }, [detail?.case_id]);
  useEffect(() => { if (remove) removalHeading.current?.focus(); }, [remove]);
  useEffect(() => { if (!selected && (notice === c.removed || error === c.unavailable)) casesHeading.current?.focus(); }, [selected, notice, error, c.removed, c.unavailable]);
  function date(value) {
    if (typeof value !== 'string' || !/(Z|[+-]\d{2}:\d{2})$/.test(value) || !Number.isFinite(Date.parse(value))) return c.unknown;
    return new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value));
  }
  function failure(e) { return e?.status === 422 ? c.invalid : e?.status === 409 ? c.conflict : e?.status === 401 || e?.status === 403 ? c.denied : e?.status === 404 || e?.status === 410 ? c.unavailable : c.error; }
  function dropCase(message = c.unavailable) {
    generation.current++; setSelected(null); setDetail(null); setDraft(emptySelfAssessment());
    attempt.current = null; setNotice(null); setError(message); setRemove(false); setRefresh((v) => v + 1);
  }
  function operationFailure(e) { if ([401, 403, 404, 410].includes(e?.status)) dropCase(failure(e)); else setError(failure(e)); }
  function install(value) {
    if (!Number.isFinite(Date.parse(value?.expires_at)) || Date.parse(value.expires_at) <= Date.now()) { dropCase(); return; }
    setDetail(value); setDraft(selfAssessmentDraft(value.review?.steps)); setRemove(false); attempt.current = null; return true; }
  useEffect(() => {
    const controller = new AbortController(); let active = true;
    setLoading(true); setError(null);
    fetchOwnAssessmentCases({ signal: controller.signal, offset }).then((data) => {
      if (active) { setItems(data.items || []); setTotal(data.total || 0); setLoading(false); }
    }, (e) => { if (active) { setItems([]); setTotal(0); setLoading(false); setError(failure(e)); } });
    return () => { active = false; controller.abort(); };
  }, [offset, refresh]);
  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController(); const current = ++generation.current;
    setDetail(null); setDraft(emptySelfAssessment()); setError(null); setNotice(null); setRemove(false);
    fetchOwnAssessmentCase(selected, { signal: controller.signal }).then((data) => {
      if (generation.current === current && !controller.signal.aborted) install(data);
    }, (e) => { if (generation.current === current && !controller.signal.aborted) setError(failure(e)); });
    return () => { generation.current++; controller.abort(); };
  }, [selected]);
  useEffect(() => {
    if (!dirty) return;
    const guard = (e) => { e.preventDefault(); e.returnValue = ''; };
    window.addEventListener('beforeunload', guard);
    return () => window.removeEventListener('beforeunload', guard);
  }, [dirty]);
  useEffect(() => {
    if (!detail || detail.case_id !== selected) return;
    let timer; let active = true;
    const controller = new AbortController();
    const erase = () => {
      if (!active) return;
      generation.current++; setSelected(null); setDetail(null); setDraft(emptySelfAssessment());
      attempt.current = null; setNotice(null); setError(c.unavailable); setRefresh((v) => v + 1);
    };
    const deadline = Date.parse(detail.expires_at);
    const expiry = () => {
      if (!Number.isFinite(deadline) || Date.now() >= deadline) return erase();
      timer = setTimeout(expiry, Math.min(deadline - Date.now(), 2147483647));
    };
    const recheck = async () => {
      if (document.visibilityState !== 'visible') return;
      if (!Number.isFinite(deadline) || Date.now() >= deadline) return erase();
      try {
        const current = await fetchOwnAssessmentCase(detail.case_id, { signal: controller.signal });
        if (!active) return;
        if (current.source_fingerprint !== detail.source_fingerprint) return erase();
        if (current.revision !== detail.revision) setError(c.conflict);
      } catch (e) {
        if (active && !controller.signal.aborted) {
          if ([401, 403, 404, 410, 422].includes(e?.status)) erase();
          else setError(failure(e));
        }
      }
    };
    expiry(); document.addEventListener('visibilitychange', recheck);
    return () => { active = false; controller.abort(); clearTimeout(timer); document.removeEventListener('visibilitychange', recheck); };
  }, [selected, detail?.case_id, detail?.expires_at, detail?.source_fingerprint, detail?.revision]);
  useEffect(() => {
    if (!dirty) return;
    const guard = (e) => {
      if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
      const anchor = e.target.closest?.('a[href]');
      if (!anchor || anchor.target === '_blank' || anchor.hasAttribute('download') || anchor.href === window.location.href) return;
      if (!window.confirm(c.discard)) { e.preventDefault(); e.stopPropagation(); }
    };
    document.addEventListener('click', guard, true);
    return () => document.removeEventListener('click', guard, true);
  }, [dirty, c.discard]);
  function mayLeave() { return !dirty || window.confirm(c.discard); }
  function select(id) { if (!busy && id !== selected && mayLeave()) { setSelected(id); setNotice(null); } }
  async function add(e) {
    e.preventDefault(); if (!consent || busy || !mayLeave()) return;
    const sourceRun = selfAssessmentSourceRunId(run); if (!sourceRun) { setError(c.invalid); return; }
    const current = ++generation.current;
    setBusy(true); setError(null); setNotice(null);
    try {
      const data = await designateAssessmentCase({ source_run_id: sourceRun, own_test_material_consent: true, expected_result: expected.trim() || null });
      if (current !== generation.current) return;
      setSelected(data.case_id); install(data); setRun(''); setExpected(''); setConsent(false); setOffset(0); setRefresh((v) => v + 1);
    } catch (e) { operationFailure(e); } finally { setBusy(false); }
  }
  async function save(e) {
    e.preventDefault(); if (!detail || busy || !dirty) return;
    const payload = { expected_revision: detail.revision, source_fingerprint: detail.source_fingerprint, steps: selfAssessmentDraft(draft) };
    const signature = JSON.stringify({ case_id: detail.case_id, ...payload });
    if (attempt.current?.signature !== signature) attempt.current = { signature, key: crypto.randomUUID() };
    const current = ++generation.current;
    setBusy(true); setError(null); setNotice(null);
    try {
      const data = await saveOwnAssessment(detail.case_id, { ...payload, request_id: attempt.current.key });
      if (current !== generation.current) return;
      if (install(data)) setNotice(c.saved); setRefresh((v) => v + 1);
    } catch (e) { operationFailure(e); } finally { setBusy(false); }
  }
  async function reloadDetail() {
    if (!detail || busy || !mayLeave()) return;
    const current = ++generation.current;
    setBusy(true); setError(null); setNotice(null);
    try { const data = await fetchOwnAssessmentCase(detail.case_id); if (current === generation.current) install(data); } catch (e) { setDetail(null); setDraft(emptySelfAssessment()); setError(failure(e)); } finally { setBusy(false); }
  }
  async function withdraw() {
    if (!detail || busy) return; setBusy(true); setError(null);
    try { await withdrawOwnAssessment(detail.case_id); setSelected(null); setDetail(null); setDraft(emptySelfAssessment()); setRemove(false); setRefresh((v) => v + 1); setNotice(c.removed); }
    catch (e) { operationFailure(e); } finally { setBusy(false); }
  }
  return <section className="mx-auto max-w-[1700px] space-y-6 p-4 sm:p-8" aria-labelledby="self-assessment-title">
    <Link href={adminRoutes.qa} prefetch={false} className="inline-flex rounded-lg py-2 text-sm font-semibold text-blue-700">{c.back}</Link>
    <header><h1 id="self-assessment-title" className="text-2xl font-bold text-slate-950">{c.title}</h1><p className="mt-3 max-w-4xl text-sm leading-6 text-slate-600">{c.scope}</p></header>
    {error && <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-rose-800">{error}</div>}
    {notice && <p role="status" className="rounded-xl bg-emerald-50 p-4 text-emerald-800">{notice}</p>}
    <div className="grid min-w-0 gap-6 xl:grid-cols-[320px_minmax(0,1fr)]">
      <aside className="min-w-0 space-y-6">
        <section className={panel}><h2 ref={casesHeading} tabIndex={-1} className="font-semibold">{c.yourTests}</h2>
          {loading ? <p role="status" className="mt-4 text-sm">{c.loading}</p> : items.length === 0 ? <p className="mt-4 text-sm text-slate-600">{c.empty}</p> : <ul className="mt-4 space-y-2">{items.map((item) => <li key={item.case_id}><button type="button" className={`${button} w-full text-left ${selected === item.case_id ? 'border-blue-600 bg-blue-50' : ''}`} onClick={() => select(item.case_id)} disabled={busy} aria-pressed={selected === item.case_id}>
            <span className="block break-all font-mono text-xs">{item.source_run_id}</span><span className="mt-2 block">{date(item.source_completed_at)}</span><span className="mt-1 block text-xs text-slate-600">{item.assessment_state === 'UNREVIEWED' ? c.unreviewed : c.reviewed} · {c.revision} {item.revision}</span>
          </button></li>)}</ul>}
          <div className="mt-4 flex flex-wrap gap-2"><button className={button} disabled={busy || loading || offset === 0} onClick={() => { if (mayLeave()) setOffset((v) => Math.max(0, v - 20)); }}>{c.previous}</button><button className={button} disabled={busy || loading || offset + 20 >= total} onClick={() => { if (mayLeave()) setOffset((v) => v + 20); }}>{c.next}</button></div>
        </section>
        <form className={panel} onSubmit={add}><h2 className="font-semibold">{c.add}</h2><p className="mt-3 text-sm leading-6 text-slate-600">{c.addHelp}</p>
          <label className="mt-4 block text-sm font-medium">{c.runId}<input className={input} value={run} minLength={8} maxLength={132} pattern="(run:)?[A-Za-z0-9_-]+" required disabled={busy} onChange={(e) => setRun(e.target.value)} autoComplete="off" /></label>
          <label className="mt-4 block text-sm font-medium">{c.expected}<textarea className={input} value={expected} maxLength={4000} rows={3} disabled={busy} onChange={(e) => setExpected(e.target.value)} /></label>
          <label className="mt-4 flex items-start gap-3 text-sm leading-6"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} disabled={busy} className="mt-1" required />{c.consent}</label>
          <button className={`${button} mt-4 bg-blue-600 text-white`} disabled={busy || !consent || !run.trim()}>{c.addAction}</button>
        </form>
      </aside>
      <div className="min-w-0 space-y-6">{selected && detail?.case_id !== selected && !error && <p role="status">{c.loading}</p>}
        {!selected && <div className={panel}><p>{c.choose}</p></div>}
        {detail && selected && detail.case_id === selected && <>
          <section className={panel}><div className="flex flex-wrap items-start justify-between gap-4"><div><h2 ref={detailHeading} tabIndex={-1} className="font-semibold">{c.execution}</h2><p className="mt-2 break-all font-mono text-xs">{detail.source_run_id}</p><p className="mt-2 text-sm text-slate-600">{date(detail.source_completed_at)}</p></div><button className={button} type="button" disabled={busy} onClick={reloadDetail}>{c.reload}</button></div>
            <p className="mt-4 rounded-lg bg-amber-50 p-3 text-sm leading-6 text-amber-900">{c.serverOnly}</p>
            <div className="mt-5 grid min-w-0 gap-5 lg:grid-cols-2">{[[c.question, detail.question], [c.answer, detail.answer]].map(([label, text]) => <div key={label} className="min-w-0"><h3 className="font-semibold">{label}</h3><div className="mt-3 max-h-[34rem] overflow-auto whitespace-pre-wrap break-words rounded-xl border border-slate-200 bg-slate-50 p-4 text-sm leading-6" tabIndex={0} role="region" aria-label={label}>{typeof text === 'string' && text ? text : c.missingText}</div></div>)}</div>
            <h3 className="mt-5 font-semibold">{c.expected}</h3><p className="mt-2 whitespace-pre-wrap break-words text-sm">{detail.expected_result || c.notRecorded}</p>
            <dl className="mt-5 grid gap-3 text-xs sm:grid-cols-3"><div><dt className="text-slate-500">{c.sourceRelease}</dt><dd className="mt-1 break-all font-mono">{typeof detail.source?.intake_release_sha === 'string' && /^[a-f0-9]{40}$/.test(detail.source.intake_release_sha) ? detail.source.intake_release_sha.slice(0, 8) : c.unknown}</dd></div><div><dt className="text-slate-500">{c.configuredModel}</dt><dd className="mt-1 break-all">{detail.source?.configured_model_id || c.unknown}</dd></div><div><dt className="text-slate-500">{c.actualModel}</dt><dd className="mt-1 break-all">{detail.source?.actual_model_id || c.unknown}</dd></div></dl>
            <p className="mt-5 text-xs text-slate-500">{c.expires} {date(detail.expires_at)}</p>
          </section>
          <form className={panel} onSubmit={save}><h2 className="font-semibold">{c.judgment}</h2><p className="mt-2 text-sm text-slate-600">{c.separate}</p><p className="mt-3 text-sm">{selfAssessmentProgress(draft)} / 4 · {c.revision} {detail.revision}</p>
            <fieldset disabled={busy} className="mt-5 space-y-5"><legend className="sr-only">{c.judgment}</legend>{SELF_ASSESSMENT_STAGES.map((stage, index) => <div key={stage} className="rounded-xl border border-slate-200 p-4"><label htmlFor={`self-${stage}`} className="font-semibold">{index + 1}. {c.stages[stage]}</label><p className="mt-2 text-sm leading-6 text-slate-600">{c.hints[stage]}</p>
              <select id={`self-${stage}`} className={input} value={draft[stage].status || ''} onChange={(e) => setDraft((v) => ({ ...v, [stage]: { ...v[stage], status: e.target.value || null } }))}>
                <option value="">{c.unreviewed}</option>{SELF_ASSESSMENT_STATUSES.map((outcome) => <option key={outcome} value={outcome} disabled={stage === 'presentation' && outcome !== 'UNKNOWN'}>{c.statuses[outcome]}</option>)}
              </select><label className="mt-4 block text-sm" htmlFor={`self-${stage}-note`}>{c.note}</label><textarea id={`self-${stage}-note`} className={input} rows={3} maxLength={2000} value={draft[stage].note} onChange={(e) => setDraft((v) => ({ ...v, [stage]: { ...v[stage], note: e.target.value } }))} />
            </div>)}</fieldset>
            <div className="mt-5 flex flex-wrap items-center gap-4"><button className={`${button} bg-blue-600 text-white`} disabled={busy || !dirty}>{busy ? c.saving : c.save}</button><span className="text-sm text-slate-600">{dirty ? c.unsaved : c.clean}</span></div>
            {detail.review?.reviewed_at && <p className="mt-4 text-xs text-slate-500">{c.lastSaved} {date(detail.review.reviewed_at)}</p>}
          </form>
          <section className={panel}><h2 className="font-semibold">{c.history}</h2>{detail.history?.length ? <ul className="mt-4 space-y-4">{detail.history.map((entry) => <li key={entry.revision} className="rounded-xl border border-slate-200 p-4"><h3 className="text-sm font-semibold">{c.revision} {entry.revision} · {date(entry.reviewed_at)}</h3><dl className="mt-3 grid gap-3 sm:grid-cols-2">{SELF_ASSESSMENT_STAGES.map((stage) => <div key={stage} className="min-w-0"><dt className="text-sm font-medium">{c.stages[stage]}</dt><dd className="mt-1 text-sm">{c.statuses[entry.steps?.[stage]?.status] || c.unreviewed}</dd>{entry.steps?.[stage]?.note && <dd className="mt-2 whitespace-pre-wrap break-words text-sm text-slate-600">{entry.steps[stage].note}</dd>}</div>)}</dl></li>)}</ul> : <p className="mt-3 text-sm text-slate-600">{c.noHistory}</p>}</section>
          <section className={panel}><h2 className="font-semibold">{c.withdraw}</h2><p className="mt-2 text-sm leading-6 text-slate-600">{c.withdrawHelp}</p>{!remove ? <button className={`${button} mt-4 text-rose-700`} type="button" ref={withdrawalTrigger} disabled={busy} onClick={() => setRemove(true)}>{c.withdraw}</button> : <div className="mt-4 space-y-3" role="group" aria-label={c.withdraw}><p ref={removalHeading} tabIndex={-1}>{c.confirmWithdraw}</p><div className="flex flex-wrap gap-3"><button className={`${button} text-rose-700`} disabled={busy} onClick={withdraw}>{c.confirm}</button><button className={button} disabled={busy} onClick={() => { setRemove(false); requestAnimationFrame(() => withdrawalTrigger.current?.focus()); }}>{c.cancel}</button></div></div>}</section>
        </>}
      </div>
    </div>
  </section>;
}
