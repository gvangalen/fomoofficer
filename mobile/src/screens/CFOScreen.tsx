import { Feather } from '@expo/vector-icons';
import { useNavigation, type NavigationProp } from '@react-navigation/native';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { ScreenContainer } from '../components/layout/ScreenContainer';
import { ConversationHistory } from '../components/assistant/ConversationHistory';
import { FinnCoachFeedCard } from '../components/workspace/FinnCoachFeedCard';
import { useFinnOverlay } from '../contexts/FinnOverlayContext';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import type { MainTabParamList } from '../navigation/MainTabNavigator';

export function CFOScreen() {
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const { openFinn, isOpen } = useFinnOverlay();
  const navigation = useNavigation<NavigationProp<MainTabParamList>>();
  const copy = language === 'nl' ? { sub: 'Jouw financiële overzicht', updates: 'Updates', chat: 'Gesprek', reports: 'Bekijk je rapporten' } : language === 'de' ? { sub: 'Dein Finanzüberblick', updates: 'Updates', chat: 'Gespräch', reports: 'Berichte ansehen' } : { sub: 'Your financial overview', updates: 'Updates', chat: 'Conversation', reports: 'View your reports' };
  const openChat = () => openFinn({ source: 'cfo-tab', symbol: null, quoteCurrency: null });
  return <ScreenContainer>
    <View style={styles.page}>
      <Text accessibilityRole="header" style={[styles.title, { color: colors.text }]}>CFO</Text>
      <Text style={[styles.subtitle, { color: colors.textDim }]}>{copy.sub}</Text>
      <Pressable onPress={() => navigation.navigate('Report')} accessibilityRole="button" style={[styles.report, { borderColor: colors.borderSubtle }]}><Feather name="file-text" size={21} color={colors.accent} /><Text style={[styles.reportText, { color: colors.text }]}>{copy.reports}</Text><Feather name="chevron-right" size={20} color={colors.textDim} /></Pressable>
      <View style={[styles.tabs, { backgroundColor: colors.surfaceMuted }]}>
        <View style={[styles.tab, { backgroundColor: colors.accent }]}><Text style={styles.activeLabel}>{copy.updates}</Text></View>
        <Pressable onPress={openChat} accessibilityRole="button" accessibilityState={{ expanded: isOpen }} style={styles.tab}><Text style={[styles.tabLabel, { color: colors.text }]}>{copy.chat}</Text></Pressable>
      </View>
      <FinnCoachFeedCard />
      <ConversationHistory />
    </View>
  </ScreenContainer>;
}
const styles = StyleSheet.create({ page: { padding: 0, gap: 18 }, title: { fontSize: 24, lineHeight: 32, fontWeight: '700', letterSpacing: -1 }, subtitle: { fontSize: 14, lineHeight: 21 }, tabs: { flexDirection: 'row', padding: 4, borderRadius: 12 }, tab: { flex: 1, minHeight: 44, justifyContent: 'center', alignItems: 'center', borderRadius: 9 }, activeLabel: { color: '#fff', fontSize: 15, fontWeight: '700' }, tabLabel: { fontSize: 15, fontWeight: '700' }, report: { borderTopWidth: 1, borderBottomWidth: 1, paddingVertical: 18, flexDirection: 'row', alignItems: 'center', gap: 12 }, reportText: { flex: 1, fontSize: 16, fontWeight: '600' } });
