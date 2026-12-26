import {BrokerAccountPicker,type BrokerBinding} from "../components/brokers/BrokerAccountPicker";
import { useWorkspaceLayout } from '../hooks/useWorkspaceLayout';
import { useIsFocused } from '@react-navigation/native';
import { ResourceStatus } from '../components/layout/ResourceStatus';
import { BotBacktest } from '../components/bots/BotBacktest';
import { ManualOrderPanel } from '../components/bots/ManualOrderPanel';
import { AllBotTrades } from '../components/bots/AllBotTrades';
import { DesktopPageHeader } from '../components/workspace/DesktopPageHeader';
import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { Feather } from '@expo/vector-icons';
import { Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import { InsightCard } from '../components/cards/InsightCard';
import { LoadingSkeletonCard } from '../components/layout/LoadingSkeletonCard';
import { ScreenContainer } from '../components/layout/ScreenContainer';
import { SwipeActionRow } from '../components/rows/SwipeActionRow';
import { SegmentedControl } from '../components/layout/SegmentedControl';
import { StatusChip } from '../components/layout/StatusChip';
import { BottomSheet } from '../components/sheets/BottomSheet';
import { ConfirmDestructiveSheetContent, RowActionSheetContent } from '../components/sheets/RowActionSheetContent';
import { listRowStandards } from '../constants/listRows';
import { StatusTone, theme } from '../constants/theme';
import { typography } from '../constants/typography';
import { useIntelligenceContext } from '../contexts/ActiveIntelligenceContext';
import { useFinnOverlay } from '../contexts/FinnOverlayContext';
import { useApiResource } from '../hooks/useApiResource';
import { translate, translateFinnTag } from '../i18n';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import { trackAssistantEvent } from '../services/assistantAnalytics';
import { automationBotDecision } from '../services/automationBotDecision';
import { botRiskAcknowledgement, botUpdateErrorMessage } from '../services/botRiskAcknowledgement';
import { formatBotMoneyInput, parseBotMoneyInput } from '../services/botMoneyInput';
import { mapBotDecision } from '../services/dataMappers';
import { intelligenceApi, mobileApi, type MobileOverviewResponse } from '../services/tradamindApi';
import { triggerHaptic } from '../utils/haptics';

type UnknownRecord = Record<string, unknown>;
type AutomationFilter = 'all' | 'active' | 'paused';

type AutomationBot = {
  brokerConnectionId?:number|null;
  brokerCredentialVersion?:number|null;
  updatedAt: string | null;
  budgetDailyLimit: number;
  budgetMinOrder: number;
  budgetMaxOrder: number;
  id: number;
  isActive: boolean;
  isLive: boolean;
  budgetTotal: number;
  exposure: number;
  maxAssetExposurePct: number;
  mode: string;
  name: string;
  riskProfile: string;
  symbol: string;
  quoteCurrency: string | null;
  timeframe: string;
};

export function AutomationScreen() {
  const { context } = useIntelligenceContext();
  const { openFinn } = useFinnOverlay();
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [capitalFilter, setCapitalFilter] = useState<'all' | 'live' | 'paper'>('live');
  const [filter, setFilter] = useState<AutomationFilter>('all');
  const [statusFilterVisible, setStatusFilterVisible] = useState(false);
  const statusOptions: { key: AutomationFilter; label: string }[] = [
    { key: 'all', label: language === 'nl' ? 'Alle bots' : language === 'de' ? 'Alle Bots' : 'All bots' },
    { key: 'active', label: language === 'nl' ? 'Actief' : language === 'de' ? 'Aktiv' : 'Active' },
    { key: 'paused', label: language === 'nl' ? 'Niet actief' : language === 'de' ? 'Inaktiv' : 'Inactive' },
  ];
  const statusLabel = statusOptions.find(option => option.key === filter)!.label;
  const [botActionItem, setBotActionItem] = useState<AutomationBot | null>(null);
  const [botRemoveItem, setBotRemoveItem] = useState<AutomationBot | null>(null);
  const [tradesRefreshKey,setTradesRefreshKey]=useState(0);
  const [pageView, setPageView] = useState<'bots'|'trades'>('bots');
  const [focusedBotId, setFocusedBotId] = useState<number | null>(null);
  const [botDetailItem, setBotDetailItem] = useState<AutomationBot | null>(null);
  const [botEditItem, setBotEditItem] = useState<AutomationBot | null>(null);
  const activeAsset = context.asset;
  const focused = useIsFocused();
  const synchronize = focused && !botEditItem && !botActionItem && !botRemoveItem;

  useEffect(() => {
    trackAssistantEvent({
      asset: activeAsset,
      event_name: 'screen_view',
      flow_type: 'automation',
      page: 'automation',
    });
  }, [activeAsset]);

  const overviewResource = useApiResource<MobileOverviewResponse | undefined>({
    synchronize,
    fallbackData: undefined,
    fetcher: useCallback(() => mobileApi.overview(activeAsset), [activeAsset]),
  });
  const configsResource = useApiResource<UnknownRecord[]>({
    synchronize,
    fallbackData: [],
    fetcher: useCallback(async () => asArray(await intelligenceApi.botConfigs()), []),
  });
  const portfoliosResource = useApiResource<UnknownRecord[]>({
    synchronize,
    fallbackData: [],
    fetcher: useCallback(async () => asArray(await intelligenceApi.botPortfolios()), []),
  });
  const decisionResource = useApiResource<UnknownRecord | UnknownRecord[] | undefined>({
    synchronize,
    fallbackData: undefined,
    fetcher: useCallback(() => intelligenceApi.botToday(activeAsset), [activeAsset]),
  });

  const overviewBots = useMemo(
    () => mapOverviewAutomationBots(overviewResource.data),
    [overviewResource.data],
  );
  const bots = useMemo(
    () =>
      sortAutomationBots(
        mergeAutomationBots(
          mapAutomationBots(configsResource.data, portfoliosResource.data),
          overviewBots,
        ),
        activeAsset,
      ),
    [activeAsset, configsResource.data, overviewBots, portfoliosResource.data],
  );
  const filteredBots = useMemo(() => filterAutomationBots(bots, filter).filter(bot => capitalFilter === 'all' || bot.isLive === (capitalFilter === 'live')), [bots, filter, capitalFilter]);
  const activeBots = useMemo(() => bots.filter((bot) => bot.isActive), [bots]);
  const pausedBots = useMemo(() => bots.filter((bot) => !bot.isActive), [bots]);
  const liveBots = useMemo(() => bots.filter((bot) => bot.isLive), [bots]);
  const topBot =
    filteredBots.find((bot) => needsAutomationReview(bot) && bot.symbol === activeAsset) ??
    bots.find((bot) => needsAutomationReview(bot) && bot.symbol === activeAsset) ??
    filteredBots.find((bot) => needsAutomationReview(bot)) ??
    bots.find((bot) => needsAutomationReview(bot)) ??
    filteredBots.find((bot) => bot.symbol === activeAsset && bot.isActive) ??
    bots.find((bot) => bot.symbol === activeAsset && bot.isActive) ??
    filteredBots.find((bot) => bot.symbol === activeAsset) ??
    bots.find((bot) => bot.symbol === activeAsset) ??
    filteredBots[0] ??
    bots[0] ??
    null;
  const staleMessage =
    configsResource.error?.message ||
    portfoliosResource.error?.message ||
    decisionResource.error?.message ||
    overviewResource.error?.message;
  const hasRenderableAutomationCore =
    bots.length > 0 ||
    activeBots.length > 0 ||
    pausedBots.length > 0 ||
    liveBots.length > 0 ||
    Boolean(overviewResource.data?.active_bots?.length) ||
    Boolean(decisionResource.data);
  const visibleTopBot = topBot;
  const visibleBots = filteredBots.length > 0 ? sortAutomationBots(filteredBots, activeAsset) : [];
  const focusedBot = visibleBots.find(bot => bot.id === focusedBotId);
  const loading = (configsResource.loading || portfoliosResource.loading) && bots.length === 0;

  async function openBotActions(bot: AutomationBot) {
    await triggerHaptic('selection');
    setBotActionItem(bot);
  }

  async function editBot(bot: AutomationBot) {
    setBotActionItem(null);
    await triggerHaptic('selection');
    if (configsResource.isStale || configsResource.loading || configsResource.refreshing || !bot.updatedAt) {
      await configsResource.refresh();
      return;
    }
    setBotEditItem(bot);
  }

  function promptDeleteBot(bot: AutomationBot) {
    setBotActionItem(null);
    setBotRemoveItem(bot);
  }

  async function confirmDeleteBot() {
    if (!botRemoveItem) return;

    await intelligenceApi.deleteBotConfig(botRemoveItem.id);
    setBotRemoveItem(null);
    overviewResource.refresh();
    configsResource.refresh();
    portfoliosResource.refresh();
    decisionResource.refresh();
  }

  return (
    <ScreenContainer
      edgeToEdge={true}
      refreshing={
        overviewResource.refreshing ||
        configsResource.refreshing ||
        portfoliosResource.refreshing ||
        decisionResource.refreshing
      }
      onRefresh={() => {
        setTradesRefreshKey(v=>v+1);
        overviewResource.refresh();
        configsResource.refresh();
        portfoliosResource.refresh();
        decisionResource.refresh();
      }}
    >
      <DesktopPageHeader page="bots" />
      <ResourceStatus loading={loading} refreshing={configsResource.refreshing || portfoliosResource.refreshing} failed={Boolean(staleMessage)} received={bots.length > 0 || (!configsResource.loading && !portfoliosResource.loading && !staleMessage)}/>
      <View style={{flexDirection:'row',gap:20,borderBottomWidth:1,borderColor:colors.border}}>{(['bots','trades'] as const).map(view=><Pressable key={view} accessibilityRole="tab" accessibilityState={{selected:pageView===view}} onPress={()=>setPageView(view)} style={{minHeight:44,justifyContent:'center',paddingBottom:12,borderBottomWidth:2,borderBottomColor:pageView===view?colors.accent:'transparent'}}><Text style={{color:pageView===view?colors.accent:colors.textDim,fontSize:14,fontWeight:'700'}}>{view==='bots'?'Bots':'Alle trades'}</Text></Pressable>)}</View>
      {pageView==='trades'?<AllBotTrades refreshKey={tradesRefreshKey}/>:<>
      <View style={[styles.automationSection, { gap: 4, paddingBottom: 0 }]}>
        <View style={styles.automationBotsHeader}>
          <Text style={{ flex: 1, minWidth: 0, color: colors.textMuted }}>{configsResource.loading ? language === 'nl' ? 'Bots laden…' : language === 'de' ? 'Bots laden…' : 'Loading bots…' : configsResource.error ? language === 'nl' ? 'Aantallen tijdelijk niet beschikbaar' : language === 'de' ? 'Anzahl derzeit nicht verfügbar' : 'Counts unavailable' : `${visibleBots.length} bots${filter === 'all' ? '' : ` · ${statusLabel}`}`}</Text>
          <Pressable accessibilityRole="button" onPress={() => openFinn({ source: 'automation-new', symbol: null, quoteCurrency: null, prefill: translate(language, 'automation.emptyPrompt') })} style={{ minHeight: 44, justifyContent: 'center' }}>
            <Text style={styles.automationNewBotLink}>{translate(language, 'automation.newBot')}</Text>
          </Pressable>
        </View>
        <View style={[styles.botFilterTabs, { backgroundColor: colors.backgroundSoft, borderColor: colors.border }]}>
          {(['live', 'paper', 'all'] as const).map(mode => {
            const selected = capitalFilter === mode;
            const label = mode === 'live' ? 'Live' : mode === 'paper' ? 'Paper' : language === 'en' ? 'All' : 'Alle';
            return <Pressable key={mode} accessibilityRole={mode === 'all' ? 'button' : 'tab'} accessibilityLabel={label} accessibilityState={mode === 'all' ? { selected, expanded: statusFilterVisible } : { selected }} onPress={() => {
              if (mode === 'all') setStatusFilterVisible(true);
              else { setCapitalFilter(mode); setFilter('all'); }
            }} style={[styles.botFilterTab, { borderColor: selected ? colors.accent : 'transparent', backgroundColor: selected ? colors.surface : 'transparent' }]}>
              <Text style={{ color: selected ? colors.accent : colors.textMuted, fontSize: 13, fontWeight: '600', flexShrink: 1 }}>{label}</Text>
              {mode === 'all' ? <Feather name="chevron-down" size={14} color={selected ? colors.accent : colors.textMuted}/> : null}
            </Pressable>;
          })}
        </View>
      </View>
      {staleMessage && hasRenderableAutomationCore ? <Text style={{ color: colors.warning, marginHorizontal: 20 }}>Gegevens mogelijk verouderd: {staleMessage}</Text> : null}
      {!loading && bots.length > 0 && visibleBots.length === 0 ? <Text style={{ color: colors.textMuted, margin: 20 }}>Geen bots voor deze filters.</Text> : null}

      {loading ? <LoadingSkeletonCard /> : null}

      {!loading && !visibleTopBot && !staleMessage ? (
        <InsightCard
          label={translate(language, 'automation.workspaceTitle')}
          title={translate(language, 'automation.emptyTitle')}
          body={translate(language, 'automation.emptyBody')}
          cta={translate(language, 'automation.newBot')}
          onPress={() => openFinn({
            prefill: translate(language, 'automation.emptyPrompt'),
            source: 'automation-empty',
            symbol: null,
            quoteCurrency: null,
          })}
        />
      ) : null}

      {visibleTopBot ? (
        <>
          <AutomationBotsSection
            bots={visibleBots}
            colors={colors}
            filter={filter}
            liveCount={liveBots.length}
            onAskFinn={(bot) => setFocusedBotId(current => current === bot.id ? null : bot.id)}
            onChangeFilter={setFilter}
            onDeleteBot={promptDeleteBot}
            onEditBot={editBot}
            onOpenActions={openBotActions}
            selectedBotId={focusedBot?.id}
            renderDetails={bot => <AutomationBotDetailSheet showIdentity={false} showChatAction={false} key={bot.id} bot={bot} onOrderUpdated={() => { overviewResource.refresh(); configsResource.refresh(); portfoliosResource.refresh(); decisionResource.refresh(); setTradesRefreshKey(v=>v+1); }} onEdit={() => editBot(bot)} onAskFinn={() => openFinn({ source: 'automation-focused-bot', symbol: bot.symbol, quoteCurrency: bot.quoteCurrency, prefill: `Bespreek de status van ${bot.name}.` })}/>}
          />
        </>
      ) : null}

      {staleMessage && !hasRenderableAutomationCore ? (
        <InsightCard
          body={staleMessage}
          cta={translate(language, 'automation.syncRefresh')}
          label={translate(language, 'automation.syncLabel')}
          onPress={() => {
            configsResource.refresh();
            portfoliosResource.refresh();
            decisionResource.refresh();
            overviewResource.refresh();
          }}
          title={translate(language, 'automation.syncTitle')}
          tone="warning"
        />
      ) : null}

      </>}
      <BottomSheet visible={statusFilterVisible} title={language === 'nl' ? 'Alle bots' : language === 'de' ? 'Alle Bots' : 'All bots'} onClose={() => setStatusFilterVisible(false)}>
        {statusOptions.map(option => <Pressable key={option.key} accessibilityRole="radio" accessibilityState={{ checked: capitalFilter === 'all' && filter === option.key }} onPress={() => { setCapitalFilter('all'); setFilter(option.key); setStatusFilterVisible(false); }} style={{ minHeight: 52, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 }}><Text style={{ flex: 1, minWidth: 0, color: capitalFilter === 'all' && filter === option.key ? colors.accent : colors.text, fontSize: 16 }}>{option.label}</Text>{capitalFilter === 'all' && filter === option.key ? <Feather name="check" size={20} color={colors.accent}/> : null}</Pressable>)}
      </BottomSheet>
      <BottomSheet
        visible={Boolean(botDetailItem)}
        title={botDetailItem?.name ?? 'Bot details'}
        onClose={() => setBotDetailItem(null)}
      >
        {botDetailItem ? (
          <AutomationBotDetailSheet
            key={botDetailItem.id}
            bot={botDetailItem}
            onOrderUpdated={() => { overviewResource.refresh(); configsResource.refresh(); portfoliosResource.refresh(); decisionResource.refresh(); setTradesRefreshKey(v=>v+1); }}
            onAskFinn={() =>
              openFinn({
                prefill: `Open the automation context for ${botDetailItem.name} on ${botDetailItem.symbol}. Explain status, risk and next review step.`,
                source: 'automation-bot-detail',
                symbol: botDetailItem.symbol,
                quoteCurrency: botDetailItem.quoteCurrency,
              })
            }
            onEdit={async () => {
              setBotDetailItem(null);
              await editBot(botDetailItem);
            }}
          />
        ) : null}
      </BottomSheet>

      <BottomSheet
        visible={Boolean(botEditItem)}
        title={botEditItem ? `Bewerk ${botEditItem.name}` : 'Bot bewerken'}
        onClose={() => setBotEditItem(null)}
      >
        {botEditItem ? (
          <AutomationBotEditSheet
            bot={botEditItem}
            configFresh={!configsResource.isStale && !configsResource.loading && !configsResource.refreshing}
            onAskFinn={() =>
              openFinn({
                prefill: `Help me edit bot ${botEditItem.name} for ${botEditItem.symbol}. Review execution mode, risk settings and budget, then suggest the smallest safe config change.`,
                source: 'automation-bot-edit',
                symbol: botEditItem.symbol,
                quoteCurrency: botEditItem.quoteCurrency,
              })
            }
            onClose={() => setBotEditItem(null)}
            onSaved={async () => {
              setBotEditItem(null);
              await Promise.allSettled([
                overviewResource.refresh(),
                configsResource.refresh(),
                portfoliosResource.refresh(),
                decisionResource.refresh(),
              ]);
            }}
          />
        ) : null}
      </BottomSheet>

      <BottomSheet
        visible={Boolean(botActionItem)}
        title={translate(language, 'common.actions')}
        onClose={() => setBotActionItem(null)}
      >
        <RowActionSheetContent
          actions={
            botActionItem
              ? [
                  {
                    key: 'edit',
                    label: translate(language, 'common.edit'),
                    description: `${botActionItem.name} · ${botActionItem.symbol} · ${botActionItem.isLive ? 'Live' : 'Paper'}`,
                    icon: 'edit-3',
                    onPress: () => editBot(botActionItem),
                  },
                  {
                    key: 'delete',
                    label: translate(language, 'common.delete'),
                    description: botActionItem.isActive || botActionItem.isLive
                      ? 'Actieve of live bot: extra controle aanbevolen.'
                      : 'Verwijder deze botconfiguratie.',
                    icon: 'trash-2',
                    tone: 'danger',
                    onPress: () => promptDeleteBot(botActionItem),
                  },
                ]
              : []
          }
        />
      </BottomSheet>

      <BottomSheet
        visible={Boolean(botRemoveItem)}
        title="Bot verwijderen?"
        onClose={() => setBotRemoveItem(null)}
      >
        {botRemoveItem ? (
          <ConfirmDestructiveSheetContent
            body={
              botRemoveItem.isActive || botRemoveItem.isLive
                ? `${botRemoveItem.name} is ${botRemoveItem.isLive ? 'live' : 'actief'}. Verwijderen stopt deze configuratie en kan lopende monitoring onderbreken. Controleer eerst budget, exchange en open exposure.`
                : `Verwijder ${botRemoveItem.name} voor ${botRemoveItem.symbol}. Deze botconfiguratie wordt permanent verwijderd.`
            }
            confirmLabel={translate(language, 'common.delete')}
            onConfirm={confirmDeleteBot}
            title={botRemoveItem.isActive || botRemoveItem.isLive ? 'Actieve bot verwijderen?' : 'Bot verwijderen?'}
          />
        ) : null}
      </BottomSheet>
    </ScreenContainer>
  );
}

function AutomationBotDetailSheet({
  bot,
  onAskFinn,
  onEdit,
  onOrderUpdated,
  showChatAction = true,
  showIdentity = true,
}: {
  onOrderUpdated: () => void;
  showChatAction?: boolean;
  showIdentity?: boolean;
  bot: AutomationBot;
  onAskFinn: () => void;
  onEdit: () => void | Promise<void>;
}) {
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const today = useApiResource<UnknownRecord>({ fallbackData: {}, fetcher: useCallback(async () => extractRecord(await intelligenceApi.botToday(bot.symbol)) || {}, [bot.symbol]) });
  const detailFocused = useIsFocused();
  const trades = useApiResource({ synchronize: detailFocused, fallbackData: [] as Awaited<ReturnType<typeof intelligenceApi.botTrades>>, fetcher: useCallback(() => intelligenceApi.botTrades(bot.id), [bot.id]) });
  const ownDecision = automationBotDecision(today.data.decisions, bot.id, bot.symbol, bot.quoteCurrency);
  const state = deriveAutomationBotState(bot);

  return (
    <View style={{ gap: theme.spacing.md }}>
      {showIdentity ? <View
        style={{
          backgroundColor: colors.surfaceMuted,
          borderColor: colors.borderSubtle,
          borderRadius: theme.radius.card,
          borderWidth: 1,
          padding: theme.spacing.md,
        }}
      >
        <View style={{ alignItems: 'center', flexDirection: 'row', justifyContent: 'space-between', gap: theme.spacing.sm }}>
          <View style={{ flex: 1 }}>
            <Text style={[typography.eyebrow, { color: colors.textDim }]}>Bot detail</Text>
            <Text style={[typography.sectionTitle, { color: colors.text }]}>{bot.name}</Text>
            <Text style={[typography.body, { color: colors.textMuted }]}>
              {bot.symbol}{bot.quoteCurrency ? `/${bot.quoteCurrency}` : ''} · {bot.timeframe || '—'} · {translateFinnTag(language, bot.isLive ? 'Live' : 'Paper')}
            </Text>
          </View>
          <StatusChip compact label={bot.isActive ? translate(language, 'automation.active') : translate(language, 'automation.paused')} tone={bot.isActive ? 'success' : 'warning'} />
        </View>
      </View> : null}

      <View style={{ borderColor: colors.borderSubtle, borderWidth: showIdentity ? 1 : 0, borderRadius: showIdentity ? 16 : 0, padding: showIdentity ? 16 : 0, gap: 8 }}>
        <Text style={[typography.sectionTitle, { color: colors.text }]}>Beslissing vandaag</Text>
        {today.loading ? <Text style={{ color: colors.textMuted }}>Beslissing laden…</Text> : today.error ? <Text style={{ color: colors.warning }}>{today.error.message}</Text> : !ownDecision ? <Text style={{ color: colors.textMuted }}>Geen beslissing beschikbaar voor deze bot.</Text> : <>
          <Text style={{ color: colors.text }}>{ownDecision.decision_stale ? 'Verouderd — opnieuw beoordelen nodig' : readString(ownDecision, ['action'], 'Geen actie beschikbaar')}</Text>
          <Text style={{ color: colors.textMuted }}>{readString(ownDecision, ['guardrail_reason', 'strategy_reason'], '') || (Array.isArray(ownDecision.reasons) ? ownDecision.reasons.filter(reason => typeof reason === 'string').join(' · ') : '') || 'Geen toelichting beschikbaar.'}</Text>
          <Text style={{ color: colors.textMuted }}>{formatCheckedAt(readString(ownDecision, ['updated_at', 'created_at'], ''))}</Text>
        </>}
        <Pressable accessibilityRole="button" onPress={() => today.refresh()} style={{ minHeight: 44, justifyContent: 'center' }}><Text style={{ color: colors.accent }}>Beslissing vernieuwen</Text></Pressable>
      </View>
      <ManualOrderPanel key={`order-${bot.id}`} bot={bot} onUpdated={() => { today.refresh(); trades.refresh(); onOrderUpdated(); }} />
      <BotBacktest key={`backtest-${bot.id}`} botId={bot.id} />
      <View style={{ gap: 10 }}>
        <Text style={[typography.sectionTitle, { color: colors.text }]}>Recente transacties</Text>
        {trades.loading ? <Text style={{ color: colors.textMuted }}>Transacties laden…</Text> : trades.error ? <Text style={{ color: colors.warning }}>{trades.error.message}</Text> : trades.data.length === 0 ? <Text style={{ color: colors.textMuted }}>Geen transacties beschikbaar voor deze bot.</Text> : trades.data.filter(trade => trade.symbol === bot.symbol).map(trade => <View key={trade.id} style={{ borderBottomWidth: 1, borderColor: colors.borderSubtle, paddingVertical: 10 }}>
          <Text style={{ color: colors.text }}>{trade.side} · {trade.qty} {trade.symbol}</Text>
          <Text style={{ color: colors.textMuted }}>{trade.amount_eur == null ? 'Bedrag niet beschikbaar' : formatEUR(trade.amount_eur)} · {formatCheckedAt(trade.executed_at)}</Text>
        </View>)}
      </View>
      <View style={{ gap: theme.spacing.sm }}>
        <View style={{ flexDirection: 'row', gap: theme.spacing.sm }}>
          <View style={{ flex: 1 }}>
            <AutomationDetailMetric label="Status" value={state.label} />
          </View>
          <View style={{ flex: 1 }}>
            <AutomationDetailMetric label="Laatst gewijzigd" value={formatCheckedAt(bot.updatedAt)} />
          </View>
        </View>
        <View style={{ flexDirection: 'row', gap: theme.spacing.sm }}>
          <View style={{ flex: 1 }}>
            <AutomationDetailMetric label="Mode" value={bot.mode || '—'} />
          </View>
          <View style={{ flex: 1 }}>
            <AutomationDetailMetric label="Kapitaal" value={bot.isLive ? 'Live' : 'Paper'} />
          </View>
        </View>
        <View style={{ flexDirection: 'row', gap: theme.spacing.sm }}>
          <View style={{ flex: 1 }}>
            <AutomationDetailMetric label="Budget" value={formatEUR(bot.budgetTotal)} />
          </View>
          <View style={{ flex: 1 }}>
            <AutomationDetailMetric label="Exposure" value={formatEUR(bot.exposure)} />
          </View>
        </View>
      </View>

      <View
        style={{
          borderColor: colors.borderSubtle,
          borderRadius: theme.radius.card,
          borderWidth: 1,
          padding: theme.spacing.md,
        }}
      >
        <Text style={[typography.sectionTitle, { color: colors.text }]}>Wat je nu ziet</Text>
        <Text style={[typography.body, { color: colors.textMuted, marginTop: theme.spacing.xs }]}>
          {bot.isActive
            ? `${bot.name} draait momenteel ${bot.isLive ? 'met live kapitaal' : 'in paper mode'} en heeft zichtbare exposure van ${formatEUR(bot.exposure)}.`
            : `${bot.name} staat nu niet actief. Controleer of budget, setupkwaliteit en execution mode nog kloppen voordat je hem opnieuw activeert.`}
        </Text>
        <Text style={[typography.body, { color: colors.textMuted, marginTop: theme.spacing.xs }]}>
          {bot.budgetTotal > 0
            ? `Het ingestelde budget is ${formatEUR(bot.budgetTotal)}.`
            : 'Er staat nog geen bruikbaar budget op deze botconfiguratie.'}
        </Text>
      </View>

      <View style={{ gap: theme.spacing.sm }}>
        <Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            await onEdit();
          }}
          style={{
            alignItems: 'center',
            backgroundColor: colors.surfaceMuted,
            borderColor: colors.borderSubtle,
            borderRadius: theme.radius.button,
            borderWidth: 1,
            paddingHorizontal: theme.spacing.md,
            paddingVertical: theme.spacing.sm,
          }}
        >
          <Text style={[typography.actionStrong, { color: colors.text }]}>Bot bewerken</Text>
        </Pressable>
        {showChatAction ? (<Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            onAskFinn();
          }}
          style={{
            alignItems: 'center',
            backgroundColor: colors.accent,
            borderRadius: theme.radius.button,
            paddingHorizontal: theme.spacing.md,
            paddingVertical: theme.spacing.sm,
          }}
        >
          <Text style={{ color: theme.colors.white, fontSize: 14, fontWeight: '700', letterSpacing: 0.3 }}>
            Vraag CFO om extra botuitleg
          </Text>
        </Pressable>) : null}
      </View>
    </View>
  );
}

