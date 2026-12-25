import { BrokerAccountResult } from '../components/portfolio/BrokerAccountResult';
import { useWorkspaceLayout } from '../hooks/useWorkspaceLayout';
import { ResourceStatus } from '../components/layout/ResourceStatus';
import desktopPortfolioCopy from '../components/workspace/desktopPortfolioCopy.json';
import { Feather } from '@expo/vector-icons';
import { useIsFocused, useNavigation } from '@react-navigation/native';
import { PaperCashTransfer } from '../components/portfolio/PaperCashTransfer';
import { useAuth } from '../auth/AuthProvider';
import { PortfolioPreferencesCard } from '../components/portfolio/PortfolioPreferencesCard';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Line, Polyline } from 'react-native-svg';

import { ScreenContainer } from '../components/layout/ScreenContainer';
import { useApiResource } from '../hooks/useApiResource';
import { translate } from '../i18n';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import { intelligenceApi, type PortfolioOverviewResponse } from '../services/tradamindApi';
import { useFinnOverlay } from '../contexts/FinnOverlayContext';

type RichOverview = PortfolioOverviewResponse & { requestOwnerId: number | null; data: PortfolioOverviewResponse['data'] & { broker_holdings?: {asset:string;quantity:number|null;value_eur:number|null}[]; global: PortfolioOverviewResponse['data']['global'] & {allocations_pct?:Record<string,number>} } };
type Environment = 'paper' | 'live';
type DetailTab = 'positions' | 'transactions' | 'limits';
type Trade = { id: number; side: string; qty: number; symbol: string; amount_eur: number | null; executed_at: string | null };
const isKnown = (value: unknown): value is number => typeof value === 'number' && Number.isFinite(value);

