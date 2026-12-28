import { BlurView } from 'expo-blur';
import { useEffect, useState } from 'react';
import { AccessibilityInfo, Platform, StyleSheet, View } from 'react-native';

import { useAppPreferences } from '../../preferences/AppPreferencesProvider';

/** Decorative only: never intercept text input or navigation touches. */
export function GlassBackdrop() {
  const { appearance } = useAppPreferences();
  const dark = appearance !== 'light';
  // Start opaque until the accessibility preference is known.
  const [reduceTransparency, setReduceTransparency] = useState(true);
  useEffect(() => {
    if (Platform.OS !== 'ios' || typeof AccessibilityInfo.isReduceTransparencyEnabled !== 'function') return;
    let active = true;
    void AccessibilityInfo.isReduceTransparencyEnabled().then((value) => {
      if (active) setReduceTransparency(value);
    }).catch(() => {});
    const subscription = AccessibilityInfo.addEventListener('reduceTransparencyChanged', setReduceTransparency);
    return () => { active = false; subscription.remove(); };
  }, []);
  const opaque = reduceTransparency || Platform.OS === 'android';
  return <View pointerEvents="none" accessible={false} style={StyleSheet.absoluteFill}>
    {!opaque ? <BlurView tint={dark ? 'systemThinMaterialDark' : 'systemThinMaterialLight'} intensity={80} style={StyleSheet.absoluteFill} /> : null}
    <View style={[StyleSheet.absoluteFill, { backgroundColor: opaque
      ? dark ? '#172033' : '#F4F7FA'
      : dark ? 'rgba(20,30,48,0.55)' : 'rgba(255,255,255,0.46)' }]} />
    <View style={[styles.highlight, { backgroundColor: dark ? 'rgba(255,255,255,0.15)' : 'rgba(255,255,255,0.95)' }]} />
  </View>;
}

const styles = StyleSheet.create({
  highlight: { position: 'absolute', top: 0, left: 18, right: 18, height: 1 },
});
