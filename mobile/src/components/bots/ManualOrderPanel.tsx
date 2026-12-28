import { useEffect, useRef, useState } from 'react';
import { AppState, Pressable, Switch, Text, TextInput, View } from 'react-native';
import { useAuth } from '../../auth/AuthProvider';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { intelligenceApi } from '../../services/tradamindApi';
import { automationBotDecision } from '../../services/automationBotDecision';
import { manualOrderApi } from '../../services/manualOrderApi';
import { orderReviewReady, reviewedOrderPayload, type OrderIntent, type OrderPreview } from '../../services/manualOrderReview';
import { botUpdateErrorMessage } from '../../services/botRiskAcknowledgement';
import { readOrderRecovery, saveOrderRecovery, clearOrderRecovery } from '../../services/manualOrderStorage';
import { acquireManualOrder, releaseManualOrder, acquireBrowserManualOrder } from '../../services/manualOrderCoordinator';
import { terminalManualOrder, parsePendingManualOrder, type PendingManualOrder } from '../../services/manualOrderRecovery';
import brokerCopies from '../../services/brokerAccountsCopy.json';
import { AppButton } from '../buttons/AppButton';

type Bot = { id: number; symbol: string; quoteCurrency: string | null; isLive: boolean; isActive: boolean; brokerConnectionId?:number|null;brokerCredentialVersion?:number|null };
const record = (value: unknown): Record<string, unknown> => value && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : {};
const positive = (value: unknown) => Number.isFinite(Number(value)) && Number(value) > 0;

