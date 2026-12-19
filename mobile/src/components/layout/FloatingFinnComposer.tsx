import { Pressable, StyleSheet, Text, View } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useIntelligenceContext } from '../../contexts/ActiveIntelligenceContext';
import { useFinnOverlay } from '../../contexts/FinnOverlayContext';
import { GlassBackdrop } from './GlassBackdrop';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { triggerHaptic } from '../../utils/haptics';

export function FloatingFinnComposer() {
  const insets = useSafeAreaInsets();
  const { language, appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const { context } = useIntelligenceContext();
  const neutral = ['Portfolio', 'CFO', 'Settings', 'Reflection'].includes(context.screen || '');
  const { openFinn, isOpen } = useFinnOverlay();
  if (isOpen) return null;
  return <View pointerEvents="box-none" style={[styles.wrap, { bottom: 80 + Math.max(insets.bottom, 12) }]}>
    <Pressable accessibilityRole="button" accessibilityLabel={language === 'nl' ? 'Open CFO-chat' : language === 'de' ? 'CFO-Chat öffnen' : 'Open CFO chat'}
      onPress={async () => {
        await triggerHaptic('selection');
        openFinn({ prefill: '', source: 'floating-composer', symbol: neutral ? null : context.asset, quoteCurrency: neutral ? null : context.quoteCurrency });
      }} style={({ pressed }) => [styles.pill, pressed && styles.pressed]}>
      <GlassBackdrop />
      <Feather name="message-circle" size={19} color={colors.text} />
      <Text style={[styles.label, { color: colors.text }]}>CFO</Text>
    </Pressable>
  </View>;
}

const styles = StyleSheet.create({
  wrap: { position: 'absolute', right: 20 },
  pill: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, minHeight: 46,
    paddingHorizontal: 17, borderRadius: 26, overflow: 'hidden', borderWidth: 1, borderColor: 'rgba(148,163,184,0.25)', shadowColor: '#0F172A',
    shadowOffset: { width: 0, height: 4 }, shadowOpacity: 0.2, shadowRadius: 10, elevation: 5 },
  label: { color: '#FFFFFF', fontSize: 13, fontWeight: '700' },
  pressed: { opacity: 0.85 },
});
