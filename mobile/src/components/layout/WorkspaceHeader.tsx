import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BrandMark } from '../assets/BrandMark';
import { useAuth } from '../../auth/AuthProvider';
import type { MainTabParamList } from '../../navigation/MainTabNavigator';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { translate, type TranslationKey } from '../../i18n';

type WorkspaceHeaderProps = {
  routeName: keyof MainTabParamList;
  onOpenProfile: () => void;
  onBackToCFO?: () => void;
};

const ROUTE_LABELS: Record<keyof MainTabParamList, TranslationKey | null> = {
  Admin: 'workspace.settings',
  Watchlist: 'workspace.analysis', Setup: 'workspace.myPlan', Automation: 'workspace.automation',
  Portfolio: 'workspace.portfolio', Strategy: 'workspace.myPlan', Report: 'workspace.reflection', Settings: 'workspace.settings', CFO: null,
};

export function WorkspaceHeader({ routeName, onOpenProfile, onBackToCFO }: WorkspaceHeaderProps) {
  const insets = useSafeAreaInsets();
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const { user } = useAuth();
  const labelKey = ROUTE_LABELS[routeName];
  const label = routeName === 'Report' ? language === 'nl' ? 'Rapporten' : language === 'de' ? 'Berichte' : 'Reports' : routeName === 'Automation' ? 'Bots' : routeName === 'Admin' ? 'Beheer' : routeName === 'Strategy' ? language === 'nl' ? 'Strategieën' : language === 'de' ? 'Strategien' : 'Strategies' : labelKey ? translate(language, labelKey) : 'CFO';
  const initials = userInitials(user?.first_name, user?.last_name, user?.email);
  return <View style={[styles.container, { paddingTop: insets.top, backgroundColor: colors.surface, borderBottomColor: colors.border }]}>
    <View style={styles.row}>
      {onBackToCFO ? <Pressable onPress={onBackToCFO} accessibilityRole="button" accessibilityLabel={language === 'nl' ? 'Terug naar CFO-overzicht' : language === 'de' ? 'Zurück zur CFO-Übersicht' : 'Back to CFO overview'} style={({ pressed }) => [styles.backButton, pressed && styles.pressed]}><Feather accessible={false} name="chevron-left" size={22} color={colors.text}/><Text style={{ color: colors.text, fontSize: 14, fontWeight: '600' }}>CFO</Text></Pressable> : <BrandMark size={36} color={colors.text}/>}
      <View style={styles.identity}>
        <Text style={[styles.brand, { color: colors.text }]}>Fomo Officer</Text>
        <Text style={[styles.context, { color: colors.textDim }]}>{label}</Text>
      </View>
      <Pressable onPress={onOpenProfile} accessibilityRole="button" accessibilityLabel={translate(language, 'workspace.settings')}
        style={({ pressed }) => [styles.profileButton, pressed && styles.pressed]}>
        <View style={styles.avatar}><Text style={styles.avatarText}>{initials}</Text></View>
      </Pressable>
    </View>
  </View>;
}

function userInitials(firstName?: string | null, lastName?: string | null, email?: string | null) {
  const first = firstName?.trim().charAt(0);
  const last = lastName?.trim().charAt(0);
  if (first || last) return `${first ?? ''}${last ?? ''}`.toUpperCase();
  return (email?.trim().charAt(0) || 'U').toUpperCase();
}

const styles = StyleSheet.create({
  container: { borderBottomWidth: StyleSheet.hairlineWidth, paddingHorizontal: 20 },
  row: { height: 56, flexDirection: 'row', alignItems: 'center', gap: 10 },
  backButton: { minWidth: 44, minHeight: 44, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 2 },
  identity: { flex: 1 },
  logo: { width: 30, height: 30, resizeMode: 'contain' },
  brand: { fontSize: 17, fontWeight: '700', letterSpacing: -0.5 },
  context: { fontSize: 12, marginTop: 1 },
  profileButton: { width: 44, height: 44, alignItems: 'center', justifyContent: 'center' },
  avatar: { width: 34, height: 34, borderRadius: 17, backgroundColor: '#EEF4FF', alignItems: 'center', justifyContent: 'center' },
  avatarText: { color: '#2555BB', fontSize: 14, fontWeight: '700' },
  pressed: { opacity: 0.7 },
});