/** Direct bot order workflow. FINN proposals remain subject to their own server gate. */
export function ManualOrderPanel({ bot, onUpdated }: { bot: Bot; onUpdated: () => void }) {
  const { user } = useAuth();
  const { appearance,language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [open, setOpen] = useState(false);
  const [side, setSide] = useState<'buy' | 'sell'>('buy');
  const [quantity, setQuantity] = useState('');
  const [risk, setRisk] = useState(false);
  const [liveIntent, setLiveIntent] = useState(false);
  const [setupAck, setSetupAck] = useState(false);
  const [indicatorAck, setIndicatorAck] = useState(false);
  const [review, setReview] = useState<{ intent: OrderIntent; preview: OrderPreview; revision: string; at: number; exact: boolean } | null>(null);
  const recoveryKey = `manual_order_pending_${user?.id}_${bot.id}`;
  const [pending, setPending] = useState<PendingManualOrder | null>(null);
  const [recoveryReady, setRecoveryReady] = useState(false);
  useEffect(() => {
    let active = true;
    setRecoveryReady(false);
    readOrderRecovery(recoveryKey).then(value => {
      if (!active) return;
      setPending(value ? parsePendingManualOrder(value) : null);
      setRecoveryReady(true);
    }).catch(() => { if (active) setError('Opgeslagen orderstatus niet leesbaar. Plaats geen nieuwe order.'); });
    return () => { active = false; };
  }, [recoveryKey]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [assessmentPrompt, setAssessmentPrompt] = useState(false);
  const lock = useRef(false);
  const generation = useRef(0);
  const alive = useRef(true);
  const intentKey = useRef<string | null>(null);
  useEffect(() => { alive.current = true; return () => { alive.current = false; generation.current += 1; }; }, []);
  useEffect(() => {
    const sub = AppState.addEventListener('change', state => { if (state !== 'active') { generation.current += 1; setReview(null); setLiveIntent(false); } });
    return () => sub.remove();
  }, []);
  const label = { color: colors.text, fontSize: 14 as const };
  const muted = { color: colors.textMuted, fontSize: 13 as const, lineHeight: 20 };
  function invalidate(resetAcknowledgements = true) { if (resetAcknowledgements) { setSetupAck(false); setIndicatorAck(false); } generation.current += 1; setReview(null); setLiveIntent(false); setResult(null); setError(null); intentKey.current = null; }
  async function freshBot() {
    const data = await intelligenceApi.botConfigs();
    const current = (Array.isArray(data) ? data : []).map(record).find(item => item.id === bot.id);
    if (!current || current.symbol !== bot.symbol || current.is_live !== bot.isLive || current.is_active !== true
      || (bot.isLive && (current.quote_currency !== bot.quoteCurrency || current.broker_connection_id!==bot.brokerConnectionId || current.broker_credential_version!==bot.brokerCredentialVersion || !Number.isSafeInteger(current.broker_connection_id) || !Number.isSafeInteger(current.broker_credential_version)))) throw new Error('Bot gewijzigd of niet actief. Vernieuw eerst de botgegevens.');
    if (typeof current.updated_at !== 'string') throw new Error('Actuele botversie ontbreekt. Vernieuw eerst de botgegevens.');
    return current;
  }
  async function preview() {
    if (lock.current || !recoveryReady || pending || !user || !positive(quantity.replace(',', '.')) || (bot.isLive && !risk)) return;
    lock.current = true; setBusy(true); setError(null); setReview(null); setLiveIntent(false); setResult(null);
    const run = ++generation.current;
    try {
      const existing = await readOrderRecovery(recoveryKey);
      if (existing) {setPending(parsePendingManualOrder(existing));throw new Error('De vorige order moet eerst definitief worden gecontroleerd.');}
      const current = await freshBot();
      let price: number;
      if (bot.isLive) {
        if (!bot.quoteCurrency) throw new Error('Gecontroleerde koersvaluta ontbreekt.');
        const workspace = await intelligenceApi.exactMarketWorkspace(bot.symbol, bot.quoteCurrency);
        if (workspace.market_id !== current.market_id || workspace.quote_currency !== bot.quoteCurrency || workspace.quote?.stale || !positive(workspace.quote?.price)) throw new Error('Actuele koers voor dit exacte handelspaar ontbreekt.');
        price = Number(workspace.quote?.price);
      } else {
        const quote = await manualOrderApi.paperPrice(bot.id);
        if (quote.bot_id !== bot.id || quote.symbol !== bot.symbol || !positive(quote.price_eur)) throw new Error('Gecontroleerde Paper-prijs ontbreekt.');
        price = Number(quote.price_eur);
      }
      if (!alive.current || run !== generation.current) return;
      intentKey.current ||= `mobile-${Date.now()}-${Math.random().toString(36).slice(2)}-${Math.random().toString(36).slice(2)}`;
      const today = bot.isLive ? await intelligenceApi.botToday(bot.symbol) : null;
      const decision = automationBotDecision(record(today).decisions, bot.id, bot.symbol, bot.quoteCurrency);
      const preflight = record(decision?.live_preflight || decision?.preflight);
      const token = decision?.live_preflight_token || decision?.live_preflight_action_id || preflight.token;
      const intent: OrderIntent = { bot_id: bot.id, symbol: bot.symbol, side, quantity: Number(quantity.replace(',', '.')), price,
        price_currency: bot.isLive ? bot.quoteCurrency! : 'EUR', idempotency_key: intentKey.current,
        risk_acknowledged: risk, setup_block_acknowledged: setupAck, missing_indicator_acknowledged: indicatorAck,
        ...(typeof token === 'string' ? {live_preflight_token:token} : {}) };
      const checked = await manualOrderApi.preview(intent, bot.isLive);
      if (alive.current && run === generation.current) setReview({ intent, preview: {price_currency:intent.price_currency,requires_exact_live_binding:bot.isLive && current.market_id != null,...checked}, revision: String(current.updated_at), at: Date.now(), exact: current.market_id != null });
    } catch (e) { if (alive.current && run === generation.current) setError(botUpdateErrorMessage(e)); }
    finally { lock.current = false; if (alive.current) setBusy(false); }
  }
  async function confirm() {
    if (lock.current || !recoveryReady || pending || !review || !orderReviewReady(review.preview, bot.isLive, review.exact) || (bot.isLive && !liveIntent)) return;
    lock.current = true; setBusy(true); setError(null);
    const run = generation.current;
    if (!acquireManualOrder(recoveryKey)) {lock.current=false;setBusy(false);setError('Een andere orderbeoordeling voor deze bot loopt nog.');return;}
    let releaseBrowser = () => {};
    try {
      releaseBrowser = await acquireBrowserManualOrder(recoveryKey);
      const existing = await readOrderRecovery(recoveryKey);
      if (existing) {setPending(parsePendingManualOrder(existing));setReview(null);throw new Error('De vorige order moet eerst definitief worden gecontroleerd.');}
      if (Date.now() - review.at > 60000) throw new Error('Beoordeling verlopen. Vraag een nieuwe preview aan.');
      const current = await freshBot();
      if (String(current.updated_at) !== review.revision) throw new Error('Bot gewijzigd. Vraag een nieuwe preview aan.');
      if (!alive.current || run !== generation.current) return;
      const unresolved: PendingManualOrder = {idempotencyKey: review.intent.idempotency_key, orderId: null};
      // Persist before sending: losing a response or unmounting must not mint a new intent.
      await saveOrderRecovery(recoveryKey, JSON.stringify(unresolved));
      if (!alive.current || run !== generation.current) { await clearOrderRecovery(recoveryKey); return; }
      setPending(unresolved);
      const response = await manualOrderApi.execute(reviewedOrderPayload(review.intent, review.preview));
      if (response.ok === true && terminalManualOrder(response.status)) {
        await clearOrderRecovery(recoveryKey);
        if (alive.current) setPending(null);
      } else {
        const waiting = {...unresolved,orderId:Number.isInteger(response.order_id) ? Number(response.order_id) : null};
        await saveOrderRecovery(recoveryKey, JSON.stringify(waiting));
        if (alive.current) setPending(waiting);
      }
      if (!alive.current || run !== generation.current) return;
      setResult(response); setReview(null); setLiveIntent(false); if (response.ok === true && terminalManualOrder(response.status)) intentKey.current = null;
      onUpdated();
    } catch (e) {
      if (alive.current && run === generation.current) { setError(`${botUpdateErrorMessage(e)} Controleer eerst Alle trades voordat je opnieuw een order beoordeelt.`); setReview(null); }
    } finally { releaseBrowser(); releaseManualOrder(recoveryKey); lock.current = false; if (alive.current) setBusy(false); }
  }
  async function checkPending() {
    if (lock.current || !pending) return;
    if (!acquireManualOrder(recoveryKey)) return;
    lock.current = true; setBusy(true); setError(null);
    let releaseBrowser = () => {};
    try {
      releaseBrowser = await acquireBrowserManualOrder(recoveryKey);
      const state = await manualOrderApi.status(bot.id, pending.idempotencyKey);
      if (state.found && terminalManualOrder(state.status)) {
        const stored = await readOrderRecovery(recoveryKey);
        if (stored && parsePendingManualOrder(stored).idempotencyKey !== pending.idempotencyKey) {
          if (alive.current) setPending(parsePendingManualOrder(stored));
          return;
        }
        await clearOrderRecovery(recoveryKey);
        if (alive.current) {setPending(null);intentKey.current=null;setResult(state);onUpdated();}
      } else if (alive.current) {
        const waiting = {...pending, orderId:state.order_id || pending.orderId};
        await saveOrderRecovery(recoveryKey, JSON.stringify(waiting));
        setPending(waiting);setResult(state);onUpdated();
      }
    } catch (e) {if(alive.current)setError(botUpdateErrorMessage(e));}
    finally {releaseBrowser();releaseManualOrder(recoveryKey);lock.current=false;if(alive.current)setBusy(false);}
  }
  async function assess() {
    if (lock.current || pending || !recoveryReady) return;
    lock.current = true; setBusy(true); setError(null); setAssessmentPrompt(false);
    const run = ++generation.current;
    if (!acquireManualOrder(recoveryKey)) {lock.current=false;setBusy(false);return;}
    let releaseBrowser=()=>{};
    try { releaseBrowser=await acquireBrowserManualOrder(recoveryKey); const existing=await readOrderRecovery(recoveryKey);if(existing){setPending(parsePendingManualOrder(existing));throw new Error('Controleer eerst de vorige order.');} await freshBot(); const response = await manualOrderApi.assess(bot.id, bot.isLive); if (bot.isLive && response.status !== 'assessment_only_no_order') throw new Error('Onverwachte beoordelingsstatus; controleer de bot.'); if (alive.current && run === generation.current) { setResult(response); onUpdated(); } }
    catch (e) { if (alive.current && run === generation.current) setError(botUpdateErrorMessage(e)); }
    finally { releaseBrowser(); releaseManualOrder(recoveryKey); lock.current = false; if (alive.current) setBusy(false); }
  }
  const cash = record(review?.preview.portfolio_cash_context);
  const guards = record(review?.preview.live_order_guardrails || review?.preview.guardrails);
  const broker=record(review?.preview.broker_binding);
  const brokerCopy=brokerCopies[language as keyof typeof brokerCopies]||brokerCopies.en;
  const checks = Array.isArray(guards.checks) ? guards.checks.map(record) : [];
  const ready = review && orderReviewReady(review.preview, bot.isLive, review.exact);
  return <View style={{ borderWidth: 1, borderColor: colors.border, borderRadius: 16, padding: 16, gap: 12 }}>
    <Text style={{ color: colors.text, fontSize: 18, fontWeight: '700' }}>Handmatig handelen · {bot.isLive ? 'Live' : 'Paper'}</Text>
    <Text style={muted}>{bot.isLive ? 'Controleer je exacte handelspaar en de actuele backendcontroles. Live-uitvoering blijft geblokkeerd zolang de backend die niet vrijgeeft.' : 'Beoordeel een aankoop of verkoop met virtueel geld. De server bepaalt de koers, kosten en toegestane hoeveelheid.'}</Text>
    <AppButton label={open ? 'Orderformulier sluiten' : 'Order beoordelen'} disabled={busy || !bot.isActive || !recoveryReady || Boolean(pending)} onPress={() => { invalidate(); setOpen(v => !v); }} />
    {open ? <>
      <View style={{ flexDirection: 'row', gap: 16 }}>{(['buy','sell'] as const).map(value => <Pressable key={value} accessibilityRole="radio" accessibilityState={{checked: side === value}} disabled={busy} onPress={() => { invalidate(); setSide(value); }} style={{ minHeight: 44, justifyContent: 'center' }}><Text style={{ ...label, color: side === value ? colors.accent : colors.text }}>{value === 'buy' ? 'Kopen' : 'Verkopen'}</Text></Pressable>)}</View>
      <Text style={label}>Aantal {bot.symbol}</Text>
      <TextInput accessibilityLabel={`Aantal ${bot.symbol}`} editable={!busy} value={quantity} keyboardType="decimal-pad" onChangeText={value => { invalidate(); setQuantity(value); }} style={{ color: colors.text, borderColor: colors.border, borderWidth: 1, borderRadius: 12, padding: 12, minHeight: 48 }} />
      {bot.isLive ? <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}><Switch value={risk} disabled={busy} onValueChange={value => { invalidate(); setRisk(value); }} accessibilityLabel="Live risico erkennen" /><Text style={[label, {flex: 1}]}>Ik begrijp dat een bevestigde Live-order echt geld gebruikt.</Text></View> : null}
      {review&&bot.isLive&&typeof broker.broker_connection_id==='number'?<Text style={muted}>{brokerCopy.account}: {String(broker.broker_name)} · {String(broker.broker_region).toUpperCase()} · #{broker.broker_connection_id}</Text>:null}
      <AppButton label={bot.isLive ? 'Live preflight controleren' : 'Paper-preview ophalen'} disabled={busy || !recoveryReady || Boolean(pending) || !positive(quantity.replace(',', '.')) || (bot.isLive && !risk)} onPress={preview} />
      {review ? <View style={{ gap: 8 }}>
        <Text style={{ ...label, fontWeight: '700' }}>{ready ? 'Controleer voor bevestiging' : 'Uitvoering geblokkeerd'}</Text>
        {['symbol','side','quantity','price','price_currency','gross_eur','fee_eur','net_eur','price_source_observed_at'].map(field => review.preview[field] != null ? <Text key={field} style={label}>{({symbol:'Asset',side:'Richting',quantity:'Aantal',price:'Prijs',price_currency:'Koersvaluta',gross_eur:'Orderwaarde EUR',fee_eur:'Kosten EUR',net_eur:'Netto EUR',price_source_observed_at:'Bronmoment'} as Record<string,string>)[field]}: {String(review.preview[field])}</Text> : null)}
        {review.preview.message ? <Text accessibilityRole="alert" style={{ color: colors.warning }}>{review.preview.message}</Text> : null}
        {review.preview.code ? <Text style={muted}>{review.preview.code}</Text> : null}
        {typeof review.preview.safe_next_step === 'string' ? <Text style={muted}>{review.preview.safe_next_step}</Text> : null}
        {Object.entries(record(review.preview.missing_indicators)).map(([category, indicators]) => <Text key={category} style={muted}>Ontbrekend {category}: {Array.isArray(indicators) ? indicators.map(String).join(', ') : String(indicators)}</Text>)}
        {checks.map((check, index) => <Text key={index} style={muted}>{String(check.label || check.name || check.code || 'Controle')}: {String(check.message || check.status || (check.passed === true ? 'OK' : 'Niet bevestigd'))}</Text>)}
        {Object.keys(cash).length > 0 ? <View style={{padding:12,borderWidth:1,borderColor:colors.warning,borderRadius:12,gap:6}}><Text style={label}>Cash na deze order</Text>{cash.status === 'available' ? <>
          <Text style={label}>{String(cash.current_cash_pct)}% → {String(cash.projected_cash_pct)}%</Text>
          <Text style={muted}>{cash.target_cash_pct == null ? 'Geen cashdoel bevestigd.' : `Bevestigd cashdoel: ${cash.target_cash_pct}%`}</Text>
          {cash.alert_below_pct != null ? <Text style={muted}>Cashmelding onder {String(cash.alert_below_pct)}%</Text> : null}
          {cash.below_target || cash.below_alert ? <Text style={{color:colors.warning}}>Je cashpositie komt onder je doel of meldingsgrens. Wil je deze order toch plaatsen?</Text> : null}
          <Text style={muted}>{cash.fees_included ? 'Kosten inbegrepen.' : 'Kosten niet inbegrepen in de projectie.'}{cash.as_of ? ` Bronmoment: ${cash.as_of}` : ''}</Text>
        </> : <Text style={muted}>Cashimpact niet beschikbaar. Controleer je portefeuille.</Text>}</View> : null}
        {['LIVE_SETUP_BLOCK_ACK_REQUIRED','PAPER_INDICATOR_ACK_REQUIRED','LIVE_INDICATOR_ACK_REQUIRED'].includes(String(review.preview.code)) ? <>
          <Text style={muted}>Lees de reden hierboven. Alleen expliciet erkennen vraagt een nieuwe beoordeling aan.</Text>
          <AppButton label="Waarschuwing erkennen en opnieuw beoordelen" disabled={busy} onPress={() => { const setup = review.preview.code === 'LIVE_SETUP_BLOCK_ACK_REQUIRED'; invalidate(false); if(setup) setSetupAck(true); else setIndicatorAck(true); }} />
        </> : null}
        {ready && bot.isLive ? <View style={{flexDirection:'row',gap:8,alignItems:'center'}}><Switch accessibilityLabel="Deze Live-order bevestigen" value={liveIntent} onValueChange={setLiveIntent} disabled={busy}/><Text style={[label,{flex:1}]}>Ik bevestig deze specifieke Live-order na de bovenstaande controles.</Text></View> : null}
        <AppButton label={bot.isLive ? 'Live-order plaatsen' : 'Paper-order bevestigen'} disabled={busy || !recoveryReady || Boolean(pending) || !ready || (bot.isLive && !liveIntent)} onPress={confirm}/>
      </View> : null}
    </> : null}
    <AppButton label={bot.isLive ? 'Live-bot opnieuw beoordelen' : 'Paper-bot opnieuw beoordelen'} disabled={busy || !bot.isActive || !recoveryReady || Boolean(pending)} onPress={() => { invalidate(); setAssessmentPrompt(true); }}/>
    {assessmentPrompt ? <View style={{gap:8}}><Text style={muted}>{bot.isLive ? 'Deze beoordeling plaatst geen order. Alleen de aparte orderbevestiging kan een order aanvragen.' : 'De Paper-agent beoordeelt de bot opnieuw en kan volgens je strategie een virtuele transactie uitvoeren.'}</Text><AppButton label="Beoordeling starten" disabled={busy} onPress={assess}/><AppButton label="Annuleren" disabled={busy} onPress={()=>setAssessmentPrompt(false)}/></View> : null}
    {result ? <View style={{gap:8}}><Text style={label}>Serverstatus: {String(result.status || result.state || result.mode || (result.ok === true ? 'Verwerkt' : 'Controleer Alle trades'))}</Text>{typeof result.message === 'string' ? <Text style={muted}>{result.message}</Text> : null}{['sending','unknown_exchange_state'].includes(String(result.status)) ? <><Text style={{color:colors.warning}}>Uitkomst nog onzeker. Plaats geen nieuwe order. Controleer eerst bij de exchange.</Text>{Number.isInteger(result.order_id) ? <AppButton label="Order bij exchange controleren" disabled={busy} onPress={async()=> { if(lock.current)return; lock.current=true;setBusy(true);try {const checked=await manualOrderApi.exchangeCheck(Number(result.order_id));if(alive.current)setResult(checked);}catch(e){if(alive.current)setError(botUpdateErrorMessage(e));}finally{lock.current=false;if(alive.current)setBusy(false);}}}/> : null}</> : null}</View> : null}
    {pending ? <View style={{gap:8}}><Text accessibilityRole="alert" style={{color:colors.warning}}>De vorige order is nog niet definitief verwerkt. Een nieuwe order voor deze bot blijft geblokkeerd totdat de server de eindstatus bevestigt.</Text><AppButton label="Orderstatus opnieuw controleren" disabled={busy} onPress={checkPending}/>{pending.orderId && bot.isLive ? <AppButton label="Onzekere order bij exchange controleren" disabled={busy} onPress={async()=>{if(lock.current)return;lock.current=true;setBusy(true);try{const checked=await manualOrderApi.exchangeCheck(pending.orderId!);if(alive.current)setResult(checked);}catch(e){if(alive.current)setError(botUpdateErrorMessage(e));}finally{lock.current=false;if(alive.current)setBusy(false);}}}/> : null}</View> : null}
    {error ? <Text accessibilityRole="alert" style={{color:colors.danger}}>{error}</Text> : null}
  </View>;
}
