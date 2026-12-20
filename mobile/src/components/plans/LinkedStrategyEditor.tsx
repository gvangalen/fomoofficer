import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { mobilePlanApi, type SavedPlanRecord } from '../../services/mobilePlanApi';
import { SavedPlanEditor } from './SavedPlanEditor';

type Props = {
  setupId: number;
  symbol: string;
  mode: 'edit' | 'create';
  expectedStrategyId?: number;
  onSavingChange: (saving: boolean) => void;
  onSaved: () => void;
  onClose: () => void;
};

// Re-read the selected owned strategy ID and its parent before editing.
// A failed lookup must never be treated as an absent strategy.
export function LinkedStrategyEditor({ setupId, symbol, mode, expectedStrategyId, onSavingChange, onSaved, onClose }: Props) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [record, setRecord] = useState<SavedPlanRecord | undefined>();
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let canceled = false;
    setLoading(true);
    setError('');
    setRecord(undefined);
    (async () => {
      try {
        if (mode === 'edit' && (!Number.isSafeInteger(expectedStrategyId) || !expectedStrategyId || expectedStrategyId < 1)) throw new Error('Ongeldige strategie. Vernieuw eerst je plannen.');
        if (mode === 'create' && expectedStrategyId !== undefined) throw new Error('Ongeldige strategiekeuze.');
        const setup = await mobilePlanApi.setup(setupId);
        if (setup.id !== setupId) throw new Error('De setup is niet meer beschikbaar.');
        const result = mode === 'edit' ? (await mobilePlanApi.fullStrategies()).find(row => row.id === expectedStrategyId) : undefined;
        if (mode === 'edit' && (!result || result.setup_id !== setupId)) {
          throw new Error('De strategiekoppeling is gewijzigd. Vernieuw eerst je plannen.');
        }
        if (!canceled) setRecord(result || undefined);
      } catch (failure) {
        if (!canceled) setError(failure instanceof Error ? failure.message : 'Strategie laden mislukt.');
      } finally {
        if (!canceled) setLoading(false);
      }
    })();
    return () => { canceled = true; };
  }, [setupId, mode, expectedStrategyId, attempt]);
  if (loading) return <ActivityIndicator color={colors.accent} />;
  if (error) return <View style={{ gap: 12 }}>
    <Text accessibilityRole="alert" style={{ color: colors.danger }}>{error}</Text>
    <Pressable accessibilityRole="button" onPress={() => setAttempt(value => value + 1)} style={{ minHeight: 44, justifyContent: 'center' }}><Text style={{ color: colors.accent }}>Opnieuw laden</Text></Pressable>
  </View>;
  return <SavedPlanEditor kind="strategy" setupId={setupId} symbol={symbol} strategy={record} lockSetup onSavingChange={onSavingChange} onSaved={onSaved} onClose={onClose} />;
}
