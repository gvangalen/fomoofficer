import { useCallback, useEffect, useRef, useState } from 'react';
import { Alert, Platform, Pressable, Text, TextInput, View } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { mobilePlanApi, type CopyDraft, type CopyReview, type PlanCopyDocument, type SavedPlanRecord } from '../../services/mobilePlanApi';

function exactAmounts(doc: PlanCopyDocument, amount: number) {
  const base = doc.strategy.base_amount ?? amount;
  if (!Number.isFinite(base) || base <= 0) return 'bedrag open';
  return doc.strategy.decision_curve?.points.map(p => p.x + ' → €' + (p.y * base).toFixed(2)).join(', ') || '€' + base;
}

export function CopySummary({ doc }: { doc: PlanCopyDocument }) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const { source, setup: s, strategy: r } = doc;
  const day = s.dca_day || s.dca_month_day;
  const scores = ['macro', 'technical', 'market', 'benchmark'].filter(k =>
    s[`min_${k}_score`] != null || s[`max_${k}_score`] != null);
  const line = (message: string) => <Text style={{ color: colors.text, lineHeight: 21 }}>{message}</Text>;
  return <View style={{ gap: 7 }}>
    {line(`${source.name} · ${source.market} → ${s.name} · ${doc.destination}`)}
    {line(`Bron €${source.amount_eur ?? '?'} · Doel ${r.base_amount == null ? 'nog open' : '€' + r.base_amount} · ${s.setup_type.toUpperCase()} · ${s.timeframe}`)}
    {s.dca_frequency ? line([s.dca_frequency, s.dca_trigger_mode, day && 'dag ' + day].filter(Boolean).join(' · ')) : null}
    {scores.length ? line(scores.map(k => k + ' ' + (s[`min_${k}_score`] ?? '…') + '–' + (s[`max_${k}_score`] ?? '…')).join(' · ')) : null}
    {line(r.execution_mode === 'fixed' ? 'Vast bedrag' : 'Variabel · basisbedrag × factor bij score (' + r.decision_curve?.input + ') · ' + r.decision_curve?.points.map(p => p.x + ' → ' + p.y + '×').join(', '))}
    {r.decision_curve ? line([r.decision_curve.interpolation, r.decision_curve.weights_policy,
      r.decision_curve.min_multiplier + '× – ' + r.decision_curve.max_multiplier + '×'].join(' · ')) : null}
    {doc.missing.length ? line('Nog invullen · ' + doc.missing.join(', ')) : null}
    {line('Bron blijft staan. Gekoppelde bots bij het voorbeeld · ' + (source.bots.map(b => '#' + b.id + (b.is_active ? (b.is_live ? ' actief Live' : ' actief Paper') : ' uit')).join(', ') || 'geen'))}
    {line('Eigen voorwaarden en bedrag. Geen bot, historie, koersniveaus of gedeelde limiet. Controleer de nieuwe markt.')}
    {doc.existing.length ? line('Al aanwezig bij de voorvertoning · ' + doc.existing.map(i => i.name + ' (' + i.market + ')').join(', ')) : null}
  </View>;
}

const number = (raw = '') => Number(raw.trim().replace(',', '.'));
type Props = {
  source?: { id: number; name: string };
  close: () => void;
  openPlan: (id: number) => void;
  refresh: () => Promise<unknown>;
};

