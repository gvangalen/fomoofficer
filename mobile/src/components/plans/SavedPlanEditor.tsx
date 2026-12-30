import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { mobilePlanApi, type SavedPlan, type SavedPlanRecord } from '../../services/mobilePlanApi';
import { assertPlanUnchanged, setupPlanPayload, strategyPlanPayload } from '../../services/mobilePlanModel';
type Props = { kind: 'setup' | 'strategy'; symbol: string; quote?: string | null; lockSetup?: boolean; setupId?: number; strategy?: SavedPlanRecord; onSavingChange?: (saving: boolean) => void; onSaved: () => void; onClose: () => void };
const setupFields = ['name', 'setup_type', 'timeframe', 'min_benchmark_score', 'max_benchmark_score', 'min_market_score', 'max_market_score', 'min_macro_score', 'max_macro_score', 'min_technical_score', 'max_technical_score', 'dca_frequency', 'dca_day', 'dca_month_day', 'dca_trigger_mode'];
export function SavedPlanEditor({ kind, symbol, quote, setupId, strategy, onSaved, onClose, onSavingChange, }: Props) {
  const { appearance } = useAppPreferences(); const colors = preferenceColors(appearance);
  const newPlan = kind === 'setup' && !setupId;
  const openingPlan = useRef<SavedPlan | undefined>(undefined);
  const originalStrategy = useRef<SavedPlanRecord | null>(null);
  const [record, setRecord] = useState<SavedPlanRecord | null>(null); const [setups, setSetups] = useState<SavedPlanRecord[]>([]);
  const [d, setD] = useState<Record<string, string>>({}); const [loading, setLoading] = useState(true); const [error, setError] = useState(''); const [saving, setSaving] = useState(false); const lock = useRef(false); const scope = useRef(0);
  useEffect(() => { let canceled = false; scope.current += 1; setLoading(true); setSaving(false); setError(''); setD({}); setRecord(null); setSetups([]);
    (async () => { try {
      const selected = setupId ? (await mobilePlanApi.plans()).find(row => row.plan_id === setupId) : undefined;
      if (setupId && (!selected || selected.state === 'conflict' || (kind === 'strategy' &&
        (strategy?.id ?? null) !== selected.strategy_id))) throw new Error('Vernieuw je plan en controleer de koppeling.');
      if (canceled) return;
      openingPlan.current = selected;
      const existing = setupId ? await mobilePlanApi.setup(setupId) : null;
      const choices = kind === 'strategy' && existing ? [existing] : [];
      const full = strategy?.id ? (await mobilePlanApi.fullStrategies()).find(s => Number(s.id) === Number(strategy.id)) : null;
      if (strategy?.id && full && setupId && Number(full.setup_id) !== setupId) throw new Error('De strategiekoppeling is gewijzigd. Vernieuw eerst je plannen.');
      if (strategy?.id && !full) throw new Error('Strategie bestaat niet meer.');
      if (canceled) return; originalStrategy.current = full || null; setRecord(existing); setSetups(choices);
      const loadedStrategy = full || strategy;
      setD({ ...Object.fromEntries(['benchmark','macro','technical','market'].flatMap(score=>['min','max'].map(bound=>[`${bound}_${score}`,String(existing?.[`${bound}_${score}_score`] ?? '')]))), name: String(loadedStrategy?.name || existing?.name || ''), symbol: String(existing?.symbol || symbol), quote: String(existing?.quote_currency || existing?.market_quote_currency || quote || ''), type: String(existing?.setup_type || 'dca'), timeframe: String(existing?.timeframe || '1D'), min: String(existing?.min_benchmark_score ?? 46), max: String(existing?.max_benchmark_score ?? 60), frequency: String(existing?.dca_frequency || 'weekly'), trigger: String(existing?.dca_trigger_mode || 'calendar'), day: String(existing?.dca_day || existing?.dca_month_day || 1), conditions: existing ? 'preserve' : 'range', planning: existing ? 'preserve' : 'change', parent: String(loadedStrategy?.setup_id || setupId || ''), amount: String(loadedStrategy?.base_amount || ''), entry: String(loadedStrategy?.entry || ''), stop: String(loadedStrategy?.stop_loss || ''), targets: Array.isArray(loadedStrategy?.targets) ? loadedStrategy.targets.join(';') : '', execution: loadedStrategy ? 'preserve' : 'fixed', curveName: String(full?.decision_curve_name || ''), curvePoints: Array.isArray((full?.decision_curve as {points?:unknown})?.points) ? ((full?.decision_curve as {points:{x:number;y:number}[]}).points).map(p=>`${p.x}:${p.y}`).join(';') : '0:1.5;25.5:1.25;45.5:1;60.5:0.75;75.5:0.5', currency: String(loadedStrategy?.price_currency || existing?.quote_currency || existing?.market_quote_currency || '') });
    } catch (e) { if (!canceled) setError(e instanceof Error ? e.message : 'Laden mislukt.'); } finally { if (!canceled) setLoading(false); } })(); return () => { canceled = true; scope.current += 1; };
  }, [kind, setupId, strategy, symbol, quote]);
  useEffect(() => { onSavingChange?.(saving); }, [saving, onSavingChange]);
  const field = (key: string, label: string, numeric = false) => <View key={key} style={{ gap: 5 }}><Text style={{ color: colors.textMuted }}>{label}</Text><TextInput accessibilityLabel={label} editable={!saving} maxLength={key === 'curvePoints' ? 600 : key === 'targets' ? 160 : 120} value={d[key] || ''} onChangeText={value => setD(v => ({ ...v, [key]: key === 'symbol' || key === 'quote' || key === 'currency' ? value.toUpperCase() : value }))} keyboardType={numeric ? 'decimal-pad' : 'default'} placeholderTextColor={colors.textDim} style={{ color: colors.text, borderWidth: 1, borderColor: colors.borderStrong, borderRadius: 12, padding: 12 }} /></View>;
  const labels: Record<string, string> = { preserve: 'Bestaande behouden', range: 'Benchmarkbereik', off: 'Geen scorevoorwaarde', change: 'Planning wijzigen', calendar: 'Kalender', benchmark: 'Benchmarkgestuurd', daily: 'Dagelijks', weekly: 'Wekelijks', monthly: 'Maandelijks', dca: 'DCA', trade: 'Trade', fixed: 'Vast basisbedrag', custom: kind === 'setup' ? 'Alle scorevoorwaarden' : 'Besliscurve' };
  const options = (key: string, values: string[]) => <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>{values.map(value => <Pressable key={value} disabled={saving} onPress={() => setD(v => ({ ...v, [key]: key === 'symbol' || key === 'quote' || key === 'currency' ? value.toUpperCase() : value }))} style={{ borderWidth: 1, borderColor: d[key] === value ? colors.accent : colors.border, padding: 10, borderRadius: 10, backgroundColor: d[key] === value ? colors.surfaceMuted : colors.surface }}><Text style={{ color: colors.text }}>{labels[value] || value}</Text></Pressable>)}</View>;
  async function save() { if (lock.current || loading) return; lock.current = true; const savingScope = scope.current; setSaving(true); setError(''); try {
    if (kind === 'setup') {
      const payload = setupPlanPayload(d, Boolean(setupId));
      if (setupId && record) assertPlanUnchanged(record, await mobilePlanApi.setup(setupId), setupFields);
      if (savingScope !== scope.current) return;
      if (newPlan) {
        const rules: SavedPlanRecord = strategyPlanPayload({ ...d, currency: d.currency || d.quote }, payload, false);
        delete rules.setup_id;
        await mobilePlanApi.savePlan(payload, rules);
      } else {
        const current = openingPlan.current;
        if (!current || !setupId) throw new Error('Open het plan opnieuw.');
        if (current.strategy_id) await mobilePlanApi.changePlan(current.plan_id, current.strategy_id, current.revision, payload, {});
        else await mobilePlanApi.saveSetup(payload, setupId, current.revision);
      }
    } else {
      const parent = setups.find(s => Number(s.id) === Number(d.parent)); if (!parent) throw new Error('Kies eerst een opgeslagen setup.');
      const payload = strategyPlanPayload(d, parent, Boolean(strategy?.id));
      if (strategy?.id) { const latest = (await mobilePlanApi.fullStrategies()).find(s => Number(s.id) === Number(strategy.id)); if (!latest) throw new Error('Strategie bestaat niet meer.'); assertPlanUnchanged(originalStrategy.current || strategy, latest, ['setup_id','setup_type','price_currency','name','base_amount','entry','stop_loss','targets','execution_mode','decision_curve','decision_curve_id','decision_curve_name']); }
      if (savingScope !== scope.current) return;
      const current = openingPlan.current;
      if (!current || Number(d.parent) !== current.plan_id) throw new Error('Open de bijbehorende plankaart.');
      if (current.strategy_id) await mobilePlanApi.changePlan(current.plan_id, current.strategy_id, current.revision, {}, payload);
      else await mobilePlanApi.completePlan(payload);
    }
    if (savingScope === scope.current) onSaved();
  } catch (e) { if (savingScope === scope.current) setError(e instanceof Error ? e.message : 'Opslaan mislukt.'); } finally { lock.current = false; if (savingScope === scope.current) setSaving(false); } }
  if (loading) return <ActivityIndicator color={colors.accent} />;
  const parent = newPlan ? { setup_type: d.type } : setups.find(s => Number(s.id) === Number(d.parent));
  return <ScrollView keyboardShouldPersistTaps="handled" style={{ maxHeight: 650 }} contentContainerStyle={{ gap: 14, paddingBottom: 24 }}>
    <Text style={{ color: colors.textMuted }}>Je slaat alleen een plan op. Er wordt geen bot geactiveerd of order geplaatst.</Text>
    {error ? <Text accessibilityRole="alert" style={{ color: colors.danger }}>{error}</Text> : null}
    {field('name', newPlan ? 'Naam van het plan' : 'Naam')}
    {kind === 'setup' ? <>{newPlan ? field('symbol', 'Asset (bijv. BTC)') : null}{!setupId ? <>{field('quote', 'Crypto koersvaluta (EUR of USDT)')}</> : null}{!setupId ? options('type', ['dca', 'trade']) : null}{record && openingPlan.current?.strategy_id ? <Text style={{ color: colors.text }}>{d.timeframe}</Text> : field('timeframe', 'Timeframe (bijv. 4H of 1D)')}<Text style={{ color: colors.text }}>Benchmarkvoorwaarde (0–100)</Text>{options('conditions', setupId ? ['preserve','range','custom', ...(d.type === 'dca' ? ['off'] : [])] : ['range','custom', ...(d.type === 'dca' ? ['off'] : [])])}{d.conditions !== 'preserve' ? <Text style={{ color: colors.textMuted }}>Dit vervangt de bestaande scorevoorwaarden door de grenzen die je hieronder invult.</Text> : null}{d.conditions === 'custom' ? <>{(['benchmark','macro','technical','market'] as const).map(score=><View key={score} style={{gap:8}}><Text style={{color:colors.text}}>{score === 'benchmark' ? 'Benchmark' : score === 'macro' ? 'Macro' : score === 'technical' ? 'Technisch' : 'Markt'}</Text>{field(`min_${score}`,'Minimum (leeg = geen ondergrens)',true)}{field(`max_${score}`,'Maximum (leeg = geen bovengrens)',true)}</View>)}</> : null}{d.conditions === 'range' ? <>{field('min','Minimum',true)}{field('max','Maximum',true)}</> : null}{d.type === 'dca' ? <><Text style={{ color: colors.text }}>Planning</Text>{setupId ? options('planning',['preserve','change']) : null}{d.planning !== 'preserve' ? <>{options('trigger',['calendar','benchmark'])}{options('frequency',['daily','weekly','monthly'])}{d.trigger === 'calendar' && d.frequency !== 'daily' ? field('day',d.frequency === 'weekly' ? 'Weekdag (1=maandag, 7=zondag)' : 'Dag van de maand',true) : null}</> : null}</> : null}</> : null}
    {newPlan || kind === 'strategy' ? <>
      {newPlan ? <Text style={{ color: colors.text, fontWeight: '700' }}>Strategie bij dit plan</Text> : null}
      {!newPlan && !strategy ? (
        <Text style={{ color: colors.text }}>{parent?.name ? `Concept aanvullen · ${parent.name}` : 'Open Mijn Plan opnieuw.'}</Text>
      ) : null}
      {field('amount','Basisbedrag EUR',true)}{parent?.setup_type !== 'dca' && parent ? <>{field('currency','Koersvaluta van entry/stop/targets')}{field('entry','Entry',true)}{field('stop','Stop-loss',true)}{field('targets','Targets, gescheiden door puntkomma')}</> : null}<Text style={{ color: colors.textMuted }}>Uitvoeringsbedrag</Text>{options('execution', strategy ? ['preserve','fixed','custom'] : ['fixed','custom'])}{d.execution === 'custom' ? <>{field('curveName','Naam van de besliscurve')}{field('curvePoints','Score:factor punten, gescheiden door puntkomma')}<Text style={{color:colors.textMuted}}>{parent?.setup_type === 'dca' ? 'Vijf benchmarkzones (0;25.5;45.5;60.5;75.5). Factor 0,05–3; factoren stijgen of dalen samen. Stapgewijze bedragen.' : 'Marktscore 0–100; factor 0,1–3 maal het basisbedrag. Bijvoorbeeld 20:1.5;80:0.5.'}</Text></> : null}
    </> : null}
    <Pressable disabled={saving || !Object.keys(d).length} onPress={() => void save()} style={{ padding: 15, backgroundColor: colors.accent, borderRadius: 12 }}><Text style={{ color: '#FFF', fontWeight: '700', textAlign: 'center' }}>{saving ? 'Opslaan…' : 'Plan opslaan'}</Text></Pressable>
    <Pressable disabled={saving} onPress={onClose}><Text style={{ color: colors.textMuted, padding: 12, textAlign: 'center' }}>Annuleren</Text></Pressable>
  </ScrollView>;
}