export function PortfolioScreen() {
  const focused = useIsFocused();
  const navigation = useNavigation<any>();
  const { user } = useAuth();
  const ownerId = user?.id ?? null;
  const { appearance, language } = useAppPreferences();
  const layout = useWorkspaceLayout();
  const [historyWidth, setHistoryWidth] = useState(0);
  const colors = preferenceColors(appearance);
  const portfolioCopy = desktopPortfolioCopy[language as keyof typeof desktopPortfolioCopy] || desktopPortfolioCopy.nl;
  const { openFinn } = useFinnOverlay();
  const [environment, setEnvironment] = useState<Environment>('live');
  const [showHelp, setShowHelp] = useState(false);
  const [period, setPeriod] = useState<1 | 7 | 30 | 'all'>(30);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [detailTab, setDetailTab] = useState<DetailTab>('positions');
  const fetchOverview = useCallback(async () => ({ ...await intelligenceApi.portfolioSummary(environment), requestOwnerId: ownerId }) as RichOverview, [environment, ownerId]);
  const overview = useApiResource<RichOverview | null>({ fallbackData: null, fetcher: fetchOverview, synchronize: focused });
  const fetchHistory = useCallback(async () => ({ ...await intelligenceApi.portfolioValueHistory(environment), requestOwnerId: ownerId }), [environment, ownerId]);
  const history = useApiResource({ fallbackData: null, fetcher: fetchHistory, synchronize: focused });
  // Keep responses bound to their requested environment during fast tab changes.
  const historyPoints = ownerId !== null && history.data?.requestOwnerId === ownerId && !overview.error && !history.error && history.data?.environment === environment
    ? history.data.points.filter((point) => isKnown(point.equity_eur) && Number.isFinite(Date.parse(point.ts)))
      .filter((point) => period === 'all' || Date.parse(point.ts) >= Date.now() - period * 86400000)
      .sort((a, b) => Date.parse(a.ts) - Date.parse(b.ts)) : [];
  const data = ownerId !== null && !overview.error && overview.data?.requestOwnerId === ownerId && overview.data?.data?.environment === environment
    ? overview.data.data : null;
  const bots = data?.bots ?? [];
  const selected = bots.find((bot) => bot.bot_id === selectedId);
  const global = data?.global;
  const valuationAvailable = Boolean(data?.valuation_available);
  const result = valuationAvailable && isKnown(global?.realized_pnl) && isKnown(global?.unrealized_pnl)
    ? global.realized_pnl + global.unrealized_pnl : null;
  const locale = language === 'de' ? 'de-DE' : language === 'nl' ? 'nl-NL' : 'en-US';
  const money = (value: number | null | undefined) => isKnown(value)
    ? new Intl.NumberFormat(locale, { style: 'currency', currency: 'EUR', maximumFractionDigits: 2 }).format(value)
    : '—';
  const time = (value: string | null | undefined) => value
    ? new Date(value).toLocaleString(locale, { dateStyle: 'medium', timeStyle: 'short' }) : null;
  const label = (key: string) => translate(language, `portfolio.v2.${key}` as Parameters<typeof translate>[1]);

  useEffect(() => { setSelectedId(null); }, [environment]);
  const tradeResource = useApiResource<Trade[]>({ fallbackData: [],
    enabled: Boolean(ownerId && selectedId && detailTab === 'transactions'), synchronize: focused,
    fetcher: useCallback(async () => selectedId ? intelligenceApi.botTrades(selectedId) : [], [ownerId, environment, selectedId, detailTab]),
  });
  const trades = tradeResource.data;
  const tradesLoading = tradeResource.loading;
  const tradesError = Boolean(tradeResource.error);

  const status = data?.valuation_status === 'unreconciled_live' ? label('unreconciled')
    : data?.valuation_status === 'unverified_ledger' ? label('unverifiedLedger')
    : data?.valuation_status === 'unfunded' ? label('unfunded')
      : data?.valuation_status === 'missing_price' ? label('missingPrice') : null;

  return <ScreenContainer refreshing={overview.refreshing || history.refreshing}
    onRefresh={() => { overview.refresh(); history.refresh(); }}>
    <View style={styles.page}>
    <View style={styles.header}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}>
        <Text accessibilityRole="header" style={[styles.title, { color: colors.text }]}>{translate(language, 'workspace.portfolio')}</Text>
        <Pressable accessibilityRole="button" accessibilityLabel={language === 'nl' ? 'Uitleg over Portfolio' : language === 'de' ? 'Informationen zum Portfolio' : 'About Portfolio'} accessibilityState={{ expanded: showHelp }} onPress={() => setShowHelp(value => !value)} style={{ width: 44, height: 44, alignItems: 'center', justifyContent: 'center' }}><Feather accessible={false} name="info" size={20} color={colors.accent}/></Pressable>
      </View>
      <View style={{flexDirection:'row',gap:8,alignItems:'center'}}><View style={[styles.switch, { borderColor: colors.border }]}>
        {(['live', 'paper'] as Environment[]).map((item) => <Pressable key={item}
          accessibilityRole="button" accessibilityState={{ selected: environment === item }}
          onPress={() => setEnvironment(item)} style={[styles.switchButton, environment === item && { backgroundColor: colors.accent }]}>
          <Text style={{ color: environment === item ? '#fff' : colors.text }}>{label(item)}</Text>
        </Pressable>)}
      </View><Pressable accessibilityRole="button" accessibilityLabel={language==='nl'?'Portfolio vernieuwen':'Refresh portfolio'} onPress={() => { overview.refresh(); history.refresh(); }} style={{borderRadius:12,borderWidth:1,borderColor:colors.border,padding:12}}><Feather name="refresh-cw" size={18} color={colors.text}/></Pressable></View>
    </View>
    {showHelp ? <Text style={{ color: colors.textDim, fontSize: 14, lineHeight: 20 }}>{language === 'nl' ? 'Bekijk je brokerbezit, Paper-portefeuille en botresultaten.' : language === 'de' ? 'Brokerbestände, Paper-Portfolio und Bot-Ergebnisse.' : 'View broker holdings, your Paper portfolio and bot results.'}</Text> : null}
    {overview.loading || overview.refreshing ? <ResourceStatus loading={overview.loading} refreshing={overview.refreshing}/> : null}
    {environment === 'paper' && <Text style={[styles.note, { color: colors.textDim }]}>{label('paperMoney')}</Text>}
    {overview.error && <Text style={[styles.notice, { color: colors.danger }]}>{label('loadError')}</Text>}
    {status && <Text style={[styles.notice, { color: colors.warning }]}>{status}</Text>}
    <View style={{ flexDirection: layout.columns ? 'row' : 'column', gap: 20 }}>
    <View style={[styles.card, { flex: layout.columns ? 1 : undefined, backgroundColor: colors.surface, borderColor: colors.border }]}>
      <Text style={[styles.sectionTitle, { color: colors.text }]}>{translate(language, 'portfolio.capitalOverview')}</Text>

      <View style={styles.metricGrid}>
        <Metric label={label('total')} value={money(valuationAvailable ? global?.total_equity : null)} colors={colors} tablet={layout.tablet} />
        <Metric label={environment === 'live' ? label('brokerCash') : label('cash')} value={money(global?.cash_balance)} colors={colors} tablet={layout.tablet} />
        <Metric label={label('positions')} value={money(global?.current_position_value)} colors={colors} tablet={layout.tablet} />
        {environment==='live'?<BrokerAccountResult focused={focused} tablet={layout.tablet}/>:<Metric label={label('result')} value={money(result)} colors={colors} tablet={layout.tablet} />}
      </View>
      <Text style={[styles.small,{color:colors.textDim}]}>{label('readAt')}: {time(data?.read_at) ?? label('unknown')}</Text>
      {data?.valuation_as_of ? <Text style={[styles.small,{color:colors.textDim}]}>{label('asOf')}: {time(data.valuation_as_of)}</Text>:null}
      {environment === 'live' ? <Text style={[styles.small,{color:colors.textDim}]}>{label('availableCash')}: {money(data?.available_cash_eur)}</Text>:null}
      {environment === 'live' && isKnown(data?.reserved_cash_eur) && data.reserved_cash_eur > 0 &&
        <Text style={[styles.small, { color: colors.textDim }]}>{label('reservedCash')}: {money(data.reserved_cash_eur)}</Text>}
      {data?.balance_time_basis === 'retrieval' && <Text style={[styles.small, { color: colors.textDim }]}>{label('retrievalTimeBasis')}</Text>}
    </View>
    <View style={{ flex: layout.columns ? 1 : undefined, minWidth: 0 }}><PortfolioPreferencesCard environment={environment} cashPercent={valuationAvailable && isKnown(global?.cash_balance) && isKnown(global?.total_equity) && global.total_equity>0 ? 100*global.cash_balance/global.total_equity : null} onEdit={() => navigation.navigate('Settings', { section: 'portfolio', portfolioEnvironment: environment })} allocation={<><View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
      <Text style={[styles.sectionTitle, { color: colors.text }]}>{portfolioCopy.allocationTitle}</Text>
      <PortfolioAllocation allocations={valuationAvailable ? global?.allocations_pct : undefined} cash={valuationAvailable ? global?.cash_balance : null}
        invested={valuationAvailable ? global?.current_position_value : null}
        total={valuationAvailable ? global?.total_equity : null}
        cashLabel={label('cash')} investedLabel={label('positions')} unknown={portfolioCopy.allocationUnavailable} money={money} colors={colors} locale={locale} />
    </View></>} /></View>
    </View>
    <PaperCashTransfer key={ownerId ?? 'anonymous'} environment={environment} summaryEnvironment={data?.environment ?? null} summaryOwnerId={overview.data?.requestOwnerId ?? null} bots={bots} onSaved={() => { void overview.refresh(); void history.refresh(); void tradeResource.refresh(); }} />
    {environment === 'live' && data?.exchange_name ? <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
      <Text style={[styles.sectionTitle,{color:colors.text}]}>Brokerrekening · {data.exchange_name}</Text>
      <Text style={[styles.small,{color:colors.textDim}]}>EUR-cash: {money(global?.cash_balance)}</Text>
      {data.broker_holdings?.length ? <View style={{marginTop:16}}>
        <View style={[styles.holdingRow,{borderBottomColor:colors.border}]}><Text style={[styles.holdingAsset,{color:colors.textDim}]}>{label('asset')}</Text><Text style={[styles.holdingQuantity,{color:colors.textDim}]}>{label('quantity')}</Text><Text style={[styles.holdingValue,{color:colors.textDim}]}>{label('value')}</Text></View>
        {data.broker_holdings.map(holding=><View key={holding.asset} style={[styles.holdingRow,{borderBottomColor:colors.borderSubtle}]}>
          <Text style={[styles.holdingAsset,{color:colors.text,fontWeight:'600'}]}>{holding.asset}</Text><Text style={[styles.holdingQuantity,{color:colors.text}]}>{isKnown(holding.quantity)?new Intl.NumberFormat(locale,{maximumFractionDigits:8}).format(holding.quantity):'—'}</Text><Text style={[styles.holdingValue,{color:colors.text}]}>{money(holding.value_eur)}</Text>
        </View>)}
      </View>:<Text style={[styles.notice,{color:colors.textDim}]}>Geen brokerposities beschikbaar.</Text>}
    </View>:null}
    <View onLayout={event => setHistoryWidth(Math.max(0, event.nativeEvent.layout.width - 40))} style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
      <Text style={[styles.sectionTitle, { color: colors.text }]}>{label('history')}</Text>
      <Text style={[styles.small, { color: colors.textDim }]}>{label('historyHint')}</Text>
      <View style={styles.periods}>{([1, 7, 30, 'all'] as const).map((value) => <Pressable key={value}
        onPress={() => setPeriod(value)} accessibilityRole="button" accessibilityState={{ selected: period === value }}
        style={[styles.periodButton, period === value && styles.periodSelected]}>
        <Text style={{ color: period === value ? '#2563EB' : colors.textDim, fontSize: 12, fontWeight: '700' }}>
          {value === 'all' ? translate(language, 'portfolio.filter.all') : `${value}D`}
        </Text>
      </Pressable>)}</View>
      {historyPoints.length > 0 ? <PortfolioLine points={historyPoints}
        width={Math.max(1, historyWidth)} color={colors.accent} label={label('history')} locale={locale} />
        : <Text style={[styles.notice, { color: colors.textDim }]}>{overview.error || history.error ? label('historyError')
          : environment === 'live' ? label('liveHistoryPending') : label('noHistory')}</Text>}
      {environment === 'live' && historyPoints.length === 1 && <Text style={[styles.notice, { color: colors.textDim }]}>{label('firstLiveHistoryPoint')}</Text>}
    </View>
    <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
      <Text style={[styles.sectionTitle, { color: colors.text }]}>{label('byBot')}</Text>
      {environment === 'live' && <Text style={[styles.small, { color: colors.textDim }]}>{label('liveRowsHint')}</Text>}
      {!overview.loading && !overview.error && bots.length === 0 &&
        <Text style={[styles.notice, { color: colors.textDim }]}>{label('noBots')}</Text>}
      {bots.map((bot) => <Pressable key={bot.bot_id} onPress={() => { setSelectedId(bot.bot_id); setDetailTab('positions'); }}
        style={[styles.botRow, { borderColor: colors.border }]} accessibilityRole="button" accessibilityLabel={`${label('details')}: ${bot.name ?? bot.symbol}`}>
        <View style={styles.assetBadge}><Text style={styles.assetBadgeText}>{(bot.symbol || '·').slice(0, 1)}</Text></View>
        <View style={styles.botName}><Text style={[styles.botTitle, { color: colors.text }]}>{bot.name || bot.symbol}</Text>
          <Text style={[styles.small, { color: colors.textDim }]}>{bot.symbol} · {label(environment)}</Text>
          {bot.valuation_status === 'unverified_ledger' &&
            <Text style={[styles.small, { color: colors.warning }]}>{label('unverifiedLedger')}</Text>}
          <Text style={[styles.small, { color: colors.textDim }]}>{environment === 'paper' && `${label('cash')}: ${money(bot.cash_eur)} · `}{label('positions')}: {money(bot.position_value_eur)}</Text></View>
        <View style={styles.botValue}><Text style={[styles.botTitle, { color: colors.text }]}>{environment === 'paper' ? money(bot.equity) : money(bot.position_value_eur)}</Text>
          <Text style={[styles.small, { color: colors.textDim }]}>{label('result')}: {money(bot.result_eur)}</Text></View>
      </Pressable>)}
    </View>
    {selected && <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
      <View style={styles.header}><Text style={[styles.sectionTitle, { color: colors.text }]}>{selected.name || selected.symbol}</Text>
        <Pressable onPress={() => setSelectedId(null)} accessibilityRole="button"><Text style={{ color: colors.accent }}>{label('close')}</Text></Pressable></View>
      {selected.valuation_status === 'unverified_ledger' &&
        <Text style={[styles.notice, { color: colors.warning }]}>{label('unverifiedLedger')}</Text>}
      <View style={styles.tabs}>{(['positions', 'transactions', 'limits'] as DetailTab[]).map((tab) => <Pressable key={tab} onPress={() => setDetailTab(tab)}
        accessibilityRole="button" accessibilityState={{ selected: detailTab === tab }} style={[styles.tab, { borderColor: colors.border }, detailTab === tab && { backgroundColor: colors.accent }]}>
        <Text style={{ color: detailTab === tab ? '#fff' : colors.text }}>{label(tab)}</Text></Pressable>)}</View>
      {detailTab === 'positions' && <View style={styles.detail}>
        <Text style={{ color: colors.text }}>{label('asset')}: {selected.symbol}</Text>
        <Text style={{ color: colors.text }}>{label('quantity')}: {isKnown(selected.position_qty) ? selected.position_qty.toLocaleString(locale) : '—'}</Text>
        <Text style={{ color: colors.text }}>{label('value')}: {money(selected.position_value_eur)}</Text>
        {selected.position_qty === 0 && <Text style={{ color: colors.textDim }}>{label('noPosition')}</Text>}
        {isKnown(selected.position_qty) && selected.position_qty > 0 && !selected.valuation_available && selected.price_quote_currency && selected.price_quote_currency !== 'EUR' &&
          <Text style={{ color: colors.textDim }}>{label('foreignQuote')}: {selected.price_quote_currency}. {label('conversionNeeded')}</Text>}
        {isKnown(selected.position_qty) && selected.position_qty > 0 && selected.valuation_available && selected.fx_as_of &&
          <Text style={{ color: colors.textDim }}>{label('foreignQuote')}: {selected.price_quote_currency} · {label('conversionAsOf')}: {time(selected.fx_as_of)}</Text>}
      </View>}
      {detailTab === 'transactions' && <View style={styles.detail}>{tradesLoading ? <Text style={{ color: colors.textDim }}>{label('loadingTransactions')}</Text>
        : tradesError ? <Text style={{ color: colors.danger }}>{label('transactionsError')}</Text>
        : trades.length ? trades.map((trade) => <Text key={trade.id} style={{ color: colors.text }}>
        {trade.side === 'buy' ? label('buy') : trade.side === 'sell' ? label('sell') : trade.side} · {trade.qty} {trade.symbol} · {money(trade.amount_eur)} · {time(trade.executed_at)}
      </Text>) : <Text style={{ color: colors.textDim }}>{label('noTransactions')}</Text>}</View>}
      {detailTab === 'limits' && <View style={styles.detail}><Text style={{ color: colors.text }}>{label('budget')}: {money(selected.budget_total_eur)}</Text>
        <Text style={{ color: colors.textDim }}>{label('budgetHint')}</Text></View>}
      <Pressable onPress={() => openFinn({ prefill: `Bespreek mijn opgeslagen ${environment === 'live' ? 'Live' : 'Paper'}-botportfolio ${selected.name || selected.symbol}. Leg de bekende bedragen en ontbrekende gegevens uit.`,
        source: 'portfolio-bot', symbol: selected.symbol || null, quoteCurrency: null })} accessibilityRole="button" style={styles.finnButton}>
        <Text style={{ color: colors.accent, fontWeight: '700' }}>{label('discuss')}</Text>
      </Pressable>
    </View>}
    </View>
  </ScreenContainer>;
}

