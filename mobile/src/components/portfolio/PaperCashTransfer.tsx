import { useEffect, useRef, useState } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';
import { useAuth } from '../../auth/AuthProvider';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { apiClient } from '../../services/apiClient';
import { createPaperTransferController, PAPER_TRANSFER_CONFIRM, paperTransferAmount, paperTransferBots, type PaperCashBot, type PaperTransferDraft, validatePaperTransfer } from '../../services/paperCashTransfer';

type Props = { environment: 'paper' | 'live'; summaryEnvironment: string | null; summaryOwnerId: number | null; bots: PaperCashBot[]; onSaved: () => void };
const emptyDraft: PaperTransferDraft = { source: null, target: null, amount: '', confirmed: false };
export function PaperCashTransfer({ environment, summaryEnvironment, summaryOwnerId, bots, onSaved }: Props) {
  const { user } = useAuth(); const { appearance } = useAppPreferences(); const colors = preferenceColors(appearance);
  const ownerId = user?.id ?? null;
  const [draft, setDraft] = useState<PaperTransferDraft>(emptyDraft); const [busy, setBusy] = useState(false); const [error, setError] = useState(''); const [success, setSuccess] = useState(false);
  const submitLock = useRef(false);
  const controller = useRef<{ ownerId: number; value: ReturnType<typeof createPaperTransferController> } | null>(null);
  if (ownerId !== null && controller.current?.ownerId !== ownerId) controller.current = { ownerId, value: createPaperTransferController(ownerId, (path, payload) => apiClient.post(path, payload)) };
  const current = useRef({ ownerId, environment }); current.current = { ownerId, environment };
  const mounted = useRef(true); useEffect(() => { mounted.current = true; return () => { mounted.current = false; }; }, []);
  useEffect(() => { setDraft(emptyDraft); setError(''); setSuccess(false); }, [ownerId]);
  useEffect(() => { setDraft(value => ({ ...value, confirmed: false })); }, [environment]);
  const context = { ownerId, summaryOwnerId, environment, summaryEnvironment, bots }; const choices = paperTransferBots(context);
  if (environment !== 'paper' || choices.length < 2) return null;
  const source = choices.find(bot => bot.bot_id === draft.source); const amount = paperTransferAmount(draft.amount);
  const money = (value: number | null) => typeof value === 'number' && Number.isFinite(value) ? new Intl.NumberFormat('nl-NL', { style: 'currency', currency: 'EUR' }).format(value) : 'Kas onbekend';
  let valid = false; try { validatePaperTransfer(context, draft); valid = true; } catch { /* Invalid drafts cannot submit. */ }
  function update(change: Partial<PaperTransferDraft>) {
    if (submitLock.current || busy) return;
    const next = { ...draft, ...change, confirmed: false };
    if (controller.current && !controller.current.value.changed(next)) return;
    setDraft(next); setError(''); setSuccess(false);
  }
  async function submit() {
    const operation = controller.current; if (!operation || busy || submitLock.current) return;
    submitLock.current = true;
    const scope = { ownerId, environment }; setBusy(true); setError(''); setSuccess(false);
    try {
      // Validate against the latest rendered account and environment immediately before transport.
      if (current.current.ownerId !== scope.ownerId || current.current.environment !== 'paper') throw new Error('Laad de Paper-portefeuille opnieuw.');
      await operation.value.submit(context, draft);
      if (mounted.current && current.current.ownerId === scope.ownerId) { setDraft(emptyDraft); setSuccess(true); if (current.current.environment === 'paper') onSaved(); }
    } catch (e) { if (mounted.current && current.current.ownerId === scope.ownerId) setError(e instanceof Error ? e.message : 'De Paper-overboeking is niet gelukt.'); }
    finally { submitLock.current = false; if (mounted.current && current.current.ownerId === scope.ownerId) setBusy(false); }
  }
  const choose = (key: 'source' | 'target', label: string) => <View style={{ gap: 8 }}><Text style={{ color: colors.text, fontWeight: '600' }}>{label}</Text>{choices.filter(bot => key === 'target' ? bot.bot_id !== draft.source : typeof bot.cash_eur === 'number' && Number.isFinite(bot.cash_eur) && bot.cash_eur > 0).map(bot => <Pressable key={bot.bot_id} disabled={busy} accessibilityRole="radio" accessibilityState={{ checked: draft[key] === bot.bot_id, disabled: busy }} onPress={() => update(key === 'source' ? { source: bot.bot_id, target: draft.target === bot.bot_id ? null : draft.target } : { target: bot.bot_id })} style={{ padding: 12, borderWidth: 1, borderRadius: 12, borderColor: draft[key] === bot.bot_id ? colors.accent : colors.border, backgroundColor: colors.surfaceMuted }}><Text style={{ color: colors.text }}>{draft[key] === bot.bot_id ? '● ' : '○ '}{bot.name || `Bot #${bot.bot_id}`} · {money(bot.cash_eur)}</Text></Pressable>)}</View>;
  return <View style={{ gap: 14, padding: 18, borderWidth: 1, borderColor: colors.border, borderRadius: 18, backgroundColor: colors.surface }}>
    <Text style={{ color: colors.text, fontSize: 18, fontWeight: '700' }}>Bestaande Paper-kas overboeken</Text>
    <Text style={{ color: colors.textMuted }}>Verplaats virtuele euro’s tussen je Paper-bots. De totale Paper-kas wordt niet verhoogd en botbudgetten blijven gelijk.</Text>
    {choose('source', 'Van bot')}{choose('target', 'Naar bot')}
    <Text style={{ color: colors.text }}>Bedrag (€)</Text><TextInput accessibilityLabel="Bedrag in euro" editable={!busy} value={draft.amount} maxLength={16} onChangeText={value => update({ amount: value })} keyboardType="decimal-pad" placeholder="0,00" placeholderTextColor={colors.textDim} style={{ color: colors.text, padding: 12, borderWidth: 1, borderRadius: 12, borderColor: colors.borderStrong }} />
    {source && amount !== null ? <Text style={{ color: colors.textMuted }}>Kas bij bronbot na overboeking: {typeof source.cash_eur === 'number' && Number.isFinite(source.cash_eur) && amount <= source.cash_eur ? money(source.cash_eur - amount) : 'Onbekend of onvoldoende kas'}</Text> : null}
    {!choices.some(bot => typeof bot.cash_eur === 'number' && Number.isFinite(bot.cash_eur) && bot.cash_eur > 0) ? <Text style={{ color: colors.textMuted }}>Geen bronbot met bekende beschikbare Paper-kas. Ververs de portefeuille.</Text> : null}
    <Pressable disabled={busy} accessibilityRole="checkbox" accessibilityState={{ checked: draft.confirmed, disabled: busy }} onPress={() => setDraft(value => ({ ...value, confirmed: !value.confirmed }))} style={{ flexDirection: 'row', gap: 10, paddingVertical: 8 }}><Text style={{ color: colors.text }}>{draft.confirmed ? '☑' : '☐'}</Text><Text style={{ color: colors.text, flex: 1 }}>{PAPER_TRANSFER_CONFIRM}</Text></Pressable>
    {error ? <Text accessibilityRole="alert" style={{ color: colors.danger }}>{error} Bij opnieuw proberen blijft dezelfde overboekingscode behouden.</Text> : null}
    {success ? <Text accessibilityRole="alert" style={{ color: colors.text }}>Paper-kas overgeboekt.</Text> : null}
    <Pressable accessibilityRole="button" disabled={busy || !valid} onPress={() => void submit()} style={{ opacity: busy || !valid ? 0.5 : 1, borderRadius: 12, backgroundColor: colors.accent, padding: 14 }}><Text style={{ color: '#FFF', fontWeight: '700', textAlign: 'center' }}>{busy ? 'Overboeken…' : 'Paper-kas overboeken'}</Text></Pressable>
  </View>;
}