export function CopyPlanPanel({ source, close, refresh, openPlan }: Props) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [pending, setPending] = useState<CopyDraft[]>([]);
  const [review, setReview] = useState<CopyReview | null>(null);
  const [draft, setDraft] = useState<CopyDraft | null>(null);
  const [input, setInput] = useState<Record<string, string>>({});
  const [error, setError] = useState('');
  const [status, setStatus] = useState('');
  const [busy, setBusy] = useState(false);
  // A slow reply for plan A cannot become the review for plan B.
  const mutation = useRef(0);
  const version = useRef(0);
  const load = useCallback(async () => {
    const current = ++version.current;
    try {
      const rows = await mobilePlanApi.pendingCopies();
      if (current === version.current) setPending(rows);
    } catch {
      if (current === version.current) setError('Concepten konden niet worden opgehaald.');
    }
  }, []);
  useFocusEffect(useCallback(() => {
    void load();
    return () => { version.current++; };
  }, [load]));
  useEffect(() => {
    mutation.current++;
    setBusy(false);
    setInput({}); setReview(null); setDraft(null); setError('');
    if (source?.id) setStatus('');
    return () => { mutation.current++; };
  }, [source?.id]);
  const reset = () => { close(); setInput({}); setReview(null); setDraft(null); setError(''); };
  const resume = (item: CopyDraft) => {
    setDraft(item); setReview(null); setInput({}); setError(''); setStatus('');
  };
  const run = async (action: (activeRequest: () => boolean) => Promise<void>) => {
    if (busy) return;
    const runId = ++mutation.current;
    const activeRequest = () => runId === mutation.current;
    setBusy(true); setError('');
    try { await action(activeRequest); }
    catch (e) { if (activeRequest()) setError(e instanceof Error ? e.message : 'Controleer je invoer.'); }
    finally { if (activeRequest()) setBusy(false); }
  };
  const preview = () => run(async (activeRequest) => {
    if (!source) return;
    const data = await mobilePlanApi.previewCopy({ source_plan_id: source.id,
      destination: input.asset?.trim().toUpperCase() || '', amount_eur: input.amount?.trim() ? number(input.amount) : null,
      variant_name: input.name?.trim() || null });
    if (activeRequest()) setReview(data);
  });
  const save = () => run(async (activeRequest) => {
    if (!review) return;
    const saved = await mobilePlanApi.storeCopy(review, review.document.existing.length > 0);
    if (activeRequest()) resume(saved);
    await load();
  });
  const confirm = () => run(async (activeRequest) => {
    if (!draft) return;
    const d = draft.document;
    const fields: SavedPlanRecord = { confirm_exact_amount: consent, amount_eur: amount,
      reviewed_amount: consent ? { amount_eur: Number(input.exact), rule_hash: input.rule } : null };
    if (d.missing.includes('Koopdag')) fields.day = number(input.day);
    if (d.setup.setup_type !== 'dca') {
      Object.assign(fields, { price_currency: input.currency?.trim().toUpperCase(), entry: number(input.entry),
        stop_loss: number(input.stop), targets: (input.targets || '').split(';').map(number) });
    }
    const plan = await mobilePlanApi.confirmCopy(draft.draft_ref, fields);
    if (!activeRequest()) return;
    setPending(list => list.filter(p => p.draft_ref !== draft.draft_ref));
    reset(); setStatus(d.setup.name + ' bevestigd · plan #' + plan.plan_id + ' zonder bot.');
    await Promise.all([load(), refresh()]);
  });
  const button = (label: string, press: () => void, primary = false) => (
    <Pressable key={label} accessibilityRole="button" disabled={busy} onPress={press}
      style={{ minHeight: 44, padding: 11, borderRadius: 12, justifyContent: 'center', opacity: busy ? 0.55 : 1,
        backgroundColor: primary ? '#1d4ed8' : 'transparent', borderWidth: 1, borderColor: primary ? '#1d4ed8' : colors.borderStrong }}>
      <Text style={{ color: primary ? 'white' : colors.text, fontWeight: '600' }}>{label}</Text>
    </Pressable>
  );
  const field = (key: string, label: string, numeric = false) => (
    <View key={key} style={{ gap: 4 }}>
      <Text style={{ color: colors.textMuted }}>{label}</Text>
      <TextInput accessibilityLabel={label} editable={!busy} value={input[key] || ''} maxLength={100}
        onChangeText={value => setInput(old => ({ ...old, [key]: value,
          ...(key === 'amount' ? { exact: '', rule: '' } : {}) }))}
        autoCapitalize={key === 'asset' || key === 'currency' ? 'characters' : 'sentences'}
        keyboardType={numeric ? 'decimal-pad' : 'default'}
        style={{ borderRadius: 12, minHeight: 44, padding: 10, borderWidth: 1, borderColor: colors.borderStrong, color: colors.text }} />
    </View>
  );
  const doc = (draft || review)?.document;
  const amount = doc?.strategy.base_amount ?? number(input.amount);
  const reviewable = Number.isFinite(amount) && amount > 0 && Boolean(doc?.rule_hash);
  const consent = reviewable && input.exact === String(amount) && input.rule === doc?.rule_hash;
  const toggleAmount = () => {
    if (busy || !reviewable) return;
    setInput(v => ({ ...v, exact: consent ? '' : String(amount), rule: consent ? '' : doc?.rule_hash || '' }));
  };
  // Pressable on the web only handles Enter for non-button roles. Handle
  // Space here, leaving native accessibility activation to the platform.
  const webCheck = Platform.OS === 'web' ? {
    onKeyDown: (event: { key: string; repeat?: boolean; preventDefault(): void }) => {
      if (event.key === ' ') {
        event.preventDefault();
        if (!event.repeat) toggleAmount();
      }
    },
  } : {};
  if (!source && !doc && !pending.length && !error && !status) return null;
  return <View style={{ gap: 10, marginVertical: 8, padding: 14, borderRadius: 16, borderWidth: 1, borderColor: colors.borderStrong }}>
    <Text style={{ color: colors.text, fontSize: 17, fontWeight: '700' }}>
      {draft ? 'Concept controleren' : review ? 'Voorbeeld' : source ? 'Kopieer ' + source.name : 'Plankopieën'}
    </Text>
    {status ? <Text accessibilityLiveRegion="polite" style={{ color: colors.text }}>{status}</Text> : null}
    {source && !doc ? <>
      {field('asset', 'Andere asset of handelspaar · ETH/EUR, AAPL')}
      {field('amount', 'Nieuw basisbedrag (€) · optioneel', true)}
      {field('name', 'Eigen naam · optioneel')}
      {button('Bekijk voorbeeld', preview, true)}
    </> : null}
    {doc ? <>
      <CopySummary doc={doc} />
      {review ? <>
        {doc.existing.map(item => button((item.draft_ref ? 'Ga verder met concept' : 'Open bestaand') + ' · ' + item.name, () => {
          if (item.plan_id) { reset(); openPlan(item.plan_id); return; }
          const existing = pending.find(p => p.draft_ref === item.draft_ref);
          if (existing) resume(existing);
          else { void load(); setError('Open de concepten opnieuw.'); }
        }))}
        {button(doc.existing.length ? 'Bewaar als aparte variant' : 'Bewaar als concept', save, true)}
        {button('Wijzig', () => { setReview(null); setError(''); })}
      </> : <>
        {doc.strategy.base_amount == null && field('amount', 'Basisbedrag (€)', true)}
        {doc.missing.includes('Koopdag') && field('day', doc.setup.dca_frequency === 'weekly' ? 'Koopdag (maandag = 1 t/m zondag = 7)' : 'Maanddag (1–31)', true)}
        {doc.setup.setup_type !== 'dca' ? <>
          {field('currency', 'Koersvaluta · ' + (doc.market.currency || 'onbekend'))}
          {field('entry', 'Instap', true)}{field('stop', 'Stop-loss', true)}
          {field('targets', 'Koersdoelen, gescheiden door ;')}
        </> : null}
        {doc.exact_amount_review && <Pressable disabled={busy || !reviewable} accessibilityRole="checkbox"
          aria-checked={consent} accessibilityState={{checked: consent}}
          {...webCheck} style={{paddingVertical: 11}} onPress={toggleAmount}>
          <Text style={{color: colors.text}}>{consent ? '☑ ' : '☐ '}Ik bevestig het vaste DCA-bedrag per aankoop of per scorezone · {exactAmounts(doc, number(input.amount))}</Text>
        </Pressable>}
        {!doc.exact_amount_review || consent ? button('Bevestig plan zonder bot', confirm, true) : null}
      </>}
    </> : null}
    {error ? <Text accessibilityRole="alert" style={{ color: colors.text }}>{error}</Text> : null}
    {source || doc ? button(draft ? 'Later verder' : 'Annuleren', reset)
      : pending.map(item => <View key={item.draft_ref} style={{ gap: 5 }}>
        {button('Ga verder met concept · ' + item.document.setup.name, () => resume(item))}
        {button('Concept weggooien', () => Alert.alert('Concept weggooien?', item.document.setup.name + ' · Het bronplan blijft staan.', [
          { text: 'Annuleren', style: 'cancel' },
          { text: 'Weggooien', style: 'destructive', onPress: () => void run(async current => {
            await mobilePlanApi.discardCopy(item.draft_ref);
            if (current()) {
              setPending(rows => rows.filter(row => row.draft_ref !== item.draft_ref));
              setStatus('Concept weggegooid.');
              await load();
            }
          }) },
        ]))}
      </View>)}
  </View>;
}
