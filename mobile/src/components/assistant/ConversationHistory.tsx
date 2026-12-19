import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { useIsFocused } from '@react-navigation/native';
import { useFinnOverlay } from '../../contexts/FinnOverlayContext';
import { useAnalysisResource } from '../../hooks/useAnalysisResource';
import { assistantApi, type FinnV2Conversation } from '../../services/tradamindApi';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';

export function ConversationHistory() {
  const { appearance, language } = useAppPreferences(); const colors = preferenceColors(appearance); const nl = language === 'nl';
  const { openConversation, newConversation, openFinn, sessionId } = useFinnOverlay();
  const focused = useIsFocused();
  const fetcher = useCallback(() => assistantApi.v2Conversations(), []);
  const history = useAnalysisResource<FinnV2Conversation[]>({ resourceKey: 'conversations', fetcher, fallbackData: [] });
  const [opening, setOpening] = useState<string | null>(null); const [error, setError] = useState('');
  const mounted = useRef(true); const lock = useRef(false);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  const refreshRef = useRef(history.refresh); refreshRef.current = history.refresh;
  useEffect(() => { if (focused) void refreshRef.current(); }, [focused, sessionId]); // refresh after a conversation was created
  async function select(id: string) {
    if (lock.current) return; lock.current = true; setOpening(id); setError('');
    try { await openConversation(id); } catch { if (mounted.current) setError(nl ? 'Gesprek kon niet worden geopend.' : 'Conversation could not be opened.'); }
    finally { lock.current = false; if (mounted.current) setOpening(null); }
  }
  return <View style={{ gap: 12 }}>
    <Text style={{ color: colors.text, fontSize: 20, fontWeight: '700' }}>{nl ? 'Je gesprekken' : language === 'de' ? 'Deine Gespräche' : 'Your conversations'}</Text>
    <Pressable disabled={Boolean(opening)} accessibilityRole="button" onPress={() => { newConversation(); openFinn({ source: 'new-conversation', symbol: null, quoteCurrency: null }); }} style={{ minHeight: 44, justifyContent: 'center' }}><Text style={{ color: colors.accent, fontWeight: '700' }}>＋ {nl ? 'Nieuw gesprek' : 'New conversation'}</Text></Pressable>
    {history.loading ? <ActivityIndicator /> : null}
    {error || history.error ? <Pressable onPress={() => void history.refresh()}><Text style={{ color: colors.danger }}>{error || (nl ? 'Gesprekken laden mislukt. Tik om opnieuw te proberen.' : 'Unable to load conversations. Tap to retry.')}</Text></Pressable> : null}
    {!history.loading && !history.error && history.data.length === 0 ? <Text style={{ color: colors.textDim }}>{nl ? 'Nog geen opgeslagen gesprekken.' : 'No saved conversations yet.'}</Text> : null}
    {(Array.isArray(history.data) ? history.data : []).map(item => <Pressable key={item.id} disabled={Boolean(opening)} accessibilityRole="button" accessibilityState={{ selected: item.id === sessionId }} onPress={() => void select(item.id)}
      style={{ minHeight: 56, borderWidth: 1, borderColor: item.id === sessionId ? colors.accent : colors.border, backgroundColor: colors.surface, borderRadius: 16, padding: 14, gap: 5 }}>
      <Text numberOfLines={2} style={{ color: colors.text, fontWeight: '600' }}>{item.title || 'CFO'}</Text>
      <Text style={{ color: colors.textDim, fontSize: 12 }}>{new Date(item.updated_at).toLocaleString(language === 'nl' ? 'nl-NL' : language === 'de' ? 'de-DE' : 'en-US')}</Text>
      {opening === item.id ? <ActivityIndicator /> : null}
    </Pressable>)}
  </View>;
}
