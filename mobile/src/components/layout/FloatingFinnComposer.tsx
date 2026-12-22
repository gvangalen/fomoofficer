import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { useMobileChrome } from '../../hooks/useMobileChrome';
import { useWorkspaceLayout } from '../../hooks/useWorkspaceLayout';

import { useIntelligenceContext } from '../../contexts/ActiveIntelligenceContext';
import { useFinnOverlay } from '../../contexts/FinnOverlayContext';
import { GlassBackdrop } from './GlassBackdrop';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { triggerHaptic } from '../../utils/haptics';

export function FloatingFinnComposer() {
  const chrome = useMobileChrome();
  const layout = useWorkspaceLayout();
  const { language, appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const { context } = useIntelligenceContext();
  const neutral = ['Portfolio', 'CFO', 'Settings', 'Reflection'].includes(context.screen || '');
  const { openFinn, isOpen } = useFinnOverlay();
  if (isOpen || chrome.keyboardVisible) return null;
  return <View pointerEvents="box-none" style={[styles.wrap, { bottom: chrome.composerBottom, left: layout.dockInset, right: layout.dockInset }]}>
    <Pressable accessibilityRole="button" accessibilityLabel={language === 'nl' ? 'Open CFO-chat' : language === 'de' ? 'CFO-Chat öffnen' : 'Open CFO chat'}
      onPress={async () => {
        await triggerHaptic('selection');
        openFinn({ prefill: '', source: 'floating-composer', focusInput: true, symbol: neutral ? null : context.asset, quoteCurrency: neutral ? null : context.quoteCurrency });
      }} style={({ pressed }) => [styles.pill, { minHeight: chrome.composerHeight }, pressed && styles.pressed]}>
      <GlassBackdrop />
      <Feather accessible={false} name="message-circle" size={22} color={colors.text} />
      <Text numberOfLines={1} style={[styles.label, { color: colors.textMuted }]}>{language === 'nl' ? 'Stel een vraag aan CFO…' : language === 'de' ? 'Frag CFO…' : 'Ask CFO…'}</Text>
      <View style={[styles.openIcon, { backgroundColor: colors.accent }]}><Feather accessible={false} name="chevron-right" size={21} color="#FFFFFF" /></View>
    </Pressable>
  </View>;
}

const styles = StyleSheet.create({
  wrap: { position: 'absolute', left: 12, right: 12 },
  pill: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 12, minHeight: 56,
    paddingLeft: 18, paddingRight: 10, borderRadius: 16, overflow: 'hidden', borderWidth: 1, borderColor: 'rgba(148,163,184,0.25)', shadowColor: '#0F172A',
    shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.08, shadowRadius: 10, elevation: 5 },
  label: { flex: 1, fontSize: 15, fontWeight: '500' },
  openIcon: { width: 36, height: 36, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  pressed: { opacity: 0.85 },
});
