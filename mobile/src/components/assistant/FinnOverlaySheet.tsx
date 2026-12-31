import type { JourneyReply, PlanSelection } from '../../types/assistant';
import { useForegroundSync } from '../../hooks/useForegroundSync';
import { useWorkspaceLayout } from '../../hooks/useWorkspaceLayout';
import { appendConversationSuffix, hasUnseenConversationReview } from '../../services/conversationSync';
import { BrandMark } from '../assets/BrandMark';
import { resolveFinnOverlayScope } from '../../services/finnOverlayScope';
import { Dispatch, SetStateAction, useEffect, useMemo, useRef, useState } from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { Feather } from '@expo/vector-icons';
import { SafeAreaView } from 'react-native-safe-area-context';

import { mobileChatProposalAllowed, mobileProposalSnapshotConfirmable, proposalHasConfirmableReview } from '../../services/proposalReview';
import { GlassBackdrop } from '../layout/GlassBackdrop';
import { theme } from '../../constants/theme';
import { translate } from '../../i18n';
import { useIntelligenceContext } from '../../contexts/ActiveIntelligenceContext';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { mapAssistantEnvelopeToFeedItems } from '../../services/assistantEnvelopeMapper';
import { coachFeedDraftWasEdited } from '../../services/coachFeedDiscussion';
import { assistantApi, turnReceipts } from '../../services/tradamindApi';
import { shouldRemoveAnswerFeedback } from '../../services/answerFeedbackState';
import type { FinnManualTradePlanRecord, FinnV2ProposalSummary } from '../../services/tradamindApi';
import { FinnV2ProposalReviewSheetContent } from '../sheets/SheetContent';
import type { AssistantFeedItem } from '../../types/assistant';
import { triggerHaptic } from '../../utils/haptics';

type FinnOverlaySheetProps = {
  focusInput?: boolean;
  focusSequence?: number;
  initialProposalId?: string;
  contextMetric?: string;
  feedItemId?: string;
  onClose: () => void;
  prefill?: string;
  source?: string;
  symbol?: string | null;
  quoteCurrency?: string | null;
  query: string;
  onQueryChange: Dispatch<SetStateAction<string>>;
  messages: AssistantFeedItem[];
  onMessagesChange: Dispatch<SetStateAction<AssistantFeedItem[]>>;
  synchronize?: boolean;
  sessionId: string | null;
  onSessionIdChange: Dispatch<SetStateAction<string | null>>;
  onNewConversation: () => void;
};

const mountedReceipts = new WeakMap<object, (id?: string, text?: string) => void>();

function renderAssistantText(value: string) {
  return value.split(/(\*\*[^*\n]+\*\*)/g).map((part, index) =>
    part.startsWith('**') && part.endsWith('**')
      ? <Text key={index} style={styles.emphasis}>{part.slice(2, -2)}</Text>
      : part,
  );
}

