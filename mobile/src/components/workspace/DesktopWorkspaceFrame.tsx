import { Feather } from '@expo/vector-icons';
import { useRoute } from '@react-navigation/native';
import { useState, type ReactNode } from 'react';
import { Pressable, Text, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import desktopCopy from './desktopWorkspaceCopy.json';

// Native rendering of FinnWorkspaceShell.jsx's workspace section and WorkspaceSteps.
// Copy is taken from the web dictionaries; content stays in the same page order.
const workflows: Record<string, 'portfolio'|'analysis'|'plan'|'automation'|'reflection'> = {
  Portfolio: 'portfolio', Watchlist: 'analysis', Setup: 'plan', Strategy: 'plan',
  Automation: 'automation', Report: 'reflection',
};
export function DesktopWorkspaceFrame({ children, help }: { children: ReactNode; help?: ReactNode }) {
  const { name } = useRoute();
  // Native pages own their content cards at every width; never add a card around them.
  const [showSteps, setShowSteps] = useState(false);
  const { language, appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const copy = desktopCopy[language as keyof typeof desktopCopy] || desktopCopy.nl;
  const workflow = workflows[name];
  const meta = workflow ? copy.pages[workflow] : null;
  const steps = workflow && workflow !== 'plan' ? copy.steps[workflow] : [];
  return <View style={{ gap: 12 }}>
    {meta && ['Watchlist', 'Setup', 'Strategy'].includes(name) ? <View style={{ gap: 8 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <Text accessibilityRole="header" style={{ flex: 1, minWidth: 0, color: colors.text, fontSize: 24, lineHeight: 32, fontWeight: '700' }}>{name === 'Strategy' ? language === 'nl' ? 'Strategieën' : language === 'de' ? 'Strategien' : 'Strategies' : meta.label}</Text>
        <Pressable accessibilityRole="button" accessibilityLabel={language === 'nl' ? 'Uitleg over deze pagina' : language === 'de' ? 'Informationen zu dieser Seite' : 'About this page'} accessibilityState={{ expanded: showSteps }} onPress={() => setShowSteps(v => !v)} style={{ width: 44, height: 44, alignItems: 'center', justifyContent: 'center' }}><Feather name="info" size={20} color={colors.accent}/></Pressable>
      </View>
      {showSteps ? <View style={{ gap: 8 }}><Text style={{ color: colors.textDim, lineHeight: 21 }}>{meta.description}</Text>{steps.map(step => <Text key={step.label} style={{ color: colors.textDim, lineHeight: 21 }}>{step.label}: {step.description}</Text>)}{help}</View> : null}
    </View> : null}
    {children}
  </View>;
}