function PortfolioLine({ points, width, color, label, locale }: {
  points: { ts: string; equity_eur: number }[]; width: number; color: string; label: string; locale: string;
}) {
  const height = 110;
  const values = points.map((point) => point.equity_eur);
  const minimum = Math.min(...values);
  const maximum = Math.max(...values);
  const spread = Math.max(maximum - minimum, 1);
  const first = new Date(points[0].ts).getTime();
  const last = new Date(points[points.length - 1].ts).getTime();
  const x = (point: typeof points[number]) => 10 + (new Date(point.ts).getTime() - first) * (width - 20) / Math.max(last - first, 1);
  const y = (point: typeof points[number]) => height - 10 - (point.equity_eur - minimum) * (height - 20) / spread;
  const segments: string[] = [];
  let current: typeof points = [];
  points.forEach((point, index) => {
    if (index && new Date(point.ts).getTime() - new Date(points[index - 1].ts).getTime() > 90 * 60 * 1000) {
      if (current.length > 1) segments.push(current.map((item) => `${x(item)},${y(item)}`).join(' '));
      current = [];
    }
    current.push(point);
  });
  if (current.length > 1) segments.push(current.map((item) => `${x(item)},${y(item)}`).join(' '));
  return <View style={{ marginTop: 8 }}>
    <Svg width={width} height={height} accessibilityLabel={label}>
      {[0.2, 0.5, 0.8].map((fraction) => <Line key={fraction} x1={0} x2={width} y1={height * fraction} y2={height * fraction} stroke="#E9EEF6" strokeDasharray="3 5" />)}
      {segments.map((segment, index) => <Polyline key={index} points={segment} fill="none" stroke={color} strokeWidth={2} />)}
      {points.map((point, index) => <Circle key={index} cx={x(point)} cy={y(point)} r={points.length === 1 ? 5 : 2} fill={color} />)}
    </Svg>
    <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
      <Text style={{ color, fontSize: 12 }}>{new Date(points[0].ts).toLocaleDateString(locale)}</Text>
      <Text style={{ color, fontSize: 12 }}>{new Date(points[points.length - 1].ts).toLocaleDateString(locale)}</Text>
    </View>
  </View>;
}

