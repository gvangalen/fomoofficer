import { Feather } from '@expo/vector-icons';
import { useNavigation, type NavigationProp } from '@react-navigation/native';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { ScreenContainer } from '../components/layout/ScreenContainer';
import { ConversationHistory } from '../components/assistant/ConversationHistory';
import { FinnCoachFeedCard } from '../components/workspace/FinnCoachFeedCard';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import type { MainTabParamList } from '../navigation/MainTabNavigator';

export function CFOScreen() {
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const navigation = useNavigation<NavigationProp<MainTabParamList>>();
  const copy = language === 'nl'
    ? { sub: 'Updates en rapporten', trading: 'Traderapport', tradingHint: 'Markt, portefeuille en beslissingen', reflection: 'Reflectierapport', reflectionHint: 'Afgesloten trades en lessen' }
    : language === 'de'
      ? { sub: 'Updates und Berichte', trading: 'Tradingbericht', tradingHint: 'Markt, Portfolio und Entscheidungen', reflection: 'Reflexionsbericht', reflectionHint: 'Geschlossene Trades und Lehren' }
      : { sub: 'Updates and reports', trading: 'Trading report', tradingHint: 'Market, portfolio and decisions', reflection: 'Reflection report', reflectionHint: 'Closed trades and lessons' };
  const reports = [
    { section: 'reports' as const, label: copy.trading, hint: copy.tradingHint, icon: 'bar-chart-2' as const },
    { section: 'reviews' as const, label: copy.reflection, hint: copy.reflectionHint, icon: 'book-open' as const },
  ];
  return <ScreenContainer>
    <View style={styles.page}>
      <Text accessibilityRole="header" style={[styles.title, { color: colors.text }]}>CFO</Text>
      <Text style={[styles.subtitle, { color: colors.textDim }]}>{copy.sub}</Text>
      <View style={[styles.reports, { borderColor: colors.borderStrong, backgroundColor: colors.surface }]}>
        {reports.map((report, index) => <Pressable key={report.section} onPress={() => navigation.navigate('Report', { section: report.section, tradeReviewId: undefined, reportDate: undefined, reportType: undefined, symbol: undefined, notificationType: undefined })} accessibilityRole="button" accessibilityLabel={report.label} style={[styles.report, index > 0 && { borderTopWidth: 1, borderTopColor: colors.borderSubtle }]}>
          <Feather name={report.icon} size={21} color={colors.accent}/>
          <View style={styles.reportCopy}><Text style={[styles.reportText, { color: colors.text }]}>{report.label}</Text><Text style={[styles.hint, { color: colors.textDim }]}>{report.hint}</Text></View>
          <Feather name="chevron-right" size={18} color={colors.textDim}/>
        </Pressable>)}
      </View>
      <FinnCoachFeedCard />
      <ConversationHistory />
    </View>
  </ScreenContainer>;
}
const styles = StyleSheet.create({
  page: { padding: 0, gap: 16 },
  title: { fontSize: 24, lineHeight: 32, fontWeight: '700', letterSpacing: -1 },
  subtitle: { fontSize: 14, lineHeight: 21 },
  reports: { borderWidth: 1, borderRadius: 16, paddingHorizontal: 12 },
  report: { minHeight: 72, paddingVertical: 12, flexDirection: 'row', alignItems: 'center', gap: 12 },
  reportCopy: { flex: 1, minWidth: 0, gap: 3 },
  reportText: { fontSize: 16, lineHeight: 22, fontWeight: '600' },
  hint: { fontSize: 12, lineHeight: 18 },
});
