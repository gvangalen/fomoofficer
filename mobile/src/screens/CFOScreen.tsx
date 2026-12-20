import { useFocusEffect, useNavigation, useRoute, type NavigationProp, type RouteProp } from '@react-navigation/native';
import { useCallback, useEffect, useState } from 'react';
import { Keyboard, Pressable, StyleSheet, Text, View } from 'react-native';
import { ScreenContainer } from '../components/layout/ScreenContainer';
import { ConversationHistory } from '../components/assistant/ConversationHistory';
import { FinnCoachFeedCard } from '../components/workspace/FinnCoachFeedCard';
import { useIntelligenceContext } from '../contexts/ActiveIntelligenceContext';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import type { MainTabParamList } from '../navigation/MainTabNavigator';
import { ReportScreen } from './ReportScreen';

type CFOView = 'feed' | 'reports' | 'reviews';
export function CFOScreen() {
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const navigation = useNavigation<NavigationProp<MainTabParamList>>();
  const route = useRoute<RouteProp<MainTabParamList, 'CFO'>>();
  const initialView: CFOView = route.params?.section === 'reviews' ? 'reviews' : route.params?.section === 'reports' ? 'reports' : route.params?.tradeReviewId ? 'reviews' : route.params?.reportDate || route.params?.reportType ? 'reports' : 'feed';
  const [view, setView] = useState<CFOView>(initialView);
  const [reportsVisited, setReportsVisited] = useState(initialView !== 'feed');
  const [reportSection, setReportSection] = useState<'reports' | 'reviews'>(initialView === 'reviews' ? 'reviews' : 'reports');
  const { context, updateContext } = useIntelligenceContext();
  useFocusEffect(useCallback(() => {
    const screen = view === 'feed' ? 'CFO' : 'Reflection';
    if (context.screen !== screen || context.page !== screen || context.page_type !== screen) updateContext({ screen });
  }, [context.screen, context.page, context.page_type, updateContext, view]));
  const requestedSection = route.params?.section;
  useEffect(() => {
    if (requestedSection !== 'reports' && requestedSection !== 'reviews') return;
    Keyboard.dismiss();
    setView(requestedSection); setReportSection(requestedSection); setReportsVisited(true);
    navigation.setParams({ section: undefined });
  }, [navigation, requestedSection]);
  const selectView = (next: CFOView) => {
    Keyboard.dismiss();
    setView(next);
    if (next !== 'feed') { setReportSection(next); setReportsVisited(true); }
  };
  const tabs: { key: CFOView; label: string }[] = [
    { key: 'feed', label: 'Feed' },
    { key: 'reports', label: language === 'nl' ? 'Traderapport' : language === 'de' ? 'Trading' : 'Trading report' },
    { key: 'reviews', label: language === 'nl' ? 'Reflectie' : language === 'de' ? 'Reflexion' : 'Reflection' },
  ];
  return <View style={{ flex: 1, backgroundColor: colors.background }}>
    <View style={[styles.tabs, { borderBottomColor: colors.border, backgroundColor: colors.surface }]}>
      {tabs.map(tab => <Pressable key={tab.key} accessibilityRole="tab" accessibilityLabel={tab.label} accessibilityState={{ selected: view === tab.key }} onPress={() => selectView(tab.key)} style={[styles.tab, { borderBottomColor: view === tab.key ? colors.accent : 'transparent' }]}><Text style={{ color: view === tab.key ? colors.accent : colors.textDim, fontSize: 13, lineHeight: 18, fontWeight: '600', textAlign: 'center', flexShrink: 1 }}>{tab.label}</Text></Pressable>)}
    </View>
    <View style={{ flex: 1, display: view === 'feed' ? 'flex' : 'none' }}>
      <ScreenContainer>
        <View style={styles.page}>
          <Text accessibilityRole="header" style={[styles.title, { color: colors.text }]}>CFO</Text>
          <FinnCoachFeedCard visible={view === 'feed'} />
          <ConversationHistory visible={view === 'feed'} />
        </View>
      </ScreenContainer>
    </View>
    {reportsVisited ? <View style={{ flex: 1, display: view === 'feed' ? 'none' : 'flex' }}><ReportScreen section={reportSection}/></View> : null}
  </View>;
}
const styles = StyleSheet.create({
  page: { padding: 0, gap: 16 },
  title: { fontSize: 24, lineHeight: 32, fontWeight: '700', letterSpacing: -1 },
  tabs: { flexDirection: 'row', paddingHorizontal: 12, paddingTop: 4, borderBottomWidth: 1 },
  tab: { flex: 1, minWidth: 0, minHeight: 44, paddingHorizontal: 4, paddingVertical: 8, justifyContent: 'center', alignItems: 'center', borderBottomWidth: 2 },
});