function PortfolioAllocation({ allocations, cash, invested, total, cashLabel, investedLabel, unknown, money, colors, locale }: {
  allocations?: Record<string,number>; cash: number | null | undefined; invested: number | null | undefined; total: number | null | undefined;
  cashLabel: string; investedLabel: string; unknown: string; locale: string;
  money: (value: number | null | undefined) => string; colors: ReturnType<typeof preferenceColors>;
}) {
  const available = isKnown(cash) && cash >= 0 && isKnown(invested) && invested >= 0 && isKnown(total) && total > 0
    && Math.abs(cash + invested - total) <= Math.max(0.02, total * 0.000001);
  const verifiedEntries = Object.entries(allocations || {}).filter(([,value])=>isKnown(value)&&value>=0);
  const exact = available && Object.values(allocations || {}).every(value=>isKnown(value)&&value>=0) && verifiedEntries.length>0 && Math.abs(verifiedEntries.reduce((sum,[,value])=>sum+value,0)-100)<0.02;
  const palette=['#315cf5','#0f1b3d','#44a5bd','#8b9bca','#b0c1db'];
  const slices = exact ? verifiedEntries.map(([name,pct],index)=>({label:name==='Cash'?cashLabel:name,value:total!*pct/100,color:palette[index%palette.length]})) : available ? [
    { label: investedLabel, value: invested!, color: '#2563EB' },
    { label: cashLabel, value: cash!, color: '#142341' },
  ] : [];
  if (!available) return <Text style={{color:colors.textDim,fontSize:12,lineHeight:18,marginTop:12}}>{unknown}</Text>;
  const circumference = 2 * Math.PI * 62.5;
  let offset = 0;
  const percent = (value: number) => new Intl.NumberFormat(locale, { style: 'percent', maximumFractionDigits: 1 }).format(value);
  return <View style={styles.allocation}>
    <View style={styles.ring} accessibilityLabel={available ? slices.map((slice) => `${slice.label}: ${percent(slice.value / total!)}`).join(', ') : unknown}>
      <Svg width={176} height={176}>
        <Circle cx={88} cy={88} r={62.5} stroke="#E9EEF6" strokeWidth={27} fill="none" />
        {slices.map((slice) => {
          const fraction = slice.value / total!;
          const dashOffset = -offset * circumference;
          offset += fraction;
          return fraction > 0 && <Circle key={slice.label} cx={88} cy={88} r={62.5} stroke={slice.color} strokeWidth={27} fill="none"
            strokeDasharray={`${fraction * circumference} ${circumference}`} strokeDashoffset={dashOffset} rotation={-90} origin="88,88" />;
        })}
      </Svg>
    </View>
    <View style={styles.legend}>{available ? slices.map((slice) => <View key={slice.label} style={styles.legendItem}>
      <View style={styles.legendTitle}><View style={[styles.legendDot, { backgroundColor: slice.color }]} />
        <Text numberOfLines={1} style={{ color: colors.textDim, fontSize: 12, flex: 1 }}>{slice.label}</Text><Text style={{ color: colors.textDim, fontSize: 12 }}>{percent(slice.value / total!)}</Text></View>
    </View>) : <Text style={{ color: colors.textDim }}>{unknown}</Text>}</View>
  </View>;
}

