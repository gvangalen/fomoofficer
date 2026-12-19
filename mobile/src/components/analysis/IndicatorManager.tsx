import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { indicatorManagerApi } from '../../services/indicatorManagerApi';
import { exactIndicatorScope, indicatorCatalog, indicatorWrite, type IndicatorCategory, type IndicatorConfig } from '../../services/indicatorManagerModel';

type Props = { marketId: number; category: IndicatorCategory; pairLabel: string; onSaved: () => void; onClose: () => void };
export function IndicatorManager({ marketId, category, pairLabel, onSaved, onClose }: Props) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const styles = createStyles(colors, appearance === 'light' ? colors.accent : colors.textSoft);
  const scope = `${marketId}:${category}:${pairLabel}`;
  const activeScope = useRef(scope); activeScope.current = scope;
  const generation = useRef(0);
  const writeLock = useRef(false);
  const [loaded, setLoaded] = useState<{ scope: string; entries: { name: string; label: string }[]; configured: string[] } | null>(null);
  const [selected, setSelected] = useState<{ scope: string; config: IndicatorConfig; exists: boolean } | null>(null);
  const [weight, setWeight] = useState('1');
  const [busy, setBusy] = useState(false);
  const [loadingConfig, setLoadingConfig] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [reload, setReload] = useState(0);
  useEffect(() => {
    const id = ++generation.current; let canceled = false;
    setSelected(null); setLoaded(null); setError(null); setMessage(null); setConfirmDelete(false); setBusy(false); setLoadingConfig(false);
    async function load() {
      try {
        const exact = exactIndicatorScope(marketId, category, pairLabel);
        const [catalog, workspace] = await Promise.all([indicatorManagerApi.catalog(category), indicatorManagerApi.workspace(exact.symbol, exact.quote_currency)]);
        if (canceled || generation.current !== id || activeScope.current !== scope) return;
        if (workspace.market_id !== marketId) throw new Error('De opgehaalde markt wijkt af van het geselecteerde paar.');
        const configured = (workspace.categories?.[category]?.rows || []).map(row => String(row.name || row.indicator || '').toLowerCase());
        setLoaded({ scope, entries: indicatorCatalog(catalog, exact.symbol), configured });
      } catch (e) { if (!canceled && id === generation.current && activeScope.current === scope) setError(e instanceof Error ? e.message : 'Laden mislukt.'); }
    }
    void load(); return () => { canceled = true; generation.current += 1; };
  }, [scope, marketId, category, pairLabel, reload]);
  async function select(name: string) {
    if (writeLock.current || busy || loaded?.scope !== scope) return;
    const id = ++generation.current; setLoadingConfig(true); setSelected(null); setError(null); setMessage(null); setConfirmDelete(false);
    try {
      const config = await indicatorManagerApi.get(marketId, category, name);
      if (id !== generation.current || activeScope.current !== scope) return;
      if (config.indicator !== name || config.category !== category || !Array.isArray(config.rules) || config.rules.length > 5) throw new Error('Onverwachte indicatorconfiguratie.');
      setSelected({ scope, config, exists: loaded.configured.includes(name) }); setWeight(String(config.weight));
    } catch (e) { if (id === generation.current && activeScope.current === scope) setError(e instanceof Error ? e.message : 'Laden mislukt.'); }
    finally { if (id === generation.current && activeScope.current === scope) setLoadingConfig(false); }
  }
  async function persist(remove = false) {
    if (!selected || selected.scope !== scope || busy || writeLock.current) return;
    writeLock.current = true;
    const id = generation.current; const captured = selected; setBusy(true); setError(null);
    try {
      if (remove) {
        if (!confirmDelete || !captured.exists) return;
        await indicatorManagerApi.remove(marketId, category, captured.config.indicator);
      } else {
        const payload = indicatorWrite(marketId, category, captured.config.indicator, captured.exists ? 'edit' : 'add', captured.config, weight);
        const result = await indicatorManagerApi.save(payload);
        if (id === generation.current && activeScope.current === scope) setMessage(result.status === 'ready' ? 'Indicator opgeslagen.' : 'Opgeslagen. Brondata en scores worden vernieuwd.');
      }
      if (id !== generation.current || activeScope.current !== scope) return;
      setConfirmDelete(false); setSelected(null); onSaved(); setReload(value => value + 1);
    } catch (e) { if (id === generation.current && activeScope.current === scope) setError(e instanceof Error ? e.message : 'Opslaan mislukt.'); }
    finally { writeLock.current = false; if (id === generation.current && activeScope.current === scope) setBusy(false); }
  }
  const current = selected?.scope === scope ? selected : null;
  const update = (patch: Partial<IndicatorConfig>) => setSelected(value => value?.scope === scope ? { ...value, config: { ...value.config, ...patch } } : value);
  return <ScrollView keyboardShouldPersistTaps="handled" style={styles.scroll}>
    <View style={styles.header}><Text style={styles.title}>Indicatoren · {pairLabel}</Text><Pressable disabled={busy} onPress={onClose} accessibilityRole="button"><Text style={styles.link}>Sluiten</Text></Pressable></View>
    <Text style={styles.hint}>{category} · Alleen het geselecteerde handelspaar wordt aangepast.</Text>
    {error ? <View><Text accessibilityRole="alert" style={styles.error}>{error}</Text><Pressable disabled={busy} onPress={() => setReload(value => value + 1)}><Text style={styles.link}>Opnieuw laden</Text></Pressable></View> : null}
    {message ? <Text style={styles.hint}>{message}</Text> : null}
    {!loaded && !error ? <ActivityIndicator color={colors.accent} /> : null}
    {loaded?.scope === scope ? <View style={styles.catalog}>{loaded.entries.map(item => <Pressable key={item.name} disabled={busy || loadingConfig} onPress={() => void select(item.name)} style={[styles.choice, current?.config.indicator === item.name && styles.active]}><Text style={styles.text}>{item.label}</Text><Text style={styles.link}>{loaded.configured.includes(item.name) ? 'Bewerken' : 'Toevoegen'}</Text></Pressable>)}</View> : null}
    {loaded?.scope === scope && loaded.entries.length === 0 ? <Text style={styles.hint}>Geen ondersteunde indicatoren voor deze categorie en markt.</Text> : null}
    {loadingConfig ? <ActivityIndicator color={colors.accent} /> : null}
    {current ? <View style={styles.editor}>
      <Text style={styles.title}>{current.config.indicator.replace(/_/g, ' ')}</Text>
      <View style={styles.modes}>{(['standard', 'contrarian', 'custom'] as const).map(mode => <Pressable key={mode} disabled={busy} onPress={() => update({ score_mode: mode })} style={[styles.chip, current.config.score_mode === mode && styles.active]}><Text style={styles.text}>{mode === 'standard' ? 'Standaard' : mode === 'custom' ? 'Eigen regels' : 'Omgekeerd'}</Text></Pressable>)}</View>
      <Text style={styles.text}>Gewicht (0–3)</Text><TextInput placeholderTextColor={colors.textDim} selectionColor={colors.text} keyboardAppearance={appearance === 'light' ? 'light' : 'dark'} accessibilityLabel="Indicatorgewicht" editable={!busy} value={weight} onChangeText={setWeight} keyboardType="decimal-pad" maxLength={8} style={styles.input} />
      {current.config.score_mode === 'custom' ? <View><Text style={styles.hint}>Vaste scorebanden. Bestaande regels blijven behouden totdat je ze zelf wijzigt.</Text>{current.config.rules.map((rule, index) => <View key={index} style={styles.rule}><Text style={styles.text}>{rule.range_min}–{rule.range_max}</Text><TextInput placeholderTextColor={colors.textDim} selectionColor={colors.text} keyboardAppearance={appearance === 'light' ? 'light' : 'dark'} accessibilityLabel={`Score band ${index + 1}`} editable={!busy} value={String(rule.score)} keyboardType="number-pad" maxLength={3} onChangeText={score => update({ rules: current.config.rules.map((r, i) => i === index ? { ...r, score } : r) })} style={[styles.input, styles.score]} /><TextInput placeholderTextColor={colors.textDim} selectionColor={colors.text} keyboardAppearance={appearance === 'light' ? 'light' : 'dark'} accessibilityLabel={`Trend band ${index + 1}`} editable={!busy} placeholder="Trend" value={rule.trend || ''} maxLength={80} onChangeText={trend => update({ rules: current.config.rules.map((r, i) => i === index ? { ...r, trend } : r) })} style={[styles.input, styles.trend]} /></View>)}</View> : null}
      <Pressable disabled={busy} onPress={() => void persist()} style={styles.save}><Text style={styles.saveText}>{busy ? 'Bezig…' : current.exists ? 'Wijzigingen opslaan' : 'Indicator toevoegen'}</Text></Pressable>
      {current.exists ? confirmDelete ? <View style={styles.confirm}><Text style={styles.text}>Deze indicator voor {pairLabel} verwijderen?</Text><Pressable disabled={busy} onPress={() => void persist(true)}><Text style={styles.error}>Ja, verwijderen</Text></Pressable><Pressable disabled={busy} onPress={() => setConfirmDelete(false)}><Text style={styles.link}>Annuleren</Text></Pressable></View> : <Pressable disabled={busy} onPress={() => setConfirmDelete(true)}><Text style={styles.error}>Indicator verwijderen</Text></Pressable> : null}
    </View> : null}
  </ScrollView>;
}
const createStyles = (colors: ReturnType<typeof preferenceColors>, linkColor: string) => StyleSheet.create({ scroll: { maxHeight: 620, backgroundColor: colors.surface }, header: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }, title: { color: colors.text, fontWeight: '700', fontSize: 17 }, text: { color: colors.textMuted, fontSize: 14 }, hint: { color: colors.textDim, fontSize: 13, marginVertical: 8 }, link: { color: linkColor, paddingVertical: 8, fontWeight: '600' }, error: { color: colors.danger, paddingVertical: 10 }, catalog: { gap: 7 }, choice: { borderWidth: 1, borderColor: colors.border, borderRadius: 12, backgroundColor: colors.surface, padding: 11, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }, active: { backgroundColor: colors.surfaceMuted, borderColor: colors.accent }, editor: { gap: 12, marginTop: 18 }, modes: { flexDirection: 'row', flexWrap: 'wrap', gap: 7 }, chip: { padding: 10, borderWidth: 1, borderColor: colors.border, borderRadius: 10, backgroundColor: colors.surface }, input: { borderWidth: 1, borderColor: colors.borderStrong, borderRadius: 9, padding: 10, backgroundColor: colors.backgroundSoft, color: colors.text }, rule: { flexDirection: 'row', gap: 8, alignItems: 'center', marginVertical: 5 }, score: { width: 58 }, trend: { flex: 1 }, save: { padding: 14, borderRadius: 12, backgroundColor: colors.accent, alignItems: 'center' }, saveText: { color: '#FFFFFF', fontWeight: '700' }, confirm: { gap: 4, padding: 12, backgroundColor: colors.surfaceMuted, borderWidth: 1, borderColor: colors.danger, borderRadius: 12 } });