export function FinnOverlaySheet({ synchronize = false, focusInput = false, focusSequence = 0, initialProposalId, contextMetric, feedItemId, onClose, prefill, source, symbol, quoteCurrency, query, onQueryChange: setQuery, messages, onMessagesChange: setMessages, sessionId, onSessionIdChange: setSessionId, onNewConversation }: FinnOverlaySheetProps) {
  const layout = useWorkspaceLayout();
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const { context } = useIntelligenceContext();
  const [sending, setSending] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [showSavedPlans, setShowSavedPlans] = useState(false);
  const [savedPlans, setSavedPlans] = useState<FinnManualTradePlanRecord[]>([]);
  const [manualPlanProposal, setManualPlanProposal] = useState<FinnV2ProposalSummary | null>(null);
  const [proposalSaving, setProposalSaving] = useState(false);
  const [proposalError, setProposalError] = useState<string | null>(null);
  const [pendingFeedItemId, setPendingFeedItemId] = useState(feedItemId);
  const [feedbackReasonOpenId, setFeedbackReasonOpenId] = useState<string | null>(null);
  const [feedbackSavingId, setFeedbackSavingId] = useState<string | null>(null);
  const [feedbackError, setFeedbackError] = useState<string | null>(null);
  const requestSequence = useRef(0);
  const activeRequest = useRef<AbortController | null>(null);
  const proposalLock = useRef(false);
  const inputRef = useRef<TextInput>(null);
  const syncState = useRef({ sessionId, sending, proposalSaving, manualPlanProposal, feedbackSavingId });
  syncState.current = { sessionId, sending, proposalSaving, manualPlanProposal, feedbackSavingId };
  useForegroundSync(async () => {
    const before = syncState.current;
    if (!before.sessionId || before.sending || before.proposalSaving || before.manualPlanProposal || before.feedbackSavingId) return;
    const sequence = requestSequence.current;
    const detail = await assistantApi.v2ConversationDetail(before.sessionId);
    if (!mounted.current || sequence !== requestSequence.current || syncState.current.sessionId !== before.sessionId
      || syncState.current.sending || syncState.current.proposalSaving || syncState.current.manualPlanProposal || syncState.current.feedbackSavingId) return;
    // Remote proposals are deliberately not turned into local authorizations.
    // Guard only unseen reviews; an old guided turn must not freeze this chat forever.
    if (hasUnseenConversationReview(messages.length, detail.messages)) return;
    const remote: AssistantFeedItem[] = detail.messages.filter(item => item.content?.trim()).map((item, index) => ({
      id: `saved-${index}`, type: 'message', role: item.role, text: item.content, runId: item.run_id, planChoices: item.plan_choices,
      feedbackRating: item.answer_feedback?.rating, feedbackReason: item.answer_feedback?.reason,
    }));
    setMessages(current => current.every(item => item.type === 'message') ? appendConversationSuffix(current, remote) : current);
  }, synchronize && Boolean(sessionId) && !sending && !proposalSaving && !manualPlanProposal, sessionId);

  useEffect(() => {
    if (!focusInput || !focusSequence) return;
    const frame = requestAnimationFrame(() => inputRef.current?.focus());
    return () => cancelAnimationFrame(frame);
  }, [focusInput, focusSequence]);
  const messagesRef = useRef<ScrollView>(null);
  const followLatest = useRef(true);
  const mounted = useRef(true);
  useEffect(() => { mounted.current = true; return () => { mounted.current = false; requestSequence.current += 1; activeRequest.current?.abort(); }; }, []);
  const copy = language === 'nl'
    ? { placeholder: 'Vraag CFO wat dit betekent voor jouw plan...', addAsset: 'Asset toevoegen', addIndicator: 'Indicator toevoegen', addAssetPrompt: 'Help me een asset toe te voegen.', addIndicatorPrompt: 'Help me een indicator toe te voegen.', newConversation: 'Nieuw gesprek', savedPlans: 'Tradeplannen', emptyPlans: 'Nog geen opgeslagen tradeplannen.', noOrder: 'Alleen een plan; geen order.', error: 'CFO kon je vraag niet beantwoorden', retry: 'Opnieuw', working: 'CFO verwerkt je vraag...', stopped: 'Antwoord gestopt.', starters: ['Controleer mijn plan', 'Wat vraagt mijn aandacht?', 'Leg mijn score uit'], prompts: ['Controleer mijn huidige plan.', 'Wat vraagt nu mijn aandacht op basis van mijn plannen?', 'Leg de huidige score voor deze asset uit.'] }
    : language === 'de'
      ? { placeholder: 'Frag CFO, was das für deinen Plan bedeutet...', addAsset: 'Asset hinzufügen', addIndicator: 'Indikator hinzufügen', addAssetPrompt: 'Hilf mir, ein Asset hinzuzufügen.', addIndicatorPrompt: 'Hilf mir, einen Indikator hinzuzufügen.', newConversation: 'Neues Gespräch', savedPlans: 'Handelspläne', emptyPlans: 'Noch keine gespeicherten Handelspläne.', noOrder: 'Nur ein Plan; keine Order.', error: 'CFO konnte deine Frage nicht beantworten', retry: 'Erneut versuchen', working: 'CFO verarbeitet deine Frage...', stopped: 'Antwort gestoppt.', starters: ['Meinen Plan prüfen', 'Was braucht Aufmerksamkeit?', 'Meinen Score erklären'], prompts: ['Prüfe meinen aktuellen Plan.', 'Was braucht jetzt meine Aufmerksamkeit in meinen Plänen?', 'Erkläre den aktuellen Score für dieses Asset.'] }
      : { placeholder: 'Ask CFO what this means for your plan...', addAsset: 'Add asset', addIndicator: 'Add indicator', addAssetPrompt: 'Help me add an asset.', addIndicatorPrompt: 'Help me add an indicator.', newConversation: 'New conversation', savedPlans: 'Trade plans', emptyPlans: 'No saved trade plans yet.', noOrder: 'Plan only; no order.', error: 'CFO could not answer your question', retry: 'Retry', working: 'CFO is working on your question...', stopped: 'Response stopped.', starters: ['Review my plan', 'What needs my attention?', 'Explain my score'], prompts: ['Review my current plan.', 'What needs my attention in my plans now?', 'Explain the current score for this asset.'] };
  const feedbackCopy = language === 'nl'
    ? { up: 'Goed antwoord', down: 'Dit hielp niet', why: 'Wat ging er mis? (optioneel)', wrong_facts: 'Gegevens kloppen niet', too_generic: 'Te algemeen', unclear: 'Onduidelijk', not_relevant: 'Niet relevant', skip: 'Geen reden toevoegen', error: 'Feedback opslaan lukte niet.' }
    : language === 'de'
      ? { up: 'Gute Antwort', down: 'Das half nicht', why: 'Was war falsch? (optional)', wrong_facts: 'Falsche Angaben', too_generic: 'Zu allgemein', unclear: 'Unklar', not_relevant: 'Nicht relevant', skip: 'Keinen Grund angeben', error: 'Feedback konnte nicht gespeichert werden.' }
      : { up: 'Good answer', down: 'This did not help', why: 'What went wrong? (optional)', wrong_facts: 'Incorrect facts', too_generic: 'Too generic', unclear: 'Unclear', not_relevant: 'Not relevant', skip: 'Skip reason', error: 'Could not save feedback.' };

  useEffect(() => {
    if (!feedbackError) return;
    const timer = setTimeout(() => setFeedbackError(null), 4000);
    return () => clearTimeout(timer);
  }, [feedbackError]);

  useEffect(() => {
    if (!showSavedPlans) return;
    let cancelled = false;
    assistantApi.manualTradePlans()
      .then((result) => { if (!cancelled) setSavedPlans(Array.isArray(result.items) ? result.items : []); })
      .catch(() => { if (!cancelled) setSavedPlans([]); });
    return () => { cancelled = true; };
  }, [showSavedPlans]);

  useEffect(() => {
    setPendingFeedItemId(feedItemId);
  }, [feedItemId]);

  const { symbol: activeSymbol, quoteCurrency: activeQuote } = resolveFinnOverlayScope(context, { symbol, quoteCurrency });
  const activeTimeframe = String(context.timeframe || '1D').toUpperCase();
  const activeWorkspace = context.screen || context.page || 'Analysis';
  const workspaceLabels: Record<string, Parameters<typeof translate>[1]> = {
    Analysis: 'workspace.analysis',
    'My Plan': 'workspace.myPlan',
    Automation: 'workspace.automation',
    Portfolio: 'workspace.portfolio',
    Reflection: 'workspace.reflection',
    Settings: 'workspace.settings',
  };
  const contextInstrument = activeSymbol ? activeQuote ? `${activeSymbol}/${activeQuote}` : activeSymbol : null;
  const contextLine = `${workspaceLabels[activeWorkspace] ? translate(language, workspaceLabels[activeWorkspace]) : activeWorkspace}${contextInstrument ? ` · ${contextInstrument}` : ''}`;

  const apiContext = useMemo(
    () => ({
      page_type: activeWorkspace,
      symbol: activeSymbol,
      quote_currency: activeQuote,
      timeframe: activeTimeframe,
      ...(pendingFeedItemId ? { feed_item_id: pendingFeedItemId } : {}),
    }),
    [activeSymbol, activeQuote, activeTimeframe, activeWorkspace, pendingFeedItemId],
  );

  useEffect(() => {
    if (prefill) {
      setQuery(prefill);
      return;
    }
    if (contextMetric) {
      setQuery(`Explain ${contextMetric}${activeSymbol ? ` for ${activeSymbol}` : ''}.`);
    }
  }, [activeSymbol, contextMetric, prefill, setQuery]);

  const visibleMessages = messages.filter((item) => item.type === 'message');

  useEffect(() => {
    if (!followLatest.current) return;
    const frame = requestAnimationFrame(() => messagesRef.current?.scrollToEnd({ animated: false }));
    return () => cancelAnimationFrame(frame);
  }, [visibleMessages.length, sending, showSavedPlans]);
  useEffect(() => {
    if (!initialProposalId) return;
    let cancelled = false;
    assistantApi.v2Proposal(initialProposalId).then(proposal => { if (!cancelled) setManualPlanProposal(proposal); })
      .catch(() => { if (!cancelled) setProposalError(translate(language, 'finn.proposalDetailsMissing')); });
    return () => { cancelled = true; };
  }, [initialProposalId, language]);
  async function updateFeedback(item: Extract<AssistantFeedItem, { type: 'message' }>, rating: 'up' | 'down', reason: 'wrong_facts' | 'too_generic' | 'unclear' | 'not_relevant' | null = null) {
    if (!item.runId || feedbackSavingId) return;
    setFeedbackSavingId(item.id);
    setFeedbackError(null);
    try {
      const remove = shouldRemoveAnswerFeedback(item.feedbackRating, rating, reason);
      if (remove) await assistantApi.deleteAnswerFeedback(item.runId);
      else await assistantApi.saveAnswerFeedback(item.runId, rating, reason);
      setMessages((current) => current.map((entry) => entry.id === item.id && entry.type === 'message'
        ? { ...entry, feedbackRating: remove ? null : rating, feedbackReason: remove ? null : reason }
        : entry));
      setFeedbackReasonOpenId(!remove && rating === 'down' && reason === null ? item.id : null);
    } catch {
      setFeedbackError(feedbackCopy.error);
    } finally {
      setFeedbackSavingId(null);
    }
  }

  async function handleSend(prompt?: string, retry = false, planChoice?: PlanSelection, journeyReply?: JourneyReply) {
    const trimmed = (prompt ?? query).trim();
    if (!trimmed || sending || proposalSaving || activeRequest.current) return;
    followLatest.current = true;
    const requestId = ++requestSequence.current;
    const controller = new AbortController();
    activeRequest.current = controller;

    await triggerHaptic('selection');
    setSending(true);
    setChatError(null);
    setManualPlanProposal(null);
    setProposalError(null);
    setMenuOpen(false);
    setMessages((current) => [
      ...(retry ? current.slice(0, -1) : current),
      {
        id: `user-${Date.now()}`,
        role: 'user',
        text: trimmed,
        isPlanReply: Boolean(planChoice),
        isJourneyReply: Boolean(journeyReply),
        type: 'message',
      },
    ]);
    setQuery('');

    try {
      const history = (retry ? messages.slice(0, -1) : messages)
        .filter((item): item is Extract<AssistantFeedItem, { type: 'message' }> => item.type === 'message')
        .map((item) => ({ role: item.role, text: item.text }));
      const requestContext = {
        ...apiContext,
        ...(coachFeedDraftWasEdited(pendingFeedItemId, prefill, trimmed)
          ? { feed_draft_edited: true } : {}),
      };
      const envelope = await assistantApi.chat(trimmed, journeyReply ? { journey_reply: journeyReply } : planChoice
        ? { plan_choice: planChoice } : requestContext, history, sessionId, controller.signal);
      if (requestId !== requestSequence.current) return;
      const mapped = mapAssistantEnvelopeToFeedItems(envelope).filter((item) => item.type === 'message');
      const receipt = turnReceipts.get(envelope);
      if (receipt && mapped[0]?.role === 'assistant') mountedReceipts.set(mapped[0], receipt);
      setMessages((current) => [...current, ...mapped]);
      const proposalAction = envelope.actions?.find((action) => action.type === 'v2_proposal' && action.requires_confirmation);
      const proposalId = proposalAction?.type === 'v2_proposal' ? proposalAction.proposal_id : null;
      if (proposalId) {
        try {
          const review = await assistantApi.v2Proposal(proposalId);
          if (requestId === requestSequence.current) {
            setManualPlanProposal(review);
          }
        } catch {
          if (requestId === requestSequence.current) setProposalError(translate(language, 'finn.proposalDetailsMissing'));
        }
      }
      if (envelope.session_id) setSessionId(envelope.session_id);
      setPendingFeedItemId(undefined);
    } catch (error) {
      if (requestId !== requestSequence.current) return;
      setChatError(error instanceof Error ? error.message : 'CFO chat request failed');
    } finally {
      if (activeRequest.current === controller) activeRequest.current = null;
      if (requestId === requestSequence.current) setSending(false);
    }
  }

  function stopResponse() {
    requestSequence.current += 1;
    activeRequest.current?.abort();
    activeRequest.current = null;
    setSending(false);
    setChatError(null);
    setMessages((current) => [...current, { id: `stopped-${Date.now()}`, role: 'assistant', text: copy.stopped, type: 'message' }]);
  }

  async function confirmProposal() {
    if (!manualPlanProposal || proposalSaving || proposalLock.current) return;
    if (!mobileChatProposalAllowed(manualPlanProposal) || !proposalHasConfirmableReview(manualPlanProposal) || !['draft', 'pending_confirmation'].includes(manualPlanProposal.status) || !Number.isFinite(Date.parse(manualPlanProposal.expires_at)) || Date.parse(manualPlanProposal.expires_at) <= Date.now()) { setProposalError(translate(language, 'finn.proposalMobileBlocked')); return; }
    proposalLock.current = true;
    setProposalSaving(true);
    setProposalError(null);
    try {
      const current = await assistantApi.v2Proposal(manualPlanProposal.proposal_id);
      if (!mounted.current) return;
      if (!mobileProposalSnapshotConfirmable(current, manualPlanProposal)) {
        throw new Error('proposal_changed_since_review');
      }
      const result = await assistantApi.confirmAndExecuteV2Proposal(
        current.proposal_id, current.review_target_name, current.payload_hash,
      );
      if (!mounted.current) return;
      if (!['succeeded', 'already_executed', 'started'].includes(result.status)) {
        throw new Error(result.error_codes?.join(', ') || result.status);
      }
      setManualPlanProposal(null);
      const offer = result.journey_reply;
      const saved = result.journey_next_step;
      const journeyReply = !result.task_continuation && result.conversation_id && result.conversation_id === sessionId
        && offer && offer.step === saved?.step && /^[a-f0-9]{64}$/.test(offer.key)
        && ['ja', 'yes'].includes(offer.answer)
        && ((current.operation_type === 'create_setup' && offer.step === 'strategy')
          || (current.operation_type === 'create_strategy' && offer.step === 'paper'))
        ? offer : undefined;
      setMessages((items) => [...items, { journeyReply, id: `plan-saved-${Date.now()}`, role: 'assistant', type: 'message', text: result.status === 'started' ? (language === 'nl' ? 'De actie wordt verwerkt. Controleer het resultaat in de werkruimte.' : 'The action is processing. Check the result in your workspace.') : current.operation_type === 'copy_plan' ? 'Concept bewaard zonder bot. Ga naar Mijn Plan om het apart te bevestigen.' : translate(language, current.operation_type === 'create_manual_trade_plan' ? 'finn.manualTradeSaved' : 'finn.proposalSaved') }]);
      if (showSavedPlans) {
        const list = await assistantApi.manualTradePlans();
        setSavedPlans(Array.isArray(list.items) ? list.items : []);
      }
    } catch (error) {
      if (mounted.current) setProposalError(error instanceof Error ? error.message : String(error));
    } finally {
      proposalLock.current = false; if (mounted.current) setProposalSaving(false);
    }
  }
  async function cancelProposal() {
    if (!manualPlanProposal || proposalLock.current) return;
    proposalLock.current = true; setProposalSaving(true); setProposalError(null);
    try { await assistantApi.cancelV2Proposal(manualPlanProposal.proposal_id); if (mounted.current) setManualPlanProposal(null); }
    catch (e) { if (mounted.current) setProposalError(e instanceof Error ? e.message : 'Cancellation failed'); }
    finally { proposalLock.current = false; if (mounted.current) setProposalSaving(false); }
  }

  function applyQuickAction(kind: 'asset' | 'indicator') {
    setMenuOpen(false);
    setQuery(kind === 'asset' ? copy.addAssetPrompt : copy.addIndicatorPrompt);
  }

  return (
    <SafeAreaView style={[styles.safeArea, { backgroundColor: colors.surface }]}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : Platform.OS === 'android' ? 'height' : undefined}
        style={styles.flex}
      >
        <View style={styles.sheetWrap} pointerEvents="box-none">
          <View style={[styles.sheet, { backgroundColor: colors.surface, borderColor: colors.border }]}>
            <View style={[styles.header, layout.tablet && styles.tabletHeader, { borderBottomColor: colors.border, backgroundColor: appearance === 'light' ? '#FCFDFE' : colors.surface }]}>
              <View style={styles.headerIdentity}>
                <BrandMark size={28} color={colors.text}/>
                <View style={styles.headerCopy}>
                  <Text style={[styles.headerTitle, { color: colors.text }]}>CFO</Text>
                  <Text style={[styles.headerContext, { color: colors.textMuted }]}>{contextLine}</Text>
                </View>
              </View>
              <View style={styles.headerActions}>
                <Pressable accessibilityRole="button" accessibilityState={{ expanded: showSavedPlans }} accessibilityLabel={copy.savedPlans} onPress={() => setShowSavedPlans((current) => !current)} style={({ pressed }) => [styles.iconBtn, pressed && styles.pressed]}>
                  <Feather color={colors.text} name={showSavedPlans ? 'message-circle' : 'list'} size={21} />
                </Pressable>
                <Pressable accessibilityRole="button" accessibilityLabel={copy.newConversation} disabled={proposalSaving} onPress={() => {
                  requestSequence.current += 1;
                  activeRequest.current?.abort();
                  activeRequest.current = null;
                  setSending(false);
                  setChatError(null);
                  setFeedbackReasonOpenId(null);
                  setFeedbackError(null);
                  setPendingFeedItemId(undefined);
                  setManualPlanProposal(null);
                  setProposalError(null);
                  setShowSavedPlans(false);
                  setSavedPlans([]);
                  onNewConversation();
                }} style={({ pressed }) => [styles.iconBtn, pressed && styles.pressed]}>
                  <Feather color={colors.text} name="plus" size={22} />
                </Pressable>
                <Pressable accessibilityRole="button" accessibilityLabel={language === 'nl' ? 'CFO-chat sluiten' : language === 'de' ? 'CFO-Chat schließen' : 'Close CFO chat'} accessibilityState={{ disabled: proposalSaving }} disabled={proposalSaving} onPress={onClose} style={({ pressed }) => [styles.iconBtn, pressed && styles.pressed]}>
                  <Feather color={colors.text} name="x" size={26} />
                </Pressable>
              </View>
            </View>

            <View style={[styles.body, layout.tablet && styles.tabletBody]}>
              {menuOpen ? (
                <View style={[styles.menu, { backgroundColor: colors.surface, borderColor: colors.border }]}>
                  <Pressable
                    onPress={() => applyQuickAction('asset')}
                    style={({ pressed }) => [styles.menuItem, pressed && styles.menuItemPressed]}
                  >
                    <Feather color={colors.textDim} name="search" size={20} />
                    <Text style={[styles.menuText, { color: colors.text }]}>{copy.addAsset}</Text>
                  </Pressable>
                  <Pressable
                    onPress={() => applyQuickAction('indicator')}
                    style={({ pressed }) => [styles.menuItem, pressed && styles.menuItemPressed]}
                  >
                    <Feather color={colors.textDim} name="sliders" size={20} />
                    <Text style={[styles.menuText, { color: colors.text }]}>{copy.addIndicator}</Text>
                  </Pressable>
                </View>
              ) : null}

              {showSavedPlans ? <ScrollView style={styles.messages} contentContainerStyle={styles.feed}>
                <Text style={[styles.headerTitle, { color: colors.text }]}>{copy.savedPlans}</Text>
                {savedPlans.length === 0 ? <Text style={[styles.messageText, { color: colors.textMuted }]}>{copy.emptyPlans}</Text> : null}
                {savedPlans.slice(0, 10).map((record) => {
                  const plan = record.plan;
                  const targets = Array.isArray(plan.targets) ? plan.targets.join(', ') : '–';
                  return <View key={record.id} style={[styles.message, { backgroundColor: colors.backgroundSoft, borderColor: colors.border }]}>
                    <Text style={[styles.headerTitle, { color: colors.text }]}>{String(plan.asset)}/{String(plan.quote_currency)} · {String(plan.direction)}</Text>
                    <Text style={[styles.messageText, { color: colors.text }]}>{translate(language, 'finn.manualTrade_entry')}: {String(plan.entry_price)} · {translate(language, 'finn.manualTrade_quantity')}: {String(plan.quantity)}</Text>
                    <Text style={[styles.messageText, { color: colors.text }]}>{translate(language, 'finn.manualTrade_stop')}: {String(plan.stop_loss)} · {translate(language, 'finn.manualTrade_targets')}: {targets}</Text>
                    <Text style={[styles.messageText, { color: colors.text }]}>{translate(language, 'finn.manualTrade_loss')}: {String(plan.max_loss_quote)} {String(plan.quote_currency)}</Text>
                    <Text style={[styles.messageText, { color: colors.textMuted }]}>{copy.noOrder}</Text>
                  </View>;
                })}
              </ScrollView> : <ScrollView
                  ref={messagesRef}
                  onContentSizeChange={() => { if (followLatest.current) messagesRef.current?.scrollToEnd({ animated: false }); }}
                  onLayout={() => { if (followLatest.current) messagesRef.current?.scrollToEnd({ animated: false }); }}
                  scrollEventThrottle={16}
                  onScroll={({ nativeEvent }) => { followLatest.current = nativeEvent.contentSize.height - nativeEvent.layoutMeasurement.height - nativeEvent.contentOffset.y < 80; }}
                  style={styles.messages}
                  contentContainerStyle={styles.feed}
                  keyboardShouldPersistTaps="handled"
                  showsVerticalScrollIndicator={false}
                >
                  {visibleMessages.length === 0 ? copy.starters.map((label, index) => (
                    <Pressable key={label} onPress={() => void handleSend(copy.prompts[index])}
                      style={[styles.starter, { borderColor: colors.border }]}>
                      <Text style={[styles.messageText, { color: colors.text }]}>{label}</Text>
                    </Pressable>
                  )) : null}
                  {visibleMessages.map((item) => {
                    const isUser = item.role === 'user';
                    return (
                      <View
                        key={item.id}
                        style={[
                          styles.message,
                          {
                            alignSelf: isUser ? 'flex-end' : 'stretch',
                            backgroundColor: isUser ? appearance === 'light' ? '#EDF2FF' : '#172554' : 'transparent',
                            borderColor: 'transparent',
                            maxWidth: isUser ? '90%' : '100%',
                            paddingHorizontal: isUser ? 16 : 0,
                            paddingVertical: isUser ? 12 : 0,
                          },
                        ]}
                      >
                        <Text onLayout={mountedReceipts.has(item) ? () => {
                          const report = mountedReceipts.get(item);
                          mountedReceipts.delete(item);
                          report?.(item.runId, item.text);
                        } : undefined} style={[styles.messageText, { color: colors.text }]}>
                          {isUser ? item.text : renderAssistantText(item.text)}
                        </Text>
                        {!isUser && item === visibleMessages.at(-1) && item.journeyReply ? <>
                          <Text style={[styles.messageText, { color: colors.text }]}>
                            {item.journeyReply.step === 'strategy'
                              ? (language === 'nl' ? 'Wil je voor deze setup een strategie voorbereiden?' : language === 'de' ? 'Eine Strategie für dieses Setup vorbereiten?' : 'Prepare a strategy for this setup?')
                              : (language === 'nl' ? 'Wil je voor deze strategie een Paper-bot voorbereiden?' : language === 'de' ? 'Einen Paper-Bot für diese Strategie vorbereiten?' : 'Prepare a Paper bot for this strategy?')}
                          </Text>
                          <Pressable accessibilityRole="button"
                            disabled={sending || proposalSaving || Boolean(query.trim())}
                            onPress={() => void handleSend(item.journeyReply!.answer, false, undefined, item.journeyReply)}
                            style={styles.planChoice}>
                            <Text style={{ color: colors.text, fontWeight: '600' }}>
                              {item.journeyReply.step === 'strategy'
                                ? (language === 'nl' ? 'Strategie voorbereiden' : language === 'de' ? 'Strategie vorbereiten' : 'Prepare strategy')
                                : (language === 'nl' ? 'Paper-bot voorbereiden' : language === 'de' ? 'Paper-Bot vorbereiten' : 'Prepare Paper bot')}
                            </Text>
                          </Pressable>
                        </> : null}
                        {!isUser && item.runId ? <>
                          {item === visibleMessages[visibleMessages.length - 1] && item.planChoices?.map(({ key, label }) => (
                            <Pressable key={key} accessibilityRole="button"
                              disabled={sending || proposalSaving || Boolean(query.trim())}
                              onPress={() => void handleSend(label, false, { run_id: item.runId!, key })}
                              style={({ pressed }) => [styles.planChoice, { borderColor: colors.textDim,
                                opacity: pressed || sending || proposalSaving || query.trim() ? 0.5 : 1 }]}>
                              <Text style={{ color: colors.text, fontWeight: '600' }}>{label}</Text>
                            </Pressable>
                          ))}
                          <View style={styles.feedbackActions}>
                            {(['up', 'down'] as const).map((rating) => <Pressable key={rating}
                              accessibilityLabel={feedbackCopy[rating]}
                              accessibilityRole="button"
                              accessibilityState={{ selected: item.feedbackRating === rating, disabled: feedbackSavingId !== null }}
                              disabled={feedbackSavingId !== null}
                              onPress={() => void updateFeedback(item, rating)}
                              style={[styles.feedbackButton, item.feedbackRating === rating && { backgroundColor: colors.backgroundSoft }]}>
                              <Feather color={item.feedbackRating === rating ? theme.colors.accent : colors.textDim}
                                name={rating === 'up' ? 'thumbs-up' : 'thumbs-down'} size={17} />
                            </Pressable>)}
                          </View>
                          {feedbackReasonOpenId === item.id && item.feedbackRating === 'down' ? <View style={styles.feedbackReasons}>
                            <Text style={[styles.feedbackLabel, { color: colors.textMuted }]}>{feedbackCopy.why}</Text>
                            {(['wrong_facts', 'too_generic', 'unclear', 'not_relevant'] as const).map((reason) => <Pressable key={reason}
                              accessibilityRole="button" disabled={feedbackSavingId !== null}
                              onPress={() => void updateFeedback(item, 'down', reason)}
                              style={[styles.feedbackReason, { borderColor: colors.border }]}>
                              <Text style={[styles.feedbackLabel, { color: colors.textSoft }]}>{feedbackCopy[reason]}</Text>
                            </Pressable>)}
                            <Pressable onPress={() => setFeedbackReasonOpenId(null)}><Text style={[styles.feedbackLabel, { color: colors.textDim }]}>{feedbackCopy.skip}</Text></Pressable>
                          </View> : null}
                        </> : null}
                      </View>
                    );
                  })}
                  {manualPlanProposal ? <><FinnV2ProposalReviewSheetContent
                    proposal={manualPlanProposal} error={proposalError} onConfirm={confirmProposal}
                    allowConfirm={mobileChatProposalAllowed(manualPlanProposal)}
                    saving={proposalSaving} language={language}
                  /><Pressable disabled={proposalSaving} accessibilityRole="button" onPress={() => void cancelProposal()} style={{ minHeight: 44, justifyContent: 'center' }}><Text style={{ color: colors.text }}>{translate(language, 'finn.proposalCancel')}</Text></Pressable></> : null}
                </ScrollView>}

              {sending ? <Text style={[styles.progress, { color: colors.textMuted }]}>{copy.working}</Text> : null}

              {chatError && visibleMessages.at(-1)?.isJourneyReply ? <Text style={styles.errorText}>{copy.error}: {chatError}</Text> : chatError ? (
                <Pressable onPress={() => {
                  const [lastUser, original] = [...visibleMessages].reverse().filter((item) => item.role === 'user');
                  if (!lastUser) return;
                  if (lastUser.isPlanReply) {
                    // A persisted failed turn consumes the key. Restore the
                    // question for editing instead of submitting a bare label.
                    if (original && !query.trim()) setQuery(original.text);
                    return;
                  }
                  void handleSend(lastUser.text, true);
                }}>
                  <Text style={[styles.errorText, { color: theme.colors.danger }]}>
                    {copy.error}: {chatError} · {visibleMessages.at(-1)?.isPlanReply ? translate(language, 'common.edit') : copy.retry}
                  </Text>
                </Pressable>
              ) : null}
              {feedbackError ? <Text style={[styles.errorText, { color: theme.colors.danger }]}>{feedbackError}</Text> : null}

              <View style={[styles.composer, { borderColor: appearance === 'light' ? 'rgba(148,163,184,0.3)' : 'rgba(255,255,255,0.2)' }]}>
                <GlassBackdrop />
                <Pressable accessibilityRole="button" accessibilityState={{ expanded: menuOpen }} accessibilityLabel={language === 'nl' ? 'Opties voor je vraag' : language === 'de' ? 'Optionen für deine Frage' : 'Question options'} onPress={() => setMenuOpen((current) => !current)}
                  style={({ pressed }) => [styles.leadingAction, pressed && styles.pressed]}>
                  <Feather color={colors.textDim} name={menuOpen ? 'x' : 'plus'} size={22} />
                </Pressable>
                <TextInput ref={inputRef} accessibilityLabel={copy.placeholder} multiline onChangeText={setQuery} placeholder={copy.placeholder}
                  placeholderTextColor={colors.textDim} style={[styles.input, { color: colors.text }]} value={query} />
                <Pressable accessibilityRole="button" accessibilityLabel={sending ? language === 'nl' ? 'Antwoord stoppen' : language === 'de' ? 'Antwort stoppen' : 'Stop response' : language === 'nl' ? 'Bericht versturen' : language === 'de' ? 'Nachricht senden' : 'Send message'} accessibilityState={{ disabled: !sending && !query.trim() }} disabled={!sending && !query.trim()}
                  onPress={() => sending ? stopResponse() : void handleSend()}
                  style={({ pressed }) => [styles.sendBtn, {
                    backgroundColor: sending || query.trim() ? colors.accent : colors.border,
                  }, pressed && styles.pressed]}>
                  <Feather color="#FFFFFF" name={sending ? 'square' : 'send'} size={18} />
                </Pressable>
              </View>
            </View>
          </View>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  tabletHeader: { width: '100%', maxWidth: 1120, alignSelf: 'center', paddingHorizontal: 24 },
  tabletBody: { width: '100%', maxWidth: 880, alignSelf: 'center', paddingHorizontal: 24 },
  backdrop: {
    ...StyleSheet.absoluteFillObject,
  },
  body: {
    flex: 1,
    gap: 12,
    padding: 14,
  },
  composer: {
    alignItems: 'center',
    borderRadius: 16,
    overflow: 'hidden',
    borderWidth: 1,
    flexDirection: 'row',
    gap: 10,
    minHeight: 56,
    paddingHorizontal: 12,
    paddingVertical: 8,
  },
  errorText: {
    fontSize: 14,
    fontWeight: '600',
    lineHeight: 19,
  },
  feed: {
    gap: 24,
    paddingBottom: 20,
  },
  planChoice: {
    marginTop: 8, paddingVertical: 12, paddingHorizontal: 14, minHeight: 44,
    justifyContent: 'center', borderRadius: 12, borderWidth: 1,
  },
  feedbackActions: { flexDirection: 'row', gap: 4, marginTop: 6 },
  feedbackButton: { alignItems: 'center', borderRadius: 8, height: 44, justifyContent: 'center', width: 44 },
  feedbackLabel: { fontSize: 12, lineHeight: 16 },
  feedbackReason: { borderRadius: 8, borderWidth: 1, paddingHorizontal: 8, paddingVertical: 5 },
  feedbackReasons: { alignItems: 'flex-start', flexDirection: 'row', flexWrap: 'wrap', gap: 6, marginTop: 6 },
  messages: { flex: 1 },
  progress: { fontSize: 12, paddingHorizontal: 4 },
  starter: { borderRadius: 16, borderWidth: 1, paddingHorizontal: 16, paddingVertical: 14 },
  flex: {
    flex: 1,
  },
  header: {
    alignItems: 'center',
    borderBottomWidth: 1,
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  headerContext: {
    flexShrink: 1,
    fontSize: 12,
    fontWeight: '700',
  },
  headerCopy: {
    flex: 1,
    minWidth: 0,
    gap: 2,
  },
  headerActions: { flexDirection: 'row', alignItems: 'center' },
  headerIdentity: {
    flex: 1,
    minWidth: 0,
    alignItems: 'center',
    flexDirection: 'row',
    gap: 8,
  },
  headerTitle: {
    fontSize: 16,
    fontWeight: '600',
  },
  iconBtn: {
    alignItems: 'center',
    borderRadius: 20,
    height: 44,
    justifyContent: 'center',
    width: 44,
  },
  input: {
    flex: 1,
    fontSize: 14,
    lineHeight: 22,
    maxHeight: 84,
    paddingVertical: 0,
  },
  leadingAction: {
    alignItems: 'center',
    borderRadius: 16,
    height: 44,
    justifyContent: 'center',
    width: 44,
  },
  logo: {
    alignItems: 'center',
    backgroundColor: theme.colors.accent,
    borderRadius: 14,
    height: 44,
    justifyContent: 'center',
    width: 44,
  },
  logoText: {
    color: '#ffffff',
    fontSize: 20,
    fontWeight: '700',
  },
  menu: {
    alignSelf: 'flex-start',
    borderRadius: 18,
    borderWidth: 1,
    bottom: 85,
    left: 20,
    minWidth: 188,
    overflow: 'hidden',
    position: 'absolute',
    zIndex: 2,
    shadowColor: '#0F172A',
    shadowOffset: { height: 8, width: 0 },
    shadowOpacity: 0.1,
    shadowRadius: 18,
  },
  menuItem: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  menuItemPressed: {
    opacity: 0.82,
  },
  menuText: {
    fontSize: 15,
    fontWeight: '700',
  },
  message: {
    borderRadius: 18,
    borderWidth: 0,
    paddingHorizontal: 16,
    paddingVertical: 14,
  },
  messageText: {
    fontSize: 15,
    fontWeight: '400',
    lineHeight: 24,
  },
  emphasis: {
    fontWeight: '700',
  },
  pressed: {
    opacity: 0.86,
    transform: [{ scale: 0.99 }],
  },
  safeArea: {
    flex: 1,
  },
  sendBtn: {
    alignItems: 'center',
    borderRadius: 20,
    height: 44,
    justifyContent: 'center',
    width: 44,
  },
  sheet: {
    borderRadius: 0,
    borderWidth: 0,
    flex: 1,
    overflow: 'hidden',
    shadowColor: '#0F172A',
    shadowOffset: { height: 18, width: 0 },
    shadowOpacity: 0.15,
    shadowRadius: 32,
  },
  sheetWrap: {
    flex: 1,
  },
});