function Metric({ label, value, colors, tablet }: { label: string; value: string; colors: ReturnType<typeof preferenceColors>; tablet: boolean }) {
  return <View style={[styles.metric, tablet && { flexBasis: '20%', minWidth: 100 }]}><Text style={[styles.small, { color: colors.textDim }]}>{label}</Text>
    <Text style={[styles.metricValue, { color: colors.text }]}>{value}</Text></View>;
}

const styles = StyleSheet.create({
  page: { paddingHorizontal: 0, paddingTop: 0, paddingBottom: 24, gap: 20 },
  holdingRow: {flexDirection:'row',alignItems:'flex-start',borderBottomWidth:1,paddingVertical:12,gap:8},
  holdingAsset: {width:44,fontSize:14,flexShrink:0},
  holdingQuantity: {flex:1,minWidth:0,fontSize:14,fontVariant:['tabular-nums']},
  holdingValue: {flex:1,minWidth:0,fontSize:14,textAlign:'right',fontVariant:['tabular-nums']},
  eyebrow: { fontSize: 12, fontWeight: '600', letterSpacing: 0.5 },
  equity: { fontSize: 40, fontWeight: '700', letterSpacing: -1.5, marginTop: 8 },
  dailyRow: { flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 8, marginBottom: 22 },
  dailyValue: { fontSize: 14, fontWeight: '600' },
  periods: { flexDirection: 'row', marginTop: 18, gap: 8 },
  periodButton: { flex: 1, alignItems: 'center', justifyContent: 'center', minHeight: 44, paddingVertical: 9, borderRadius: 8 },
  periodSelected: { backgroundColor: '#EEF4FF' },
  allocation: { alignItems: 'center', gap: 16, marginTop: 12 },
  ring: { width: 176, height: 176 },
  ringCenter: { position: 'absolute', top: 0, bottom: 0, left: 0, right: 0, alignItems: 'center', justifyContent: 'center' },
  legend: { width: '100%', flexDirection: 'row', flexWrap: 'wrap', gap: 12 },
  legendItem: { flexBasis: '44%', flexGrow: 1, gap: 4 },
  legendTitle: { flexDirection: 'row', alignItems: 'center', gap: 6 },
  legendDot: { width: 7, height: 7, borderRadius: 4 },
  header: { alignItems: 'flex-start', flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', gap: 16 },
  title: { flexShrink: 1, fontSize: 24, lineHeight: 32, fontWeight: '700', letterSpacing: -0.8 },
  switch: { borderWidth: 1, borderRadius: 10, flexDirection: 'row', padding: 3 },
  switchButton: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 14, paddingVertical: 9, borderRadius: 7 },
  note: { fontSize: 12, marginTop: 10, marginBottom: 16 },
  card: { borderRadius: 16, borderWidth: 1, padding: 16, marginBottom: 0 },
  metricGrid: { flexDirection: 'row', flexWrap: 'wrap', gap: 16 },
  metric: { flexBasis: '44%', flexGrow: 1, minWidth: 0 },
  metricValue: { fontSize: 20, fontWeight: '700', marginTop: 4 },
  sectionTitle: { fontSize: 18, fontWeight: '600', marginBottom: 8 },
  small: { fontSize: 12 },
  notice: { fontSize: 14, marginTop: 16, lineHeight: 20 },
  assetBadge: { width: 36, height: 36, borderRadius: 12, alignItems: 'center', justifyContent: 'center', backgroundColor: '#EEF4FF' },
  assetBadgeText: { color: '#2563EB', fontWeight: '700', fontSize: 17 },
  botRow: { flexDirection: 'row', justifyContent: 'space-between', borderTopWidth: 1, paddingVertical: 14, gap: 12 },
  botName: { flex: 1 }, botValue: { alignItems: 'flex-end' }, botTitle: { fontSize: 14, fontWeight: '600' },
  tabs: { flexDirection: 'row', gap: 6, flexWrap: 'wrap', marginTop: 14 },
  tab: { borderWidth: 1, borderRadius: 9, paddingHorizontal: 10, paddingVertical: 8 },
  detail: { gap: 9, marginTop: 16 }, finnButton: { marginTop: 20 },
});