function AutomationBotEditSheet({
  bot,
  configFresh,
  onAskFinn,
  onClose,
  onSaved,
}: {
  bot: AutomationBot;
  configFresh: boolean;
  onAskFinn: () => void;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [name, setName] = useState(bot.name);
  const [mode, setMode] = useState(bot.mode || 'auto');
  const [isActive, setIsActive] = useState(bot.isActive);
  const [isLive, setIsLive] = useState(bot.isLive);
  const [brokerBinding,setBrokerBinding]=useState<BrokerBinding>({broker_connection_id:bot.brokerConnectionId??null,broker_credential_version:bot.brokerCredentialVersion??null});
  const [brokerValid,setBrokerValid]=useState(false);
  const [budgetTotal, setBudgetTotal] = useState(formatBotMoneyInput(bot.budgetTotal));
  const [budgetDailyLimit, setBudgetDailyLimit] = useState(formatBotMoneyInput(bot.budgetDailyLimit));
  const [budgetMinOrder, setBudgetMinOrder] = useState(formatBotMoneyInput(bot.budgetMinOrder));
  const [budgetMaxOrder, setBudgetMaxOrder] = useState(formatBotMoneyInput(bot.budgetMaxOrder));
  const [riskProfile, setRiskProfile] = useState(bot.riskProfile || 'balanced');
  const [maxExposure, setMaxExposure] = useState(formatBotMoneyInput(bot.maxAssetExposurePct));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [riskConfirmation, setRiskConfirmation] = useState<{
    payload: Record<string, unknown>;
    reasons: string[];
  } | null>(null);

  useEffect(() => {
    setName(bot.name);
    setMode(bot.mode || 'auto');
    setIsActive(bot.isActive);
    setIsLive(bot.isLive);
    setBrokerBinding({broker_connection_id:bot.brokerConnectionId??null,broker_credential_version:bot.brokerCredentialVersion??null});
    setBudgetTotal(formatBotMoneyInput(bot.budgetTotal));
    setBudgetDailyLimit(formatBotMoneyInput(bot.budgetDailyLimit));
    setBudgetMinOrder(formatBotMoneyInput(bot.budgetMinOrder));
    setBudgetMaxOrder(formatBotMoneyInput(bot.budgetMaxOrder));
    setRiskProfile(bot.riskProfile || 'balanced');
    setMaxExposure(formatBotMoneyInput(bot.maxAssetExposurePct));
    setError(null);
    setRiskConfirmation(null);
  }, [bot]);

  useEffect(() => {
    setRiskConfirmation(null);
  }, [name, mode, isActive, isLive, budgetTotal, budgetDailyLimit,
    budgetMinOrder, budgetMaxOrder, riskProfile, maxExposure,brokerBinding]);

  async function handleSave() {
    if (!configFresh || !bot.updatedAt) {
      setError('Botinstellingen konden niet worden ververst. Vernieuw de pagina en probeer het opnieuw.');
      return;
    }
    if(isLive&&isActive&&!brokerValid){setError("Kies een beschikbare brokerrekening.");return;}
    const trimmedName = name.trim();
    const parsedBudget = parseBotMoneyInput(budgetTotal);
    const parsedDailyLimit = parseBotMoneyInput(budgetDailyLimit);
    const parsedMinOrder = parseBotMoneyInput(budgetMinOrder);
    const parsedMaxOrder = parseBotMoneyInput(budgetMaxOrder);
    const parsedMaxExposure = parseBotMoneyInput(maxExposure);

    if (!trimmedName) {
      setError('Botnaam mag niet leeg zijn.');
      return;
    }

    if (parsedBudget === null || parsedBudget < 0) {
      setError('Vul een geldig budget in.');
      return;
    }

    if (parsedDailyLimit === null || parsedDailyLimit < 0) {
      setError('Vul een geldige daglimiet in.');
      return;
    }

    if (parsedDailyLimit > parsedBudget) {
      setError('Daglimiet mag niet groter zijn dan het totale budget.');
      return;
    }

    if (parsedMinOrder === null || parsedMinOrder < 0 || parsedMaxOrder === null || parsedMaxOrder < 0) {
      setError('Vul geldige minimale en maximale orderbedragen in.');
      return;
    }

    if (parsedMinOrder > parsedMaxOrder || parsedMaxOrder > parsedBudget) {
      setError('De minimale order mag niet hoger zijn dan de maximale order; de maximale order mag niet hoger zijn dan het totale budget.');
      return;
    }

    if (isActive && (isLive || mode !== 'manual')
        && (parsedBudget === 0 || parsedDailyLimit === 0 || parsedMinOrder === 0 || parsedMaxOrder === 0)) {
      setError('Een actieve Live- of automatische bot heeft een totaalbudget, daglimiet en minimale en maximale order nodig.');
      return;
    }

    if (parsedMaxExposure === null || parsedMaxExposure < 0 || parsedMaxExposure > 100) {
      setError('Max exposure moet tussen 0 en 100% liggen.');
      return;
    }

    const payload = {
        expected_updated_at: bot.updatedAt,
        name: trimmedName,
        mode,
        is_active: isActive,
        is_live: isLive,
        broker_connection_id:isLive?brokerBinding.broker_connection_id:null,
        broker_credential_version:isLive?brokerBinding.broker_credential_version:null,
        budget_total_eur: parsedBudget,
        budget_daily_limit_eur: parsedDailyLimit,
        budget_min_order_eur: parsedMinOrder,
        budget_max_order_eur: parsedMaxOrder,
        risk_profile: riskProfile,
        max_asset_exposure_pct: parsedMaxExposure,
      };
    setSaving(true);
    setError(null);
    setRiskConfirmation(null);

    try {
      await intelligenceApi.updateBotConfig(bot.id, payload);
      await triggerHaptic('success');
      await onSaved();
    } catch (nextError) {
      const acknowledgement = botRiskAcknowledgement(nextError);
      if (acknowledgement) {
        setRiskConfirmation({ payload, reasons: acknowledgement.reasons });
      } else {
        setError(botUpdateErrorMessage(nextError));
      }
    } finally {
      setSaving(false);
    }
  }

  async function confirmRiskIncrease() {
    if (!riskConfirmation || saving) return;
    if (!configFresh) {
      setError('Botinstellingen konden niet worden ververst. Vernieuw de pagina en probeer het opnieuw.');
      setRiskConfirmation(null);
      return;
    }
    const { payload } = riskConfirmation;
    setSaving(true);
    setError(null);
    setRiskConfirmation(null);
    try {
      await intelligenceApi.updateBotConfig(bot.id, { ...payload, risk_acknowledged: true });
      await triggerHaptic('success');
      await onSaved();
    } catch (nextError) {
      setError(botUpdateErrorMessage(nextError));
    } finally {
      setSaving(false);
    }
  }

  return (
    <View style={{ gap: theme.spacing.md }}>
      <View
        style={{
          backgroundColor: colors.surfaceMuted,
          borderColor: colors.borderSubtle,
          borderRadius: theme.radius.card,
          borderWidth: 1,
          padding: theme.spacing.md,
        }}
      >
        <Text style={[typography.eyebrow, { color: colors.textDim }]}>Handmatig bewerken</Text>
        <Text style={[typography.body, { color: colors.textMuted, marginTop: theme.spacing.xs }]}>
          Pas hier direct de basisinstellingen van deze bot aan. CFO blijft beschikbaar voor extra uitleg, maar niet meer als verplichte edit-route.
        </Text>
      </View>

      <View style={{ gap: theme.spacing.sm }}>
        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Botnaam</Text>
          <TextInput
            autoCapitalize="words"
            onChangeText={setName}
            placeholder="Naam van de bot"
            placeholderTextColor={colors.textDim}
            style={[
              styles.automationEditInput,
              {
                backgroundColor: colors.surfaceMuted,
                borderColor: colors.borderSubtle,
                color: colors.text,
              },
            ]}
            value={name}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Status</Text>
          <SegmentedControl
            compact
            items={[
              { key: 'active', label: 'Actief' },
              { key: 'paused', label: 'Gepauzeerd' },
            ]}
            selected={isActive ? 'active' : 'paused'}
            onChange={(value) => setIsActive(value === 'active')}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Mode</Text>
          <SegmentedControl
            compact
            items={[
              { key: 'auto', label: 'Auto' },
              { key: 'semi-auto', label: 'Semi-auto' },
              { key: 'manual', label: 'Manual' },
            ]}
            selected={mode === 'manual' || mode === 'semi-auto' ? mode : 'auto'}
            onChange={(value) => setMode(value as string)}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Kapitaal</Text>
          <SegmentedControl
            compact
            items={[
              { key: 'paper', label: 'Paper' },
              { key: 'live', label: 'Live' },
            ]}
            selected={isLive ? 'live' : 'paper'}
            onChange={(value) => {setIsLive(value === 'live');if(value!=='live')setBrokerBinding({broker_connection_id:null,broker_credential_version:null});}}
          />
        </View>

        {isLive?<BrokerAccountPicker binding={brokerBinding} onChange={setBrokerBinding} onValidityChange={setBrokerValid} locked={Boolean(bot.brokerConnectionId)}/>:null}
        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Totaal budget (EUR)</Text>
          <TextInput
            keyboardType="decimal-pad"
            onChangeText={setBudgetTotal}
            placeholder="0"
            placeholderTextColor={colors.textDim}
            style={[
              styles.automationEditInput,
              {
                backgroundColor: colors.surfaceMuted,
                borderColor: colors.borderSubtle,
                color: colors.text,
              },
            ]}
            value={budgetTotal}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Daglimiet (EUR)</Text>
          <TextInput
            keyboardType="decimal-pad"
            onChangeText={setBudgetDailyLimit}
            placeholder="0"
            placeholderTextColor={colors.textDim}
            style={[
              styles.automationEditInput,
              {
                backgroundColor: colors.surfaceMuted,
                borderColor: colors.borderSubtle,
                color: colors.text,
              },
            ]}
            value={budgetDailyLimit}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Minimale order (EUR)</Text>
          <TextInput
            keyboardType="decimal-pad"
            onChangeText={setBudgetMinOrder}
            placeholder="0"
            placeholderTextColor={colors.textDim}
            style={[styles.automationEditInput, { backgroundColor: colors.surfaceMuted,
              borderColor: colors.borderSubtle, color: colors.text }]}
            value={budgetMinOrder}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Maximale order (EUR)</Text>
          <TextInput
            keyboardType="decimal-pad"
            onChangeText={setBudgetMaxOrder}
            placeholder="0"
            placeholderTextColor={colors.textDim}
            style={[styles.automationEditInput, { backgroundColor: colors.surfaceMuted,
              borderColor: colors.borderSubtle, color: colors.text }]}
            value={budgetMaxOrder}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Risk profile</Text>
          <SegmentedControl
            compact
            items={[
              { key: 'conservative', label: 'Conservatief' },
              { key: 'balanced', label: 'Balanced' },
              { key: 'aggressive', label: 'Agressief' },
            ]}
            selected={
              riskProfile === 'conservative' || riskProfile === 'aggressive'
                ? riskProfile
                : 'balanced'
            }
            onChange={(value) => setRiskProfile(value as string)}
          />
        </View>

        <View>
          <Text style={[typography.metricLabel, { color: colors.textDim, marginBottom: theme.spacing.xs }]}>Max exposure (%)</Text>
          <TextInput
            keyboardType="decimal-pad"
            onChangeText={setMaxExposure}
            placeholder="100"
            placeholderTextColor={colors.textDim}
            style={[
              styles.automationEditInput,
              {
                backgroundColor: colors.surfaceMuted,
                borderColor: colors.borderSubtle,
                color: colors.text,
              },
            ]}
            value={maxExposure}
          />
        </View>
      </View>

      {error ? (
        <View
          style={{
            backgroundColor: colors.surfaceMuted,
            borderColor: colors.danger,
            borderRadius: theme.radius.card,
            borderWidth: 1,
            padding: theme.spacing.sm,
          }}
        >
          <Text style={[typography.body, { color: colors.danger }]}>{error}</Text>
        </View>
      ) : null}

      {riskConfirmation ? (
        <View style={{ backgroundColor: colors.surfaceMuted, borderColor: colors.warning,
          borderRadius: theme.radius.card, borderWidth: 1, gap: theme.spacing.sm,
          padding: theme.spacing.md }}>
          <Text style={[typography.actionStrong, { color: colors.text }]}>Bevestig de hogere botrisico’s</Text>
          {riskConfirmation.reasons.map((reason, index) => (
            <Text key={`${index}-${reason}`} style={[typography.body, { color: colors.textMuted }]}>• {reason}</Text>
          ))}
          <Text style={[typography.body, { color: colors.textMuted }]}>Dit kan Live-handel of automatische uitvoering inschakelen. Controleer de exchange, budgetten en open exposure.</Text>
          <Pressable disabled={saving} onPress={confirmRiskIncrease}
            style={[styles.automationEditPrimaryButton, { opacity: saving ? 0.7 : 1 }]}>
            <Text style={styles.automationEditPrimaryButtonText}>{saving ? 'Opslaan...' : 'Ik bevestig deze wijziging'}</Text>
          </Pressable>
        </View>
      ) : null}

      <View style={{ gap: theme.spacing.sm }}>
        <Pressable
          disabled={saving || Boolean(riskConfirmation)}
          onPress={handleSave}
          style={[
            styles.automationEditPrimaryButton,
            { opacity: saving || riskConfirmation ? 0.7 : 1 },
          ]}
        >
          <Text style={styles.automationEditPrimaryButtonText}>{saving ? 'Opslaan...' : 'Bot opslaan'}</Text>
        </Pressable>
        <Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            onAskFinn();
          }}
          style={[
            styles.automationEditSecondaryButton,
            {
              backgroundColor: colors.surfaceMuted,
              borderColor: colors.borderSubtle,
            },
          ]}
        >
          <Text style={[typography.actionStrong, { color: colors.text }]}>Vraag CFO om extra botuitleg</Text>
        </Pressable>
        <Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            onClose();
          }}
          style={styles.automationEditCancelWrap}
        >
          <Text style={[typography.bodyStrong, { color: colors.textDim }]}>Annuleren</Text>
        </Pressable>
      </View>
    </View>
  );
}

