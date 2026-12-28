import { useAuth } from '../../auth/AuthProvider';
import { useForegroundSync } from '../../hooks/useForegroundSync';
import { ResourceStatus } from '../layout/ResourceStatus';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Feather } from '@expo/vector-icons';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';
import { useIsFocused } from '@react-navigation/native';
import { useFinnOverlay } from '../../contexts/FinnOverlayContext';
import { useAnalysisResource } from '../../hooks/useAnalysisResource';
import { assistantApi, type FinnV2Conversation } from '../../services/tradamindApi';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';

export function ConversationHistory({ visible = true }: { visible?: boolean }) {
  const { appearance, language } = useAppPreferences(); const colors = preferenceColors(appearance); const nl = language === 'nl';
  const { openConversation, newConversation, openFinn, sessionId } = useFinnOverlay();
  const routeFocused = useIsFocused();
  const focused = routeFocused && visible;
  const { user } = useAuth();
  const fetcher = useCallback(() => assistantApi.v2Conversations(), []);
  const history = useAnalysisResource<FinnV2Conversation[]>({ resourceKey: `conversations:${user?.id}`, fetcher, fallbackData: [] });
  const [opening, setOpening] = useState<string | null>(null); const [error, setError] = useState('');
  const mounted = useRef(true); const lock = useRef(false);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const refreshRef = useRef(history.refresh); refreshRef.current = history.refresh;
  useEffect(() => { if (focused) void refreshRef.current(); }, [focused, sessionId]); // refresh after a conversation was created
  useForegroundSync(() => history.refreshSilent(), focused && Boolean(user?.id), `${user?.id}:${sessionId}`);
  async function select(id: string) {
    if (lock.current) return; lock.current = true; setOpening(id); setError('');
    try { await openConversation(id); } catch { if (mounted.current) setError(nl ? 'Gesprek kon niet worden geopend.' : 'Conversation could not be opened.'); }
    finally { lock.current = false; if (mounted.current) setOpening(null); }
  }
  return <View style={styles.section}>
    <View style={styles.header}>
      <Text style={[styles.heading, { color: colors.text }]}>{nl ? 'Je gesprekken' : language === 'de' ? 'Deine Gespräche' : 'Your conversations'}</Text>
      <Pressable disabled={Boolean(opening)} accessibilityRole="button" onPress={() => { newConversation(); openFinn({ source: 'new-conversation', symbol: null, quoteCurrency: null }); }} style={styles.newButton}>
        <Text style={{ color: colors.accent, fontWeight: '700', textAlign: 'left' }}>＋ {nl ? 'Nieuw gesprek' : 'New conversation'}</Text>
      </Pressable>
    </View>
    <ResourceStatus loading={history.loading} refreshing={history.refreshing} failed={Boolean(history.error)} received={history.ready} updatedAt={history.updatedAt}/>
    {error || history.error ? <Pressable onPress={() => void history.refresh()}><Text style={{ color: colors.danger }}>{error || (nl ? 'Gesprekken laden mislukt. Tik om opnieuw te proberen.' : 'Unable to load conversations. Tap to retry.')}</Text></Pressable> : null}
    {!history.loading && !history.error && history.data.length === 0 ? <Text style={{ color: colors.textDim }}>{nl ? 'Nog geen opgeslagen gesprekken.' : 'No saved conversations yet.'}</Text> : null}
    {(Array.isArray(history.data) ? history.data : []).map(item => <Pressable key={item.id} disabled={Boolean(opening)} accessibilityRole="button" accessibilityState={{ selected: item.id === sessionId }} onPress={() => void select(item.id)}
      style={[styles.row, { borderBottomColor: colors.borderSubtle, backgroundColor: colors.surface }]}>
      <Feather name="message-circle" size={20} color={item.id === sessionId ? colors.accent : colors.textDim} />
      <View style={styles.copy}>
        <Text numberOfLines={2} style={[styles.title, { color: colors.text }]}>{item.title || 'CFO'}</Text>
        <Text style={[styles.date, { color: colors.textDim }]}>{new Date(item.updated_at).toLocaleString(language === 'nl' ? 'nl-NL' : language === 'de' ? 'de-DE' : 'en-US')}</Text>
      </View>
      <View style={styles.trailing}>{opening === item.id ? <ActivityIndicator color={colors.accent} /> : <Feather name="chevron-right" size={18} color={colors.textDim} />}</View>
    </Pressable>)}
  </View>;
}

const styles = StyleSheet.create({
  section: { alignSelf: 'stretch', minWidth: 0, gap: 8 },
  header: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', justifyContent: 'space-between', columnGap: 12 },
  heading: { fontSize: 17, fontWeight: '700', flexShrink: 1, textAlign: 'left' },
  newButton: { minHeight: 44, justifyContent: 'center' },
  row: { alignSelf: 'stretch', minWidth: 0, minHeight: 68, flexDirection: 'row', alignItems: 'center', gap: 12, borderBottomWidth: 1, paddingVertical: 14 },
  copy: { flex: 1, minWidth: 0, gap: 5, alignItems: 'stretch' },
  title: { fontSize: 15, lineHeight: 21, fontWeight: '600', textAlign: 'left' },
  date: { fontSize: 12, lineHeight: 18, textAlign: 'left' },
  trailing: { width: 20, alignItems: 'center', justifyContent: 'center' },
});
