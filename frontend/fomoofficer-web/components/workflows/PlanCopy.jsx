"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { planCopies } from "@/lib/api/plans";

const secondary = "rounded-xl border border-slate-300 px-3 py-2 text-sm font-bold disabled:opacity-50 dark:border-slate-600";
const primary = "rounded-xl bg-blue-600 px-4 py-2 text-sm font-bold text-white disabled:opacity-50";
const number = (raw) => Number(raw?.trim().replace(",", "."));

function exactLabel(doc, amount) {
  const base = doc.strategy.base_amount ?? amount;
  const euro = (v) => Number.isFinite(base) && base > 0 ? "€" + (v * base).toFixed(2) : "× " + v;
  const curve = doc.strategy.decision_curve;
  return curve ? "Ik bevestig deze vaste bedragregel per scorezone · " + curve.points.map(p => p.x + " → " + euro(p.y)).join(", ")
    : "Ik bevestig het vaste DCA-bedrag per aankoop · " + (base > 0 ? euro(1) : "bedrag open");
}

export function CopySummary({ doc }) {
  const { setup: s, strategy: r, source, existing, missing } = doc;
  const day = s.dca_day || s.dca_month_day;
  const scores = ["macro", "technical", "market", "benchmark"].filter((key) =>
    s[`min_${key}_score`] != null || s[`max_${key}_score`] != null);
  return (
    <div className="space-y-2 break-words text-sm leading-6">
      <p className="font-semibold">{source.name} · {source.market} → {s.name} · {doc.destination}</p>
      <p>{"Bron €"}{source.amount_eur ?? "?"}{" · Doel "}{r.base_amount == null ? "bedrag nog open" : "€" + r.base_amount} · {s.setup_type.toUpperCase()} · {s.timeframe}</p>
      {s.dca_frequency && <p>{s.dca_frequency} · {s.dca_trigger_mode}{day ? " · dag " + day : ""}</p>}
      {scores.length > 0 && <p>{scores.map(k => k + " " + (s[`min_${k}_score`] ?? "…") + "–" + (s[`max_${k}_score`] ?? "…")).join(" · ")}</p>}
      <p>{r.execution_mode === "fixed" ? "Vast bedrag" : "Variabel · basisbedrag × factor bij score (" + r.decision_curve.input + ") · " + r.decision_curve.points.map(p => p.x + " → " + p.y + "×").join(", ")}</p>
      {r.decision_curve && <p>{r.decision_curve.interpolation} · {r.decision_curve.weights_policy} · {r.decision_curve.min_multiplier}× – {r.decision_curve.max_multiplier}×</p>}
      {missing.length > 0 && <p className="font-semibold text-amber-700 dark:text-amber-300">{"Nog in te vullen · "}{missing.join(", ")}</p>}
      <p>{"Het bronplan blijft staan. Gekoppelde bots bij het voorbeeld · "}{source.bots.map(b => "#" + b.id + (b.is_active ? (b.is_live ? " actief Live" : " actief Paper") : " uit")).join(", ") || "geen"}.</p>
      <p>{"De kopie krijgt eigen voorwaarden en een eigen bedrag. Geen bot, historie, koersniveaus of gedeelde limiet. Controleer de nieuwe markt vóór bevestiging."}</p>
      {existing.length > 0 && <p>{"Al aanwezig bij de voorvertoning · "}{existing.map(i => i.name + " (" + i.market + ")").join(", ")}</p>}
    </div>
  );
}