function AutomationDetailMetric({
  label,
  value,
}: {
  label: string;
  value: string;
}) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);

  return (
    <View
      style={{
        backgroundColor: colors.surfaceMuted,
        borderColor: colors.borderSubtle,
        borderRadius: theme.radius.card,
        borderWidth: 1,
        gap: 4,
        padding: theme.spacing.sm,
      }}
    >
      <Text style={[typography.metricLabel, { color: colors.textDim }]}>{label}</Text>
      <Text style={[typography.bodyStrong, { color: colors.text }]}>{value}</Text>
    </View>
  );
}

function AutomationBotsSection({
  bots,
  colors,
  filter,
  liveCount,
  onAskFinn,
  onChangeFilter,
  onDeleteBot,
  onEditBot,
  onOpenActions,
  selectedBotId,
  renderDetails,
}: {
  bots: AutomationBot[];
  colors: ReturnType<typeof preferenceColors>;
  filter: AutomationFilter;
  liveCount: number;
  onAskFinn: (bot: AutomationBot) => void;
  onChangeFilter: (value: AutomationFilter) => void;
  onDeleteBot: (bot: AutomationBot) => void;
  onEditBot: (bot: AutomationBot) => void | Promise<void>;
  onOpenActions: (bot: AutomationBot) => void | Promise<void>;
  selectedBotId?: number;
  renderDetails: (bot: AutomationBot) => ReactNode;
}) {
  const { language } = useAppPreferences();
  const { columns } = useWorkspaceLayout();

  return (
    <View style={styles.automationSection}>
      <View style={[styles.automationBotList, columns && { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'flex-start', gap: 20 }]}>
        {bots.map((bot) => (
          <View key={`${bot.id}-${bot.name}`} style={{ width: columns ? '48.8%' : '100%', minWidth: 0 }}>
          <SwipeActionRow
            actions={[
              {
                key: 'edit',
                label: translate(language, 'common.edit'),
                icon: 'edit-3',
                onPress: () => onEditBot(bot),
              },
              {
                key: 'delete',
                label: translate(language, 'common.delete'),
                icon: 'trash-2',
                tone: 'danger',
                onPress: () => onDeleteBot(bot),
              },
            ]}
          >
            <View style={[styles.automationBotGroup, { borderColor: selectedBotId === bot.id ? colors.accent : colors.borderStrong, backgroundColor: colors.surface }]}>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={bot.name}
              accessibilityState={{ selected: selectedBotId === bot.id, expanded: selectedBotId === bot.id }}
              onPress={() => onAskFinn(bot)}
              style={({ pressed }) => [
                styles.automationBotRow,
                pressed && styles.pressed,
              ]}
            >
              <View style={styles.automationBotLeft}>
                <View style={[styles.automationBotIcon, { backgroundColor: colors.surfaceMuted }]}>
                  <Feather color={colors.accent} name="cpu" size={listRowStandards.iconGlyphSize} />
                </View>
                <View style={styles.automationBotCopy}>
                  <Text style={[styles.automationBotTitle, { color: colors.text }]}>
                    {bot.name}
                  </Text>
                  {([bot.quoteCurrency ? `${bot.symbol}/${bot.quoteCurrency}` : bot.symbol, bot.timeframe, translateFinnTag(language, bot.isLive ? 'Live' : 'Paper')].filter(Boolean).join(' · ')) ? (
                    <Text style={[styles.automationBotMeta, { color: colors.textMuted }]}>
                      {[bot.quoteCurrency ? `${bot.symbol}/${bot.quoteCurrency}` : bot.symbol, bot.timeframe, translateFinnTag(language, bot.isLive ? 'Live' : 'Paper')].filter(Boolean).join(' · ')}
                    </Text>
                  ) : null}
                </View>
              </View>
              <View style={styles.automationBotRight}>
                {(() => {
                  const state = deriveAutomationBotState(bot);
                  return (
                    <>
                      <Text style={[styles.automationBotStatus, { color: state.color(colors) }]}>
                        {state.label}
                      </Text>
                      <Text style={[styles.automationBotAction, { color: colors.accent }]}>
                        {state.action} {selectedBotId === bot.id ? '⌃' : '⌄'}
                      </Text>
                    </>
                  );
                })()}
                <Pressable
                  accessibilityRole="button"
                  accessibilityLabel={`${translate(language, 'common.actions')}: ${bot.name}`}
                  hitSlop={10}
                  onPress={(event) => {
                    event.stopPropagation();
                    onOpenActions(bot);
                  }}
                  style={[styles.automationBotOverflowButton, { borderColor: colors.borderSubtle, backgroundColor: colors.surface }]}
                >
                  <Feather color={colors.textDim} name="more-horizontal" size={15} />
                </Pressable>
              </View>
            </Pressable>
            {selectedBotId === bot.id ? <View style={{ marginTop: 12, paddingTop: 12, borderTopWidth: 1, borderTopColor: colors.borderSubtle }}>{renderDetails(bot)}</View> : null}
            </View>
          </SwipeActionRow></View>
        ))}
      </View>
    </View>
  );
}

