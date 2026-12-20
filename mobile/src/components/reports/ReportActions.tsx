import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { apiClient } from '../../services/apiClient';
import { exportReportPdf, type ExportPeriod } from '../../services/reportExport';
import { awaitReportGeneration, validReportDate } from '../../services/reportGeneration';
import { useAnalysisResource } from '../../hooks/useAnalysisResource';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { mobileReportCopy } from './mobileReportCopy';

export function ReportActions({ period, date, loading = false, onDate, onGenerated }: { loading?: boolean; period: ExportPeriod; date?: string; onDate: (date: string) => void; onGenerated: () => void }) {
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const copy = mobileReportCopy[language];
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [showHistory, setShowHistory] = useState(false);
  const [showActions, setShowActions] = useState(false);
  const lock = useRef(false);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const fetcher = useCallback(() => apiClient.get<string[]>(`/api/report/${period}/history`), [period]);
  const history = useAnalysisResource({ resourceKey: period, fallbackData: [] as string[], fetcher });
  async function generate() {
    if (lock.current) return;
    lock.current = true; setBusy(true); setError(''); setMessage(copy.generating);
    try {
      const result = await apiClient.post<{ status_token?: string }>(`/api/report/${period}/generate`, {});
      if (!alive.current) return;
      if (!result.status_token) throw new Error('Geen geldig taakbewijs ontvangen. Er wordt geen extra taak gestart.');
      const success = await awaitReportGeneration(result.status_token, (token, timeoutMs) => apiClient.request<{ state: string; error_code?: string }>(`/api/report/${period}/generation-status`, { method: 'POST', body: { status_token: token }, timeoutMs: Math.min(15000, timeoutMs) }), () => alive.current);
      if (success && alive.current) { setMessage(copy.generated); await history.refresh(); if (alive.current) onGenerated(); }
    } catch (e) { if (alive.current) { setError(e instanceof Error ? e.message : 'Genereren mislukt.'); setMessage(''); } }
    finally { lock.current = false; if (alive.current) setBusy(false); }
  }
  async function pdf() {
    if (lock.current || !validReportDate(date)) return;
    lock.current = true; setBusy(true); setError('');
    try { await exportReportPdf(period, date); }
    catch (e) { if (alive.current) setError(e instanceof Error ? e.message : 'PDF export mislukt.'); }
    finally { lock.current = false; if (alive.current) setBusy(false); }
  }
  const button = { minHeight: 44, paddingVertical: 10, paddingHorizontal: 8, justifyContent: 'center' as const };
  return <View style={{ gap: 8 }}>
    <Text style={{ color: colors.text, fontSize: 15, fontWeight: '600' }}>{loading ? language === 'nl' ? 'Rapport laden…' : language === 'de' ? 'Bericht wird geladen…' : 'Loading report…' : validReportDate(date) ? date : copy.noDate}</Text>
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', columnGap: 12 }}>
      <Pressable accessibilityRole="button" accessibilityState={{ expanded: showHistory }} disabled={busy} onPress={() => setShowHistory(v => !v)} style={button}><Text style={{ color: colors.accent }}>{showHistory ? copy.closeHistory : copy.previous}</Text></Pressable>
      <Pressable accessibilityRole="button" accessibilityState={{ disabled: busy || !validReportDate(date) }} disabled={busy || !validReportDate(date)} onPress={pdf} style={[button, { opacity: busy || !validReportDate(date) ? 0.4 : 1 }]}><Text style={{ color: colors.accent }}>{copy.pdf}</Text></Pressable>
      <Pressable accessibilityRole="button" accessibilityState={{ expanded: showActions }} disabled={busy} onPress={() => setShowActions(v => !v)} style={button}><Text style={{ color: colors.accent }}>{showActions ? copy.closeActions : copy.actions}</Text></Pressable>
    </View>
    {showHistory ? <View style={{ gap: 4, paddingVertical: 8, borderTopWidth: 1, borderColor: colors.borderSubtle }}>
      {history.loading ? <ActivityIndicator color={colors.accent}/> : null}
      {history.data.filter(validReportDate).map(item => <Pressable accessibilityRole="button" accessibilityState={{ selected: item === date }} disabled={busy} key={item} onPress={() => { setShowHistory(false); onDate(item); }} style={button}><Text style={{ color: item === date ? colors.accent : colors.text }}>{item === date ? '✓ ' : ''}{item}</Text></Pressable>)}
      {!history.loading && !history.error && history.data.length === 0 ? <Text style={{ color: colors.textMuted }}>{copy.noHistory}</Text> : null}
      {history.error ? <Pressable accessibilityRole="button" onPress={() => history.refresh()} style={button}><Text style={{ color: colors.danger }}>{copy.historyError}</Text></Pressable> : null}
    </View> : null}
    {showActions ? <Pressable accessibilityRole="button" disabled={busy} onPress={generate} style={button}><Text style={{ color: colors.accent }}>{busy ? copy.waiting : copy.generate}</Text></Pressable> : null}
    {message ? <Text accessibilityRole="alert" style={{ color: colors.textMuted }}>{message}</Text> : null}
    {error ? <Text accessibilityRole="alert" style={{ color: colors.danger }}>{error}</Text> : null}
  </View>;
}