export default function PlanCopy({ source, close, refresh, openPlan }) {
  const panel = useRef(null);
  const [pending, setPending] = useState([]);
  const [review, setReview] = useState(null);
  const [draft, setDraft] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  // A slow reply for plan A cannot become the review for plan B.
  const mutation = useRef(0);
  const [input, setInput] = useState({});
  const [status, setStatus] = useState("");
  const epoch = useRef(0);
  const load = useCallback(async () => {
    const turn = ++epoch.current;
    try {
      const rows = await planCopies.pending();
      if (turn === epoch.current) setPending(rows);
    } catch {
      if (turn === epoch.current) setError("Concepten konden niet worden opgehaald.");
    }
  }, []);
  useEffect(() => {
    void load();
    const refreshDrafts = () => { if (!document.hidden) void load(); };
    window.addEventListener("focus", refreshDrafts);
    window.addEventListener("plan-copy-saved", refreshDrafts);
    return () => {
      epoch.current++;
      window.removeEventListener("focus", refreshDrafts);
      window.removeEventListener("plan-copy-saved", refreshDrafts);
    };
  }, [load]);
  useEffect(() => {
    mutation.current++;
    setBusy(false);
    setReview(null); setDraft(null); setInput({}); setError("");
    if (source) setStatus("");
    if (source) panel.current?.scrollIntoView?.({ block: "nearest" });
    return () => { mutation.current++; };
  }, [source?.plan_id]);
  const active = draft || review;
  const doc = active?.document;
  const amount = doc?.strategy.base_amount ?? number(input.amount);
  const reviewable = Number.isFinite(amount) && amount > 0 && Boolean(doc?.rule_hash);
  const consent = reviewable && input.exact?.amount_eur === amount
    && input.exact?.rule_hash === doc.rule_hash;
  const reset = () => { close(); setInput({}); setReview(null); setDraft(null); setError(""); };
  const resume = (item) => {
    setDraft(item); setReview(null); setInput({}); setError(""); setStatus("");
  };
  const run = async (action) => {
    if (busy) return;
    const runId = ++mutation.current;
    const activeRequest = () => runId === mutation.current;
    setBusy(true); setError("");
    try { await action(activeRequest); }
    catch (err) { if (activeRequest()) setError(typeof err?.message === "string" ? err.message : "Controleer je invoer."); }
    finally { if (activeRequest()) setBusy(false); }
  };
  const field = (key, label, placeholder = "", numeric = false) => (
    <label key={key} className="grid gap-1 text-xs font-bold">{label}
      <input className="min-w-0 rounded-xl border border-slate-300 bg-transparent p-2 text-base font-normal dark:border-slate-600"
        value={input[key] || ""} placeholder={placeholder} disabled={busy} inputMode={numeric ? "decimal" : "text"}
        onChange={event => { setInput({ ...input, [key]: event.target.value, ...(key === "amount" ? { exact: null } : {}) }); setError(""); }} />
    </label>
  );
  const save = () => run(async (activeRequest) => {
    const saved = await planCopies.save(review, doc.existing.length > 0);
    if (activeRequest()) resume(saved);
    await load();
  });
  const confirm = () => run(async (activeRequest) => {
    const fields = { confirm_exact_amount: consent, reviewed_amount: consent ? input.exact : null, amount_eur: amount };
    if (doc.missing.includes("Koopdag")) fields.day = number(input.day);
    if (doc.setup.setup_type !== "dca") {
      Object.assign(fields, { price_currency: input.currency?.trim().toUpperCase(),
        entry: number(input.entry), stop_loss: number(input.stop), targets: (input.targets || "").split(";").map(number) });
    }
    const saved = await planCopies.confirm(draft.draft_ref, fields);
    if (!activeRequest()) return;
    setPending(list => list.filter(p => p.draft_ref !== draft.draft_ref));
    reset(); setStatus(doc.setup.name + " bevestigd · plan #" + saved.plan_id + " zonder bot.");
    await Promise.all([load(), refresh()]);
  });
  if (!source && !active && !pending.length && !status && !error) return null;
  return (
    <section ref={panel} aria-label="Plankopieën" className="mb-4 space-y-3 rounded-2xl border border-blue-200 bg-blue-50/50 p-4 text-slate-900 dark:border-blue-900 dark:bg-blue-950/30 dark:text-slate-100">
      {status && <p role="status">{status}</p>}
      {error && <p role="alert" className="text-sm text-red-600 dark:text-red-300">{error}</p>}
      {source || active ? <>
        <h4 className="text-lg font-bold">{draft ? "Concept controleren" : review ? "Voorbeeld" : "Kopieer naar een andere asset"}</h4>
        {!doc ? <>
          <p>{source.name} · {source.trading_pair || source.symbol}</p>
          <div className="grid gap-3 md:grid-cols-3">
            {field("asset", "Doelasset of handelspaar", "Bijv. ETH/EUR of AAPL")}
            {field("amount", "Nieuw basisbedrag (€) · optioneel", "Later invullen", true)}
            {field("name", "Eigen naam · optioneel", "Automatische naam")}
          </div>
          <button type="button" className={primary} disabled={busy || !input.asset?.trim()} onClick={() => run(async (activeRequest) => {
            const data = await planCopies.preview({ source_plan_id: Number(source.plan_id),
              destination: input.asset.trim().toUpperCase(), amount_eur: input.amount?.trim() ? number(input.amount) : null,
              variant_name: input.name?.trim() || null });
            if (activeRequest()) setReview(data);
          })}>{"Bekijk voorbeeld"}</button>
        </> : <>
          <CopySummary doc={doc} />
          {!draft && doc.existing.map(i => <button key={i.draft_ref || i.plan_id} type="button" disabled={busy} className={secondary}
            onClick={() => {
              if (i.draft_ref) {
                const found = pending.find(p => p.draft_ref === i.draft_ref);
                if (found) resume(found);
                else { void load(); setError("Herlaad je concepten."); }
              } else { reset(); openPlan(i.plan_id); }
            }}>{i.draft_ref ? "Ga verder met concept" : "Open bestaand"} · {i.name}</button>)}
          {draft && <div className="grid gap-3 md:grid-cols-3">
            {doc.strategy.base_amount == null && field("amount", "Basisbedrag (€)", "", true)}
            {doc.missing.includes("Koopdag") && field("day", doc.setup.dca_frequency === "weekly" ? "Koopdag (maandag = 1 t/m zondag = 7)" : "Maanddag (1–31)", "", true)}
            {doc.setup.setup_type !== "dca" && <>
              {field("currency", "Koersvaluta", doc.market.currency)}
              {field("entry", "Instap", "", true)}{field("stop", "Stop-loss", "", true)}
              {field("targets", "Koersdoelen (scheid met ;)", "100; 115")}
            </>}
          </div>}
          <div className="flex flex-wrap gap-2">
            {draft && doc.exact_amount_review && <label className="flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-1" checked={consent} disabled={busy || !reviewable}
                onChange={e => setInput({ ...input, exact: e.target.checked ? { amount_eur: amount, rule_hash: doc.rule_hash } : null })} />
              {exactLabel(doc, number(input.amount))}
            </label>}
            {draft ? <button type="button" className={primary} disabled={busy || (doc.exact_amount_review && !consent)} onClick={confirm}>{"Bevestig plan zonder bot"}</button>
              : <><button type="button" className={primary} disabled={busy} onClick={save}>{doc.existing.length ? "Bewaar als aparte variant" : "Bewaar als concept"}</button>
              <button type="button" disabled={busy} className={secondary} onClick={() => { setReview(null); setError(""); }}>Wijzig</button></>}
          </div>
        </>}
        <button type="button" disabled={busy} className={secondary} onClick={reset}>{draft ? "Later verder" : "Annuleren"}</button>
      </> : pending.map(item => <div key={item.draft_ref} className="flex flex-wrap gap-2">
        <button type="button" disabled={busy} className={secondary} onClick={() => resume(item)}>
          {"Ga verder met concept · "}{item.document.setup.name}
        </button>
        <button type="button" disabled={busy} className={secondary} onClick={() => {
          if (!window.confirm(`Concept ‘${item.document.setup.name}’ weggooien? Het bronplan blijft staan.`)) return;
          void run(async current => {
            await planCopies.discard(item.draft_ref);
            if (current()) {
              setPending(list => list.filter(p => p.draft_ref !== item.draft_ref));
              setStatus("Concept weggegooid.");
              await load();
            }
          });
        }}>{"Concept weggooien"}</button>
      </div>)}
    </section>
  );
}