function PrimaryAutomationBotCard({
  bot,
  checkedAt,
  colors,
  decision,
  onAskFinn,
  onReviewTrade,
  onViewDiagnostics,
}: {
  bot: AutomationBot;
  checkedAt?: string | null;
  colors: ReturnType<typeof preferenceColors>;
  decision: ReturnType<typeof mapBotDecision>;
  onAskFinn: () => void;
  onReviewTrade: () => void;
  onViewDiagnostics: () => void;
}) {
  const { language } = useAppPreferences();
  const missingBudget = bot.budgetTotal <= 0;
  const statusReaction = missingBudget ? translate(language, 'automation.waiting') : decision.guardrail;
  const whyText = missingBudget
    ? translate(language, 'automation.noBudgetWhy')
    : decision.reason;
  const metricCards = [
    {
      key: 'status',
      label: translate(language, 'automation.statusReaction'),
      tone: missingBudget ? ('warning' as StatusTone) : decision.tone,
      value: statusReaction,
    },
    {
      key: 'action',
      label: translate(language, 'automation.marketAction'),
      tone: decision.tone,
      value: decision.action.toUpperCase(),
    },
    { key: 'why', label: translate(language, 'automation.why'), tone: 'neutral' as StatusTone, value: truncate(whyText, 72) },
    {
      key: 'checked',
      label: translate(language, 'automation.lastChecked'),
      tone: 'neutral' as StatusTone,
      value: formatCheckedAt(checkedAt),
    },
  ];

  return (
    <View style={[styles.primaryBotPanel, { backgroundColor: colors.surface, borderColor: colors.borderSubtle }]}>
      <View style={styles.primaryBotHeader}>
        <View style={styles.primaryBotIdentity}>
          <View style={[styles.primaryBotIcon, { backgroundColor: colors.surfaceMuted }]}>
            <Feather color={colors.accent} name="cpu" size={20} />
          </View>
          <View style={styles.primaryBotTitleWrap}>
            <Text style={[styles.sectionEyebrow, { color: colors.textDim }]}>System control</Text>
            <Text style={[styles.primaryBotTitle, { color: colors.text }]}>{bot.name}</Text>
            <Text style={[styles.primaryBotMeta, { color: colors.textMuted }]}>
              {bot.symbol} · {bot.timeframe} · {translateFinnTag(language, bot.isLive ? 'Live' : 'Paper')}
            </Text>
          </View>
        </View>
        <StatusChip
          compact
          label={translate(language, bot.isActive ? 'automation.active' : 'automation.paused')}
          tone={bot.isActive ? 'success' : 'warning'}
        />
      </View>

      <View style={styles.primaryBotBadgeRow}>
        <StatusChip compact label={bot.mode} tone="neutral" />
        <StatusChip
          compact
          label={translate(language, bot.isLive ? 'automation.liveCapital' : 'automation.paperTracking')}
          tone={bot.isLive ? 'danger' : 'accent'}
        />
      </View>

      {missingBudget ? (
        <View style={styles.warningPanel}>
          <Text style={styles.warningEyebrow}>{translate(language, 'automation.directlyVisible')}</Text>
          <Text style={styles.warningTitle}>{translate(language, 'automation.budgetRequired')}</Text>
          <Text style={styles.warningBody}>
            {whyText}
          </Text>
          <Text style={styles.warningNextStep}>{translate(language, 'automation.nextStepAddBudget')}</Text>
        </View>
      ) : null}

      <View style={styles.metricGrid}>
        {metricCards.map((item) => (
          <Pressable
            key={item.key}
            onPress={item.key === 'why' ? onAskFinn : undefined}
            style={[
              styles.metricCard,
              { backgroundColor: colors.surfaceMuted, borderColor: colors.borderSubtle },
            ]}
          >
            <Text style={[styles.metricLabel, { color: colors.textDim }]}>{item.label}</Text>
            <Text style={[styles.metricValue, { color: toneColor(item.tone, colors) }]}>{item.value}</Text>
          </Pressable>
        ))}
      </View>

      <Pressable
        onPress={async () => {
          await triggerHaptic('selection');
          onViewDiagnostics();
        }}
        style={[styles.diagnosticsLink, { borderColor: colors.borderSubtle }]}
      >
        <Feather color={colors.textDim} name="chevron-down" size={16} />
        <Text style={[styles.diagnosticsLinkText, { color: colors.textDim }]}>
          {translate(language, 'automation.viewFullDiagnostics')}
        </Text>
      </Pressable>

      <View style={styles.primaryBotActions}>
        <Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            onReviewTrade();
          }}
          style={[styles.secondaryAction, { backgroundColor: colors.surfaceMuted, borderColor: colors.borderSubtle }]}
        >
          <Text style={[styles.secondaryActionText, { color: colors.text }]}>{translate(language, 'automation.trade')}</Text>
        </Pressable>
        <Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            onAskFinn();
          }}
          style={styles.primaryAction}
        >
          <Text style={styles.primaryActionText}>{translate(language, 'automation.askFinn')}</Text>
        </Pressable>
      </View>
    </View>
  );
}

