import { Feather } from '@expo/vector-icons';
import desktopStrategyCopy from '../components/workspace/desktopStrategyCopy.json';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, Text, TextInput, View } from 'react-native';
import { ScreenContainer } from '../components/layout/ScreenContainer';
import { BottomSheet } from '../components/sheets/BottomSheet';
import { SavedPlanEditor } from '../components/plans/SavedPlanEditor';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import { mobilePlanApi, type SavedPlanRecord } from '../services/mobilePlanApi';
import { useFinnOverlay } from '../contexts/FinnOverlayContext';
import { useIntelligenceContext } from '../contexts/ActiveIntelligenceContext';
export function StrategyScreen() {
  const { appearance, language } = useAppPreferences(); const colors = preferenceColors(appearance);
  const copy = desktopStrategyCopy[language as keyof typeof desktopStrategyCopy] || desktopStrategyCopy.nl;
  const [search, setSearch] = useState('');
  const { context } = useIntelligenceContext(); const { openFinn } = useFinnOverlay();
  const [rows, setRows] = useState<SavedPlanRecord[]>([]); const [loading, setLoading] = useState(true); const [error, setError] = useState('');
  const [selected, setSelected] = useState<SavedPlanRecord | null>(null); const [editor, setEditor] = useState<SavedPlanRecord | undefined>(undefined);
  const generation = useRef(0);
  const load = useCallback(async () => { const id = ++generation.current; setLoading(true); setError(''); try { const data = await mobilePlanApi.strategies(); if (id === generation.current) setRows(Array.isArray(data) ? data : []); } catch (e) { if (id === generation.current) setError(e instanceof Error ? e.message : 'Strategieën laden mislukt.'); } finally { if (id === generation.current) setLoading(false); } }, []);
  useEffect(() => { void load(); return () => { generation.current += 1; }; }, [load]);

  const visibleRows = rows.filter(row => `${row.name || ''} ${row.symbol || ''}`.toLocaleLowerCase().includes(search.trim().toLocaleLowerCase()));
  const panel = { borderWidth: 1, borderColor: colors.border, borderRadius: 28, backgroundColor: colors.surface, overflow: 'hidden' as const };
  return <ScreenContainer refreshing={loading} onRefresh={() => void load()}><View style={{padding:0,gap:24}}>
    <View style={{gap:24}}>{[[copy.activePlans,rows.filter(row=>row.is_active===true).length],[copy.total,rows.length]].map(([label,count],index)=><View key={String(label)} style={{...panel,padding:32,alignItems:'center',gap:16}}><Text style={{color:colors.textDim,fontSize:10,fontWeight:'900',letterSpacing:2.5,textTransform:'uppercase'}}>{label}</Text><Text style={{color:index===0?colors.accent:colors.text,fontSize:48,fontWeight:'900',letterSpacing:-2}}>{loading||error?'—':count}</Text></View>)}</View>
    <View style={panel}>
      <View style={{padding:20,gap:16,borderBottomWidth:1,borderColor:colors.borderSubtle}}><View style={{flexDirection:'row',gap:12,alignItems:'center'}}><Feather name="clipboard" size={16} color={colors.accent}/><Text style={{color:colors.text,fontSize:14,fontWeight:'900',letterSpacing:2,textTransform:'uppercase',flexShrink:1}}>{copy.overview}</Text></View><View style={{borderRadius:12,borderWidth:1,borderColor:colors.border,paddingHorizontal:16,backgroundColor:colors.surfaceMuted,flexDirection:'row',gap:8,alignItems:'center'}}><Feather name="search" size={14} color={colors.textDim}/><TextInput accessibilityLabel={copy.searchPlaceholder} placeholder={copy.searchPlaceholder} placeholderTextColor={colors.textDim} value={search} onChangeText={setSearch} style={{flex:1,minHeight:44,color:colors.text,fontSize:14}}/></View></View>
    <View style={{padding:20,gap:12}}>
    {error ? <View><Text accessibilityRole="alert" style={{ color: colors.danger }}>{error}</Text><Pressable onPress={() => void load()}><Text style={{ color: colors.textMuted, paddingVertical: 12 }}>Opnieuw laden</Text></Pressable></View> : null}
    {loading ? <ActivityIndicator color={colors.accent} /> : !rows.length && !error ? <Text style={{ color: colors.textMuted }}>Maak een plan met een eigen strategie via Mijn Plan.</Text> : visibleRows.map(row => <Pressable key={String(row.id)} onPress={() => { setSelected(row); }} style={{ borderWidth: 1, borderColor: colors.border, padding: 16, marginBottom: 10, borderRadius: 16, gap: 7 }}><Text style={{ color: colors.text, fontSize: 17, fontWeight: '600' }}>{String(row.name || 'Strategie')}</Text><Text style={{ color: colors.textMuted }}>{String(row.symbol || 'Asset onbekend')} · {String(row.setup_type || 'Type onbekend')} · {String(row.timeframe || 'Timeframe onbekend')}</Text><Text style={{ color: colors.textDim }}>Basisbedrag: {row.base_amount == null ? '—' : `${row.base_amount} EUR`} · {String(row.execution_mode || 'Modus onbekend')}</Text></Pressable>)}
    {!loading&&!error&&rows.length>0&&visibleRows.length===0?<Text style={{color:colors.textDim}}>Geen strategieën gevonden.</Text>:null}
    </View></View>

    <BottomSheet visible={Boolean(selected)} title={String(selected?.name || 'Strategie')} onClose={() => { setSelected(null); }}>
      {selected ? <ScrollView contentContainerStyle={{ gap: 14, paddingBottom: 20 }}>{error ? <Text accessibilityRole="alert" style={{ color: colors.danger }}>{error}</Text> : null}<Text style={{ color: colors.textMuted }}>Setup #{String(selected.setup_id || '—')} · {String(selected.symbol || '—')} · {String(selected.execution_mode || '—')}</Text>{['base_amount','price_currency','entry','stop_loss','targets'].map(key => <Text key={key} style={{ color: colors.text }}>{{ base_amount: 'Basisbedrag (EUR)', price_currency: 'Koersvaluta', entry: 'Entry', stop_loss: 'Stop-loss', targets: 'Targets' }[key]}: {Array.isArray(selected[key]) ? selected[key].join(' · ') : String(selected[key] ?? '—')}</Text>)}<Pressable onPress={() => { setEditor(selected); setSelected(null); }}><Text style={{ color: colors.text, padding: 12 }}>Strategie bewerken →</Text></Pressable><Pressable onPress={() => openFinn({ source: 'strategy-detail', symbol: typeof selected.symbol === 'string' ? selected.symbol : null, quoteCurrency: null, prefill: `Bespreek mijn opgeslagen strategie #${selected.id} ${selected.name}. Leg budget, uitvoering en bekende risico's uit zonder iets uit te voeren.` })}><Text style={{ color: colors.text, padding: 12 }}>Bespreek met CFO →</Text></Pressable><Text style={{ color: colors.textMuted }}>Verwijder het volledige plan via Mijn Plan.</Text></ScrollView> : null}
    </BottomSheet>
    <BottomSheet visible={editor !== undefined} title="Strategie van je plan bewerken" onClose={() => setEditor(undefined)}>{editor !== undefined ? <SavedPlanEditor kind="strategy" symbol={context.asset} strategy={editor} lockSetup setupId={editor?.setup_id ? Number(editor.setup_id) : undefined} onClose={() => setEditor(undefined)} onSaved={() => { setEditor(undefined); void load(); }} /> : null}</BottomSheet>
  </View></ScreenContainer>;
}