function AutomationBotList({
  bots,
  colors,
  filter,
  onAskFinn,
  onChangeFilter,
}: {
  bots: AutomationBot[];
  colors: ReturnType<typeof preferenceColors>;
  filter: AutomationFilter;
  onAskFinn: (bot: AutomationBot) => void;
  onChangeFilter: (value: AutomationFilter) => void;
}) {
  const { language } = useAppPreferences();
  const automationFilters: Array<{ key: AutomationFilter; label: string }> = [
    { key: 'all', label: translate(language, 'automation.filter.all') },
    { key: 'active', label: translate(language, 'automation.filter.active') },
    { key: 'paused', label: translate(language, 'automation.filter.paused') },
  ];
  return (
    <View style={styles.listSection}>
      <View style={styles.listSectionHeader}>
        <View>
          <Text style={[styles.sectionEyebrow, { color: colors.textDim }]}>My bots</Text>
          <Text style={[styles.listSubtitle, { color: colors.textMuted }]}>
            Overview and management of your active trading strategies.
          </Text>
        </View>
      </View>

      <SegmentedControl
        compact
        items={automationFilters.map((item) => ({ key: item.key, label: item.label }))}
        selected={filter}
        onChange={(value: AutomationFilter) => onChangeFilter(value)}
      />

      <View style={styles.botList}>
        {bots.map((bot) => (
          <Pressable
            key={`${bot.id}-${bot.name}`}
            onPress={async () => {
              await triggerHaptic('selection');
              onAskFinn(bot);
            }}
            style={[styles.botRow, { borderColor: colors.borderSubtle }]}
          >
            <View style={styles.botRowLeft}>
              <View style={[styles.botRowIcon, { backgroundColor: colors.surfaceMuted }]}>
                <Feather color={colors.accent} name="cpu" size={16} />
              </View>
              <View style={styles.botRowCopy}>
                <Text numberOfLines={2} style={[styles.botRowTitle, { color: colors.text }]}>
                  {bot.name}
                </Text>
                <Text style={[styles.botRowMeta, { color: colors.textMuted }]}>
                  {bot.symbol} · {bot.timeframe} · {translateFinnTag(language, bot.isLive ? 'Live' : 'Paper').toUpperCase()}
                </Text>
              </View>
            </View>

            <View style={styles.botRowRight}>
              <Text
                style={[
                  styles.botRowStatus,
                  { color: bot.isActive ? theme.colors.success : colors.textDim },
                ]}
              >
                {translate(language, bot.isActive ? 'automation.active' : 'automation.paused')}
              </Text>
              <Text style={[styles.botRowAction, { color: colors.accent }]}>
                {translate(language, bot.isActive ? 'automation.hold' : 'automation.review')}
              </Text>
              <Feather color={colors.textDim} name="chevron-right" size={16} />
            </View>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

function asArray(value: unknown): UnknownRecord[] {
  return Array.isArray(value) ? value.filter(isRecord) : isRecord(value) ? [value] : [];
}

function isRecord(value: unknown): value is UnknownRecord {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value);
}

function extractRecord(source?: unknown) {
  if (Array.isArray(source)) return source.find(isRecord);
  return isRecord(source) ? source : undefined;
}

function mapAutomationBots(configs: UnknownRecord[], portfolios: UnknownRecord[]): AutomationBot[] {
  return configs.map((config, index) => {
    const id = readNumber(config, ['id', 'bot_id'], index + 1);
    const portfolio = portfolios.find((item) => readNumber(item, ['bot_id', 'id'], -1) === id) || {};
    const budget = isRecord(config.budget) ? config.budget : isRecord(portfolio.budget) ? portfolio.budget : {};
    const stats = isRecord(portfolio.stats) ? portfolio.stats : {};
    const strategy = isRecord(config.strategy) ? config.strategy : {};
    const setup = isRecord(strategy.setup) ? strategy.setup : {};

    return {
      budgetDailyLimit: readNumber(budget, ['daily_limit_eur', 'budget_daily_limit_eur'], readNumber(config, ['budget_daily_limit_eur'], 0)),
      budgetMinOrder: readNumber(budget, ['min_order_eur', 'budget_min_order_eur'], readNumber(config, ['budget_min_order_eur'], 0)),
      budgetMaxOrder: readNumber(budget, ['max_order_eur', 'budget_max_order_eur'], readNumber(config, ['budget_max_order_eur'], 0)),
      budgetTotal: readNumber(budget, ['total_eur', 'budget_total_eur'], readNumber(config, ['budget_total_eur', 'budget_total'], Number.NaN)),
      exposure: readNumber(
        stats,
        ['position_value_eur', 'value_eur', 'invested_eur'],
        readNumber(portfolio, ['position_value_eur', 'value_eur', 'invested_eur'], Number.NaN),
      ),
      id,
      updatedAt: readString(config, ['updated_at'], '') || null,
      isActive: readBool(config, ['is_active', 'active'], false),
      isLive: readBool(config, ['is_live', 'live'], false),
      brokerConnectionId:(typeof config.broker_connection_id==='number'?config.broker_connection_id:null),
      brokerCredentialVersion:(typeof config.broker_credential_version==='number'?config.broker_credential_version:null),
      maxAssetExposurePct: readNumber(budget, ['max_asset_exposure_pct'], readNumber(config, ['max_asset_exposure_pct'], 100)),
      mode: readString(config, ['mode', 'execution_mode'], ''),
      name: readString(config, ['name', 'bot_name'], 'Bot'),
      riskProfile: readString(config, ['risk_profile'], 'balanced'),
      symbol: readString(config, ['symbol', 'asset'], ''),
      quoteCurrency: readString(config, ['quote_currency'], '') || (isRecord(config.market) ? readString(config.market, ['quote_currency'], '') : '') || null,
      timeframe: readString(setup, ['timeframe'], readString(config, ['timeframe', 'frequency'], '')).toUpperCase(),
    };
  });
}

function mapOverviewAutomationBots(overview?: MobileOverviewResponse): AutomationBot[] {
  if (!overview) return [];

  return overview.active_bots.map((bot) => ({
    budgetDailyLimit: 0,
    budgetMinOrder: 0,
    budgetMaxOrder: 0,
    budgetTotal: 0,
    exposure: bot.position_value_eur ?? bot.invested_eur ?? Number.NaN,
    id: bot.bot_id,
    updatedAt: null,
    isActive: bot.is_active,
    isLive: bot.is_live,
    maxAssetExposurePct: 100,
    mode: '',
    name: bot.name,
    riskProfile: 'balanced',
    symbol: bot.symbol,
    quoteCurrency: null,
    timeframe: '',
  }));
}

function mergeAutomationBots(primary: AutomationBot[], fallback: AutomationBot[]) {
  if (primary.length === 0) return [];

  const fallbackById = new Map<number, AutomationBot>();
  fallback.forEach((bot) => fallbackById.set(bot.id, bot));
  const merged = primary.map((bot) => {
    const overviewBot = fallbackById.get(bot.id);
    if (!overviewBot) return bot;

    return {
      ...overviewBot,
      ...bot,
      exposure: Number.isFinite(bot.exposure) ? bot.exposure : overviewBot.exposure,
      isActive: bot.isActive,
      isLive: bot.isLive,
      maxAssetExposurePct: bot.maxAssetExposurePct,
      name: bot.name || overviewBot.name,
      riskProfile: bot.riskProfile || overviewBot.riskProfile,
      symbol: bot.symbol || overviewBot.symbol,
    };
  });

  const seen = new Set<number>();
  return merged.filter((bot) => {
    if (seen.has(bot.id)) return false;
    seen.add(bot.id);
    return true;
  });
}

function filterAutomationBots(bots: AutomationBot[], filter: AutomationFilter) {
  if (filter === 'active') return bots.filter((bot) => bot.isActive);
  if (filter === 'paused') return bots.filter((bot) => !bot.isActive);
  return bots;
}

function needsAutomationReview(bot: AutomationBot) {
  return !bot.isActive && bot.exposure <= 0;
}

function sortAutomationBots(bots: AutomationBot[], activeAsset: string) {
  return [...bots].sort((left, right) => {
    const leftRank = automationBotRank(left, activeAsset);
    const rightRank = automationBotRank(right, activeAsset);
    if (leftRank !== rightRank) return leftRank - rightRank;
    return left.name.localeCompare(right.name);
  });
}

function automationBotRank(bot: AutomationBot, activeAsset: string) {
  const assetBonus = bot.symbol === activeAsset ? -0.5 : 0;
  const state = deriveAutomationBotState(bot).kind;
  if (state === 'paused') return 0 + assetBonus;
  if (state === 'active') return 1 + assetBonus;
  return 2 + assetBonus;
}

function deriveAutomationBotState(bot: AutomationBot) {
  if (bot.isActive) {
    return {
      action: 'Details',
      color: (colors: ReturnType<typeof preferenceColors>) => colors.success,
      kind: 'active' as const,
      label: 'Actief',
    };
  }
  if (bot.exposure > 0 || bot.budgetTotal > 0) {
    return {
      action: 'Bekijken',
      color: (colors: ReturnType<typeof preferenceColors>) => colors.textDim,
      kind: 'off' as const,
      label: 'Uit',
    };
  }
  return {
    action: 'Review',
    color: (colors: ReturnType<typeof preferenceColors>) => colors.danger,
    kind: 'paused' as const,
    label: 'Gepauzeerd',
  };
}

function readString(source: UnknownRecord, keys: string[], fallback = '') {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === 'string' && value.trim()) return value.trim();
  }
  return fallback;
}

function readNumber(source: UnknownRecord, keys: string[], fallback = 0) {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === 'number' && Number.isFinite(value)) return value;
    if (typeof value === 'string' && value.trim()) {
      const parsed = Number(value);
      if (Number.isFinite(parsed)) return parsed;
    }
  }
  return fallback;
}

function readBool(source: UnknownRecord, keys: string[], fallback = false) {
  for (const key of keys) {
    const value = source[key];
    if (typeof value === 'boolean') return value;
    if (typeof value === 'number') return value === 1;
    if (typeof value === 'string') return value === 'true' || value === '1';
  }
  return fallback;
}

function truncate(value: string, maxLength: number) {
  if (value.length <= maxLength) return value;
  return `${value.slice(0, maxLength - 1).trimEnd()}…`;
}

function formatCheckedAt(value?: string | null) {
  if (!value) return 'Waiting for sync';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString([], {
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    month: 'short',
  });
}

function formatAutomationCheckedAt(value?: string | null) {
  if (!value) return 'Wacht op sync';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  const diffMs = Date.now() - date.getTime();
  const diffMin = Math.max(1, Math.round(diffMs / 60000));
  if (diffMin < 60) return `${diffMin} min geleden`;
  return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

function formatEUR(value: number) {
  if (!Number.isFinite(value)) return '—';
  return new Intl.NumberFormat('nl-NL', {
    currency: 'EUR',
    maximumFractionDigits: Math.abs(value) >= 100 ? 0 : 2,
    style: 'currency',
  }).format(Number.isFinite(value) ? value : 0);
}

function toneColor(tone: StatusTone, colors: ReturnType<typeof preferenceColors>) {
  if (tone === 'success') return colors.success;
  if (tone === 'warning') return colors.warning;
  if (tone === 'danger') return colors.danger;
  if (tone === 'accent') return colors.accent;
  return colors.text;
}

const styles = StyleSheet.create({
  botFilterTabs: {
    flexDirection: 'row',
    borderWidth: 1,
    borderRadius: 18,
    gap: 4,
    padding: 4,
    marginTop: 8,
  },
  botFilterTab: {
    flex: 1,
    minWidth: 0,
    minHeight: 44,
    borderWidth: 1,
    borderRadius: 12,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 4,
    paddingHorizontal: 8,
    paddingVertical: 6,
  },
  automationBotAction: {
    ...typography.listRowAction,
    letterSpacing: 0.2,
    flexShrink: 1,
  },
  automationEditCancelWrap: {
    alignItems: 'center',
    paddingVertical: theme.spacing.xs,
  },
  automationEditInput: {
    borderRadius: theme.radius.card,
    borderWidth: 1,
    fontSize: 14,
    fontWeight: '600',
    lineHeight: 19,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
  },
  automationEditPrimaryButton: {
    alignItems: 'center',
    backgroundColor: theme.colors.accent,
    borderRadius: theme.radius.button,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
  },
  automationEditPrimaryButtonText: {
    color: theme.colors.white,
    fontSize: 14,
    fontWeight: '700',
    letterSpacing: 0.3,
  },
  automationEditSecondaryButton: {
    alignItems: 'center',
    borderRadius: theme.radius.button,
    borderWidth: 1,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
  },
  automationBotCopy: {
    flex: 1,
    minWidth: 0,
  },
  automationBotIcon: {
    alignItems: 'center',
    borderColor: listRowStandards.iconBorderColor,
    borderRadius: listRowStandards.iconRadius,
    borderWidth: 1,
    height: listRowStandards.iconSize,
    justifyContent: 'center',
    width: listRowStandards.iconSize,
  },
  automationBotLeft: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: listRowStandards.rowGap,
    minWidth: 0,
  },
  automationBotList: {
    gap: 12,
  },
  automationBotMeta: {
    ...typography.listRowMeta,
    marginTop: 1,
  },
  automationBotRight: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 8,
    justifyContent: 'space-between',
  },
  automationBotOverflowButton: {
    alignItems: 'center',
    borderRadius: 14,
    borderWidth: 1,
    height: 44,
    justifyContent: 'center',
    width: 44,
  },
  automationBotGroup: {
    borderWidth: 1,
    borderRadius: 16,
    padding: 12,
  },
  automationBotRow: { gap: 8 },
  pressed: {
    opacity: 0.72,
  },
  automationBotStatus: {
    ...typography.listRowStatus,
    flexShrink: 1,
  },
  automationBotTitle: {
    ...typography.listRowTitle,
  },
  automationBotsHeader: {
    flexWrap: 'wrap',
    gap: 12,
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 0,
  },
  automationBotsTitle: {
    ...typography.sectionTitle,
  },
  automationNewBotLink: {
    color: theme.colors.accent,
    fontSize: 15,
    fontWeight: '600',
    lineHeight: 21,
  },
  automationSafetyLabel: {
    fontSize: 15,
    fontWeight: '500',
    lineHeight: 21,
  },
  automationSafetyLeft: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 12,
  },
  automationSafetyList: {
    marginTop: theme.spacing.md,
  },
  automationSafetyNote: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 10,
    marginTop: theme.spacing.md,
  },
  automationSafetyNoteText: {
    flex: 1,
    ...typography.body,
  },
  automationSafetyRight: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 8,
    marginLeft: theme.spacing.md,
  },
  automationSafetyRow: {
    alignItems: 'center',
    borderBottomWidth: 1,
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingVertical: 14,
  },
  automationSafetyRowLast: {
    borderBottomWidth: 0,
    paddingBottom: 0,
  },
  automationSafetyTitle: {
    ...typography.metricValue,
  },
  automationSafetyValue: {
    ...typography.bodyStrong,
    lineHeight: 20,
  },
  automationSection: {
    paddingHorizontal: 0,
    paddingVertical: theme.spacing.md,
  },
  automationSummaryPill: {
    alignItems: 'center',
    borderRadius: 12,
    borderWidth: 1,
    marginTop: theme.spacing.md,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: 12,
  },
  automationSummaryPillText: {
    ...typography.body,
  },
  botList: {
    gap: theme.spacing.sm,
    marginTop: theme.spacing.md,
    paddingBottom: 120,
  },
  botRow: {
    alignItems: 'center',
    borderBottomWidth: 1,
    flexDirection: 'row',
    gap: 8,
    justifyContent: 'space-between',
    paddingVertical: listRowStandards.rowPaddingY,
  },
  botRowAction: {
    ...typography.listRowAction,
  },
  botRowCopy: {
    flex: 1,
    gap: 2,
    minWidth: 0,
  },
  botRowIcon: {
    alignItems: 'center',
    borderColor: listRowStandards.iconBorderColor,
    borderRadius: listRowStandards.iconRadius,
    borderWidth: 1,
    height: listRowStandards.iconSize,
    justifyContent: 'center',
    width: listRowStandards.iconSize,
  },
  botRowLeft: {
    alignItems: 'center',
    flex: 1,
    flexDirection: 'row',
    gap: 10,
    minWidth: 0,
  },
  botRowMeta: {
    ...typography.listRowMeta,
  },
  botRowRight: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: 6,
    marginLeft: 10,
  },
  botRowStatus: {
    ...typography.listRowStatus,
  },
  botRowTitle: {
    ...typography.listRowTitle,
  },
  diagnosticsLink: {
    alignItems: 'center',
    borderBottomWidth: 1,
    borderTopWidth: 1,
    flexDirection: 'row',
    gap: 8,
    justifyContent: 'center',
    marginTop: theme.spacing.md,
    paddingVertical: theme.spacing.md,
  },
  diagnosticsLinkText: {
    ...typography.chipLabel,
    letterSpacing: 1.1,
  },
  introBody: {
    ...typography.action,
    lineHeight: 22,
  },
  introCopy: {
    flex: 1,
  },
  introHeader: {
    alignItems: 'flex-start',
    flexDirection: 'row',
    gap: theme.spacing.sm,
    justifyContent: 'space-between',
  },
  introPanel: {
    borderRadius: 20,
    borderWidth: 1,
    marginHorizontal: theme.spacing.lg,
    marginTop: theme.spacing.md,
    padding: theme.spacing.md,
  },
  listSection: {
    marginHorizontal: theme.spacing.lg,
    marginTop: theme.spacing.lg,
  },
  listSectionHeader: {
    alignItems: 'flex-start',
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
  listSubtitle: {
    ...typography.subcopy,
    marginTop: 4,
  },
  metricCard: {
    borderRadius: 22,
    borderWidth: 1,
    marginBottom: 12,
    minHeight: 132,
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.md,
    width: '48.75%',
  },
  metricGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    marginTop: theme.spacing.lg,
  },
  metricLabel: {
    ...typography.metricLabelStrong,
    letterSpacing: 1.3,
  },
  metricValue: {
    ...typography.metricValue,
    marginTop: theme.spacing.sm,
  },
  primaryAction: {
    alignItems: 'center',
    backgroundColor: theme.colors.accent,
    borderRadius: theme.radius.pill,
    flex: 1,
    justifyContent: 'center',
    minHeight: 46,
    paddingHorizontal: theme.spacing.md,
  },
  primaryActionText: {
    color: '#FFFFFF',
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1.1,
    textTransform: 'uppercase',
  },
  primaryBotActions: {
    flexDirection: 'row',
    gap: theme.spacing.sm,
    marginTop: theme.spacing.md,
  },
  primaryBotBadgeRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 6,
    marginTop: theme.spacing.sm,
  },
  primaryBotHeader: {
    alignItems: 'flex-start',
    flexDirection: 'row',
    gap: theme.spacing.md,
    justifyContent: 'space-between',
  },
  primaryBotIcon: {
    alignItems: 'center',
    borderRadius: 18,
    height: 40,
    justifyContent: 'center',
    width: 40,
  },
  primaryBotIdentity: {
    flex: 1,
    flexDirection: 'row',
    gap: theme.spacing.sm,
  },
  primaryBotMeta: {
    ...typography.subcopy,
    fontWeight: '700',
    lineHeight: 16,
    marginTop: 4,
  },
  primaryBotPanel: {
    borderRadius: 20,
    borderWidth: 1,
    marginHorizontal: theme.spacing.lg,
    marginTop: theme.spacing.lg,
    padding: theme.spacing.md,
  },
  primaryBotTitle: {
    ...typography.sectionTitle,
    fontWeight: '700',
    lineHeight: 22,
    marginTop: 2,
  },
  primaryBotTitleWrap: {
    flex: 1,
  },
  secondaryAction: {
    alignItems: 'center',
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    flex: 1,
    justifyContent: 'center',
    minHeight: 46,
    paddingHorizontal: theme.spacing.md,
  },
  secondaryActionText: {
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1,
    textTransform: 'uppercase',
  },
  sectionBody: {
    ...typography.bodyStrong,
    marginTop: theme.spacing.xs,
  },
  sectionEyebrow: {
    ...typography.eyebrow,
  },
  sectionTitle: {
    ...typography.cardTitle,
    marginTop: 4,
  },
  stepBody: {
    ...typography.chipLabelCompact,
    fontWeight: '600',
    lineHeight: 13,
    textTransform: 'none',
    marginTop: 1,
  },
  stepCard: {
    alignItems: 'center',
    borderRadius: 14,
    borderWidth: 1,
    flexDirection: 'row',
    marginRight: 6,
    minHeight: 48,
    paddingHorizontal: theme.spacing.sm,
    paddingVertical: 8,
    width: 138,
  },
  stepCopy: {
    flex: 1,
  },
  stepIconWrap: {
    alignItems: 'center',
    borderRadius: 12,
    height: 32,
    justifyContent: 'center',
    marginRight: theme.spacing.sm,
    width: 32,
  },
  stepRail: {
    marginTop: theme.spacing.sm,
  },
  stepRailContent: {
    paddingRight: theme.spacing.md,
  },
  stepTitle: {
    ...typography.subcopy,
    fontWeight: '700',
    lineHeight: 14,
  },
  warningBody: {
    color: '#8A4B00',
    ...typography.bodyLarge,
    fontWeight: '700',
    lineHeight: 20,
    marginTop: theme.spacing.sm,
  },
  warningEyebrow: {
    color: '#C06A00',
    ...typography.metricLabelStrong,
    letterSpacing: 0.8,
  },
  warningNextStep: {
    color: '#B45309',
    ...typography.subcopy,
    fontWeight: '700',
    lineHeight: 18,
    marginTop: theme.spacing.xs,
  },
  warningPanel: {
    backgroundColor: '#FFF7E6',
    borderColor: '#F5D592',
    borderRadius: 24,
    borderWidth: 1,
    marginTop: theme.spacing.lg,
    padding: theme.spacing.md,
  },
  warningTitle: {
    color: '#9A4A00',
    ...typography.cardTitle,
    fontWeight: '700',
    lineHeight: 20,
    marginTop: theme.spacing.xs,
  },
});
