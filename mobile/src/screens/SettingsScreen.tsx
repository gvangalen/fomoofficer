import { ResourceStatus } from '../components/layout/ResourceStatus';
import { DesktopPageHeader } from '../components/workspace/DesktopPageHeader';
import { useNavigation, useRoute } from '@react-navigation/native';
import { TraderProfileEditor } from '../components/profile/TraderProfileEditor';
import { PortfolioPreferencesCard } from '../components/portfolio/PortfolioPreferencesCard';
import { apiClient } from '../services/apiClient';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Alert, Linking, Pressable, StyleSheet, Text, TextInput, View } from 'react-native';

import { useAuth } from '../auth/AuthProvider';
import { CardShell } from '../components/cards/CardShell';
import { ScreenContainer } from '../components/layout/ScreenContainer';
import { StatusChip } from '../components/layout/StatusChip';
import { BottomSheet } from '../components/sheets/BottomSheet';
import { theme } from '../constants/theme';
import { useApiResource } from '../hooks/useApiResource';
import { AppAppearance, AppLanguage, preferenceColors, preferenceLabels, useAppPreferences } from '../preferences/AppPreferencesProvider';
import { authApi } from '../services/authApi';
import { intelligenceApi } from '../services/tradamindApi';
import {
  getStoredPushToken,
  registerMobilePushToken,
  unregisterMobilePushToken,
} from '../services/pushNotifications';
import { triggerHaptic } from '../utils/haptics';

type SettingsSheet = 'profile' | 'language' | 'theme' | 'push' | 'exchange' | 'session' | 'delete' | 'trader' | 'portfolio' | null;

const exchangeCopy = {
  nl: {
    title: 'Bitvavo koppelen', connected: 'Bitvavo-sleutel opgeslagen; leestoegang getest', disconnected: 'Geen beurs gekoppeld',
    unknown: 'Verbindingsstatus onbekend', retry: 'Status opnieuw controleren',
    description: 'Gebruik voor deze eerste controle een Bitvavo API-sleutel met alleen leesrecht. Schakel handelen en opnemen uit en beperk de sleutel tot het uitgaande server-IP 134.98.150.125. De sleutel wordt alleen naar onze server gestuurd en niet op je telefoon bewaard. Koppelen test leestoegang; het geeft geen toestemming voor een order. Voor Live-handel volgt later een aparte sleutel- en ordercontrole.',
    key: 'API-sleutel', secret: 'API-geheim', connect: 'Koppelen', disconnect: 'Ontkoppelen',
    checking: 'Verbinding controleren…', failed: 'De koppeling is niet gelukt. Controleer de sleutel, rechten en IP-beperking.',
    disconnectFailed: 'Ontkoppelen is niet gelukt. Controleer of er nog een open Live-order is.',
    disconnectTitle: 'Bitvavo ontkoppelen?', disconnectBody: 'Nieuwe Live-acties kunnen daarna niet meer worden voorbereid. Open orders blijven bij Bitvavo bestaan.',
    cancel: 'Annuleren',
  },
  en: {
    title: 'Connect Bitvavo', connected: 'Bitvavo key saved; read access tested', disconnected: 'No exchange connected',
    unknown: 'Connection status unknown', retry: 'Check status again',
    description: 'For this first check, use a Bitvavo API key with read access only. Disable trading and withdrawals and restrict the key to the outbound server IP 134.98.150.125. The key is sent only to our server and is not stored on your phone. Connecting tests read access; it does not authorize an order. Live trading will require a separate key and order review later.',
    key: 'API key', secret: 'API secret', connect: 'Connect', disconnect: 'Disconnect',
    checking: 'Checking connection…', failed: 'Connection failed. Check the key, permissions and IP restriction.',
    disconnectFailed: 'Disconnect failed. Check whether a Live order is still open.',
    disconnectTitle: 'Disconnect Bitvavo?', disconnectBody: 'New Live actions can no longer be prepared. Open orders remain at Bitvavo.',
    cancel: 'Cancel',
  },
  de: {
    title: 'Bitvavo verbinden', connected: 'Bitvavo-Schlüssel gespeichert; Lesezugriff geprüft', disconnected: 'Keine Börse verbunden',
    unknown: 'Verbindungsstatus unbekannt', retry: 'Status erneut prüfen',
    description: 'Verwende für diese erste Prüfung einen Bitvavo API-Schlüssel nur mit Leserechten. Deaktiviere Handel und Auszahlungen und beschränke ihn auf die ausgehende Server-IP 134.98.150.125. Der Schlüssel wird nur an unseren Server gesendet und nicht auf dem Telefon gespeichert. Die Verbindung prüft den Lesezugriff und autorisiert keine Order. Für Live-Handel folgt später eine separate Schlüssel- und Orderprüfung.',
    key: 'API-Schlüssel', secret: 'API-Geheimnis', connect: 'Verbinden', disconnect: 'Trennen',
    checking: 'Verbindung prüfen…', failed: 'Verbindung fehlgeschlagen. Prüfe Schlüssel, Rechte und IP-Beschränkung.',
    disconnectFailed: 'Trennen fehlgeschlagen. Prüfe, ob noch eine Live-Order offen ist.',
    disconnectTitle: 'Bitvavo trennen?', disconnectBody: 'Neue Live-Aktionen können danach nicht vorbereitet werden. Offene Orders bleiben bei Bitvavo bestehen.',
    cancel: 'Abbrechen',
  },
} as const;

const accountDeletionCopy = {
  nl: {
    title: 'Account verwijderen',
    pending: 'Verzoek in behandeling',
    menu: 'Vraag verwijdering van je gegevens aan',
    received: 'Je verwijderverzoek is ontvangen. Je account blijft beschikbaar terwijl we het veilig afhandelen.',
    failed: 'Het verzoek is niet opgeslagen. Controleer je wachtwoord en probeer opnieuw.',
    pendingDetail: 'Je verwijderverzoek is ontvangen. We controleren eerst lopende bots en orders voordat we je account en gegevens verwijderen. Je ontvangt bericht wanneer dit is afgerond.',
    description: 'Vraag verwijdering van je account en bijbehorende gegevens aan. Stop zelf eerst lopende bots en orders. We bevestigen de afronding per e-mail.',
    password: 'Je wachtwoord',
    submit: 'Verwijdering aanvragen',
  },
  en: {
    title: 'Delete account',
    pending: 'Request pending',
    menu: 'Request deletion of your data',
    received: 'Your deletion request was received. Your account remains available while we process it safely.',
    failed: 'The request was not saved. Check your password and try again.',
    pendingDetail: 'Your deletion request was received. We first check active bots and orders before deleting your account and data. We will notify you when this is complete.',
    description: 'Request deletion of your account and associated data. First stop any active bots and orders. We will confirm completion by email.',
    password: 'Your password',
    submit: 'Request deletion',
  },
  de: {
    title: 'Konto löschen',
    pending: 'Antrag in Bearbeitung',
    menu: 'Löschung deiner Daten beantragen',
    received: 'Dein Löschantrag ist eingegangen. Dein Konto bleibt verfügbar, während wir ihn sicher bearbeiten.',
    failed: 'Der Antrag wurde nicht gespeichert. Prüfe dein Passwort und versuche es erneut.',
    pendingDetail: 'Dein Löschantrag ist eingegangen. Wir prüfen zuerst laufende Bots und Aufträge, bevor wir dein Konto und deine Daten löschen. Du erhältst eine Nachricht, sobald dies abgeschlossen ist.',
    description: 'Beantrage die Löschung deines Kontos und der zugehörigen Daten. Stoppe zuerst laufende Bots und Aufträge. Wir bestätigen den Abschluss per E-Mail.',
    password: 'Dein Passwort',
    submit: 'Löschung beantragen',
  },
} as const;

export function SettingsScreen() {
  const navigation=useNavigation<any>();
  const route=useRoute();
  const routeParams=route.params as {portfolioEnvironment?:'live'|'paper';section?:'portfolio'|'trader';returnToPortfolio?:boolean}|undefined;
  const [portfolioEnvironment,setPortfolioEnvironment]=useState<'live'|'paper'>(routeParams?.portfolioEnvironment || 'live');
  const [localeSaving,setLocaleSaving]=useState(false);
  const [localeError,setLocaleError]=useState('');
  const localeLock=useRef(false);

  const { loading, logout, refreshUser, user } = useAuth();
  const localeOwner=useRef(user?.id);localeOwner.current=user?.id;
  const localeMounted=useRef(true);useEffect(()=>{localeMounted.current=true;return()=>{localeMounted.current=false;};},[]);
  const { appearance, language, setAppearance, setLanguage } = useAppPreferences();
  const [sheet, setSheet] = useState<SettingsSheet>(null);
  const [preferencesSaving, setPreferencesSaving] = useState(false);
  const preferencesBusy = useRef(false);
  const onPreferencesSaving = useCallback((busy: boolean) => { preferencesBusy.current = busy; setPreferencesSaving(busy); }, []);
  const returnToPortfolio = useRef(false);
  const openPreferences = (nextSheet: 'portfolio' | 'trader') => {
    returnToPortfolio.current = false;
    setSheet(nextSheet);
  };
  const closePreferences = () => {
    if (preferencesBusy.current) return;
    setSheet(null);
    const returnToSource = returnToPortfolio.current;
    returnToPortfolio.current = false;
    if (returnToSource) navigation.navigate('Portfolio');
  };
  useEffect(() => {
    if (preferencesBusy.current || (!routeParams?.section && !routeParams?.portfolioEnvironment)) return;
    returnToPortfolio.current = routeParams?.section === 'portfolio' && routeParams.returnToPortfolio === true;
    if (routeParams.portfolioEnvironment) setPortfolioEnvironment(routeParams.portfolioEnvironment);
    if (routeParams.section) setSheet(routeParams.section);
    navigation.setParams({ section: undefined, portfolioEnvironment: undefined, returnToPortfolio: undefined });
  }, [navigation, preferencesSaving, routeParams?.section, routeParams?.portfolioEnvironment, routeParams?.returnToPortfolio]);

  const [pushToken, setPushToken] = useState<string | null>(null);
  const [pushStatus, setPushStatus] = useState('');
  const [pushLoading, setPushLoading] = useState(false);
  const [selectedExchange, setSelectedExchange] = useState<'bitvavo' | 'bybit'>('bitvavo');
  const [bitvavoConnected, setBitvavoConnected] = useState<boolean | null>(null);
  const [exchangeRefreshKey, setExchangeRefreshKey] = useState(0);
  const [exchangeLoading, setExchangeLoading] = useState(false);
  const [exchangeMessage, setExchangeMessage] = useState('');
  const [brokerSelection,setBrokerSelection]=useState<{owner:unknown;exchange:string;id:number}|null>(null);
  const [apiKey, setApiKey] = useState('');
  const [apiSecret, setApiSecret] = useState('');
  const [apiPassphrase, setApiPassphrase] = useState('');
  const [deletionPassword, setDeletionPassword] = useState('');
  const [deletionConfirmation, setDeletionConfirmation] = useState('');
  const [deletionBusy, setDeletionBusy] = useState(false);
  const [deletionMessage, setDeletionMessage] = useState('');
  const labels = preferenceLabels(language);
  const groups = language === 'nl'
    ? { trading: 'Handelen', trader: 'Traderprofiel', traderHint: 'Voorkeuren, doelen en tijdzone', portfolio: 'Portefeuille', portfolioHint: 'Gewenste verdeling en cashmeldingen', connections: 'Koppelingen', app: 'App en meldingen', subscription: 'Abonnement', usage: 'AI-verzoeken vandaag' }
    : language === 'de'
      ? { trading: 'Trading', trader: 'Traderprofil', traderHint: 'Präferenzen, Ziele und Zeitzone', portfolio: 'Portfolio', portfolioHint: 'Zielverteilung und Cashmeldungen', connections: 'Verbindungen', app: 'App und Mitteilungen', subscription: 'Abonnement', usage: 'KI-Anfragen heute' }
      : { trading: 'Trading', trader: 'Trader profile', traderHint: 'Preferences, goals and time zone', portfolio: 'Portfolio', portfolioHint: 'Target allocation and cash alerts', connections: 'Connections', app: 'App and notifications', subscription: 'Subscription', usage: 'AI requests today' };

  const deletionCopy = accountDeletionCopy[language];
  const exchangeName = selectedExchange === 'bybit' ? 'Bybit EU' : 'Bitvavo';
  const bitvavoCopy = Object.fromEntries(Object.entries(exchangeCopy[language]).map(([key, value]) => [key, value.replaceAll('Bitvavo', exchangeName)])) as Record<keyof typeof exchangeCopy.nl, string>;
  const colors = preferenceColors(appearance);
  const fetchHealth = useCallback(() => authApi.health(), []);
  const healthResource = useApiResource({
    fallbackData: undefined,
    fetcher: fetchHealth,
  });

  useEffect(() => {
    getStoredPushToken().then(setPushToken).catch(() => undefined);
  }, []);

  useEffect(() => {
    if (sheet !== 'exchange') return;
    let active = true; const owner=user?.id;
    const current=()=>active&&localeOwner.current===owner;
    setBitvavoConnected(null); setBrokerSelection(null);
    setExchangeLoading(true);
    setExchangeMessage('');
    intelligenceApi.exchangeConnections()
      .then((connections) => {
        if (current()) { const matching=connections.filter(item=>item.exchange.toLowerCase()===selectedExchange&&item.status!=='disabled');
          const account=matching.length===1?matching[0]:null;
          setBrokerSelection(account?{owner,exchange:selectedExchange,id:account.broker_connection_id}:null);
          setBitvavoConnected(account?account.is_connected:false); }
      })
      .catch(() => { if (current()) setExchangeMessage(bitvavoCopy.unknown); })
      .finally(() => { if (current()) setExchangeLoading(false); });
    return () => { active = false; setApiKey(''); setApiSecret(''); setApiPassphrase(''); };
  }, [sheet, exchangeRefreshKey, bitvavoCopy.unknown, selectedExchange, user?.id]);

  async function handleConnectBitvavo() {
    const owner=user?.id;
    if (!owner || localeOwner.current!==owner || exchangeLoading || brokerSelection || bitvavoConnected !== false || !apiKey.trim() || !apiSecret.trim()) return;
    setExchangeLoading(true);
    setExchangeMessage('');
    try {
      await intelligenceApi.connectExchange(selectedExchange, apiKey.trim(), apiSecret.trim(), apiPassphrase.trim());
      if(localeOwner.current!==owner)return;
      setExchangeRefreshKey(value=>value+1);
    } catch {
      if(localeOwner.current!==owner)return;
      // The write may have succeeded while its response was lost. Re-read the
      // owner-bound status before allowing another key submission.
      setBitvavoConnected(null);
      try {
        const connections = await intelligenceApi.exchangeConnections();
        const connected = connections.some((item) => item.exchange.toLowerCase() === selectedExchange && item.is_connected);
        if(localeOwner.current!==owner)return;
        setBitvavoConnected(connected); setExchangeRefreshKey(value=>value+1);
        if (!connected) setExchangeMessage(bitvavoCopy.failed);
      } catch {
        setExchangeMessage(bitvavoCopy.unknown);
      }
    } finally {
      if(localeOwner.current!==owner)return;
      setApiKey('');
      setApiSecret(''); setApiPassphrase('');
      setExchangeLoading(false);
    }
  }

  function handleDisconnectBitvavo() {
    const owner=user?.id; const selected=brokerSelection;
    if (exchangeLoading || !owner || !selected || selected.owner!==owner || selected.exchange!==selectedExchange) return;
    Alert.alert(bitvavoCopy.disconnectTitle, bitvavoCopy.disconnectBody, [
      { text: bitvavoCopy.cancel, style: 'cancel' },
      { text: bitvavoCopy.disconnect, style: 'destructive', onPress: async () => {
        if(localeOwner.current!==owner)return;
        setExchangeLoading(true);
        setExchangeMessage('');
        try {
          await intelligenceApi.disconnectExchange(selected.id);
          if(localeOwner.current!==owner)return;
          setBrokerSelection(null); setBitvavoConnected(false);
        } catch {
          if(localeOwner.current!==owner)return;
          setBitvavoConnected(null);
          try {
            const connections = await intelligenceApi.exchangeConnections();
            const connected = connections.some((item) => item.exchange.toLowerCase() === selectedExchange && item.is_connected);
            if(localeOwner.current!==owner)return;
            setBitvavoConnected(connected); setExchangeRefreshKey(value=>value+1);
            if (connected) setExchangeMessage(bitvavoCopy.disconnectFailed);
          } catch {
            setExchangeMessage(bitvavoCopy.unknown);
          }
        } finally {
          if(localeOwner.current===owner)setExchangeLoading(false);
        }
      } },
    ]);
  }

  async function handleLogout() {
    await triggerHaptic('impact');
    await logout();
  }

  async function handleEnablePush() {
    if (!user?.id) return;
    setPushLoading(true);
    setPushStatus('');
    try {
      const result = await registerMobilePushToken(user.id);
      if (result.status === 'registered') {
        setPushToken(result.token);
        setPushStatus(language === 'nl' ? 'Pushmeldingen zijn gekoppeld aan dit device.' : 'Push notifications are connected to this device.');
      } else {
        setPushStatus(result.reason);
      }
    } catch (error) {
      setPushStatus(error instanceof Error ? error.message : 'Push registration failed.');
    } finally {
      setPushLoading(false);
    }
  }

  async function handleDisablePush() {
    setPushLoading(true);
    setPushStatus('');
    try {
      await unregisterMobilePushToken();
      setPushToken(null);
      setPushStatus(language === 'nl' ? 'Pushmeldingen zijn losgekoppeld.' : 'Push notifications are disconnected.');
    } catch (error) {
      setPushStatus(error instanceof Error ? error.message : 'Push unsubscribe failed.');
    } finally {
      setPushLoading(false);
    }
  }

  async function handleAccountDeletionRequest() {
    if (!deletionPassword || deletionConfirmation !== 'DELETE' || deletionBusy) return;
    setDeletionBusy(true);
    setDeletionMessage('');
    try {
      await authApi.requestAccountDeletion(deletionPassword);
      setDeletionPassword('');
      setDeletionConfirmation('');
      await refreshUser();
      setDeletionMessage(deletionCopy.received);
    } catch {
      setDeletionMessage(deletionCopy.failed);
    } finally {
      setDeletionBusy(false);
    }
  }

  return (
    <ScreenContainer
      refreshing={healthResource.refreshing}
      onRefresh={() => {
        healthResource.refresh();
        refreshUser();
      }}
    >
      <View style={styles.topBar}>
        <Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            if(navigation.canGoBack()) navigation.goBack(); else navigation.navigate('Portfolio');
          }}
          style={({ pressed }) => [styles.backButton, pressed && styles.pressed]}
        >
          <Text style={styles.backText}>{labels.back}</Text>
        </Pressable>
        <ResourceStatus loading={healthResource.loading} refreshing={healthResource.refreshing} failed={healthResource.isStale} received={Boolean(healthResource.data)}/>

      </View>

      <DesktopPageHeader page="profile" />

      <ProfileCard colors={colors} labels={labels} user={user} />
      <CardShell>
        <Text style={[styles.cardLabel, { color: colors.textDim }]}>{groups.trading}</Text>
        <MenuRow colors={colors} icon="TP" title={groups.trader} subtitle={groups.traderHint} onPress={() => openPreferences('trader')} />
        <MenuRow colors={colors} icon="PF" title={groups.portfolio} subtitle={groups.portfolioHint} onPress={() => openPreferences('portfolio')} />
      </CardShell>
      <CardShell>
        <Text style={[styles.cardLabel, { color: colors.textDim }]}>{groups.connections}</Text>
        <MenuRow colors={colors} icon="BV" title={bitvavoCopy.title} subtitle={bitvavoConnected === null ? bitvavoCopy.unknown : bitvavoConnected ? bitvavoCopy.connected : bitvavoCopy.disconnected} onPress={() => setSheet('exchange')} />
      </CardShell>
      <CardShell>
        <Text style={[styles.cardLabel, { color: colors.textDim }]}>{groups.app}</Text>
        <MenuRow colors={colors} icon="NL" title={labels.languageTitle} subtitle={languageLabel(language)} onPress={() => setSheet('language')} />
        <MenuRow colors={colors} icon="DM" title={labels.appearanceTitle} subtitle={appearanceLabel(appearance, labels)} onPress={() => setSheet('theme')} />
        <MenuRow colors={colors} icon="PS" title={labels.pushTitle} subtitle={pushToken ? (language === 'nl' ? 'Ingeschakeld op dit device' : 'Enabled on this device') : labels.pushSubtitle} onPress={() => setSheet('push')} />
        <MenuRow colors={colors} icon="SE" title={labels.session} subtitle={healthResource.isStale ? labels.sessionChecking : labels.sessionActive} onPress={() => setSheet('session')} />
      </CardShell>
      <CardShell>
        <Text style={[styles.cardLabel, { color: colors.textDim }]}>Account</Text>
        <MenuRow colors={colors} icon="PR" title={labels.profile} subtitle={user?.email || labels.emailFallback} onPress={() => setSheet('profile')} />
        <MenuRow colors={colors} icon="×" title={deletionCopy.title} subtitle={user?.deletion_requested_at ? deletionCopy.pending : deletionCopy.menu} onPress={() => setSheet('delete')} />
      </CardShell>
      <CardShell>
        <Text style={[styles.cardLabel, { color: colors.textDim }]}>{groups.subscription}</Text>
        <Text style={{ color: colors.text, fontSize: 20, fontWeight: '700' }}>{user?.ai_plan ? `${user.ai_plan} Plan` : '—'}</Text>
        <Text style={{ color: colors.textDim, marginTop: 8 }}>{groups.usage}: {user?.ai_requests_used_day ?? '—'} / {user?.ai_requests_limit_day ?? '—'}</Text>
      </CardShell>
      {user?.role === 'admin' ? <Pressable accessibilityRole="button" onPress={() => navigation.navigate('Admin')} style={{ padding: 12, minHeight: 44 }}><Text style={{ color: colors.accent, fontWeight: '600' }}>Beheer: AI, telemetrie, gebruikers en systeemlogs →</Text></Pressable> : null}

      <BottomSheet visible={sheet === 'trader'} title={groups.trader} onClose={closePreferences} allowClose={!preferencesSaving}>
        {sheet === 'trader' ? <TraderProfileEditor flat initialEditing onSavingChange={onPreferencesSaving} /> : null}
      </BottomSheet>
      <BottomSheet visible={sheet === 'portfolio'} title={groups.portfolio} onClose={closePreferences} allowClose={!preferencesSaving}>
        {sheet === 'portfolio' ? <>
          <View style={{ flexDirection: 'row', gap: 12, marginBottom: 16 }}>{(['live','paper'] as const).map(env => <Pressable key={env} disabled={preferencesSaving} accessibilityRole="tab" accessibilityState={{ selected: portfolioEnvironment === env, disabled: preferencesSaving }} onPress={() => { if (!preferencesBusy.current) setPortfolioEnvironment(env); }} style={{ minHeight: 44, padding: 12, borderRadius: 12, backgroundColor: portfolioEnvironment === env ? colors.accent : colors.surface }}><Text style={{ color: portfolioEnvironment === env ? '#fff' : colors.text }}>{env === 'live' ? 'Live' : 'Paper'}</Text></Pressable>)}</View>
          <PortfolioPreferencesCard environment={portfolioEnvironment} editor flat onSavingChange={onPreferencesSaving} />
        </> : null}
      </BottomSheet>

      <BottomSheet visible={sheet === 'profile'} title={labels.profile} onClose={() => setSheet(null)}>
        <ProfileDetail colors={colors} labels={labels} user={user} />
      </BottomSheet>

      <BottomSheet visible={sheet === 'language'} title={labels.languageTitle} onClose={() => setSheet(null)} allowClose={!localeSaving}>
        {localeSaving?<ActivityIndicator color={colors.accent}/>:null}
        {localeError?<Text accessibilityRole="alert" style={{color:colors.danger}}>{localeError}</Text>:null}
        <OptionList
          colors={colors}
          labels={labels}
          selected={language}
          options={[
            { label: labels.nederlands, value: 'nl' },
            { label: labels.english, value: 'en' },
            { label: labels.german, value: 'de' },
          ]}
          onSelect={async (nextValue) => {
            if(localeLock.current)return;const requestOwner=localeOwner.current;localeLock.current=true;setLocaleSaving(true);setLocaleError('');
            try { await apiClient.patch('/api/assistant/preferences',{locale:nextValue}); if(localeMounted.current&&localeOwner.current===requestOwner){await setLanguage(nextValue);setSheet(null);} } catch {if(localeMounted.current&&localeOwner.current===requestOwner)setLocaleError('Taal opslaan is niet gelukt. Probeer opnieuw.');} finally {localeLock.current=false;if(localeMounted.current&&localeOwner.current===requestOwner)setLocaleSaving(false);}
          }}
        />
      </BottomSheet>

      <BottomSheet visible={sheet === 'theme'} title={labels.appearanceTitle} onClose={() => setSheet(null)}>
        <OptionList
          colors={colors}
          labels={labels}
          selected={appearance}
          options={[
            { label: labels.systemDefault, value: 'system' },
            { label: labels.dark, value: 'dark' },
            { label: labels.light, value: 'light' },
          ]}
          onSelect={async (nextValue) => {
            await setAppearance(nextValue);
            setSheet(null);
          }}
        />
      </BottomSheet>

      <BottomSheet
        visible={sheet === 'push'}
        title={labels.pushTitle}
        onClose={() => setSheet(null)}
        allowClose={!pushLoading}
      >
        <Text style={[styles.sheetCopy, { color: colors.textMuted }]}>{labels.pushCopy}</Text>
        {pushStatus ? <Text style={[styles.pushStatus, { color: colors.textSoft }]}>{pushStatus}</Text> : null}
        <Pressable
          disabled={pushLoading}
          onPress={pushToken ? handleDisablePush : handleEnablePush}
          style={({ pressed }) => [
            styles.secondaryButton,
            pushToken && styles.warningButton,
            pushLoading && styles.disabled,
            pressed && styles.pressed,
          ]}
        >
          {pushLoading ? (
            <ActivityIndicator color={theme.colors.white} />
          ) : (
            <Text style={styles.secondaryButtonText}>
              {pushToken
                ? language === 'nl'
                  ? 'Push uitschakelen'
                  : 'Disable push'
                : language === 'nl'
                  ? 'Push inschakelen'
                  : 'Enable push'}
            </Text>
          )}
        </Pressable>
        <Pressable
          onPress={async () => {
            await triggerHaptic('selection');
            Linking.openSettings();
          }}
          style={({ pressed }) => [styles.secondaryButton, pressed && styles.pressed]}
        >
          <Text style={styles.secondaryButtonText}>{labels.deviceSettings}</Text>
        </Pressable>
      </BottomSheet>

      <BottomSheet
        visible={sheet === 'session'}
        title={labels.session}
        onClose={() => setSheet(null)}
        allowClose={!loading}
      >
        <Text style={[styles.sheetCopy, { color: colors.textMuted }]}>{labels.sessionCopy}</Text>
        <Pressable
          disabled={loading}
          onPress={handleLogout}
          style={({ pressed }) => [styles.logoutButton, loading && styles.disabled, pressed && styles.pressed]}
        >
          {loading ? <ActivityIndicator color={theme.colors.white} /> : <Text style={styles.logoutText}>{labels.logout}</Text>}
        </Pressable>
      </BottomSheet>

      <BottomSheet
        visible={sheet === 'exchange'}
        title={bitvavoCopy.title}
        onClose={() => setSheet(null)}
        allowClose={!exchangeLoading}
      >
        <View style={{flexDirection: 'row', gap: 16}}>{(['bitvavo', 'bybit'] as const).map(exchange => <Pressable key={exchange} accessibilityRole="radio" accessibilityState={{checked: selectedExchange === exchange}} disabled={exchangeLoading} onPress={() => {setApiKey('');setApiSecret(''); setApiPassphrase('');setBitvavoConnected(null);setSelectedExchange(exchange);}} style={{minHeight:44,justifyContent:'center'}}><Text style={{color:selectedExchange === exchange?colors.accent:colors.text,fontWeight:'600'}}>{exchange === 'bybit' ? 'Bybit EU' : 'Bitvavo'}</Text></Pressable>)}</View>
        <Text style={[styles.sheetCopy, { color: colors.textMuted }]}>{bitvavoCopy.description}</Text>
        <Text style={[styles.pushStatus, { color: colors.textSoft }]}>
          {exchangeLoading ? bitvavoCopy.checking : bitvavoConnected === null ? bitvavoCopy.unknown : bitvavoConnected ? bitvavoCopy.connected : bitvavoCopy.disconnected}
        </Text>
        {exchangeMessage ? <Text style={[styles.pushStatus, { color: colors.textSoft }]}>{exchangeMessage}</Text> : null}
        {bitvavoConnected === null && !exchangeLoading ? (
          <Pressable onPress={() => setExchangeRefreshKey((value) => value + 1)}
            style={({ pressed }) => [styles.secondaryButton, pressed && styles.pressed]}>
            <Text style={styles.secondaryButtonText}>{bitvavoCopy.retry}</Text>
          </Pressable>
        ) : null}
        {bitvavoConnected === false && !brokerSelection && !exchangeLoading ? (
          <>
            <TextInput autoCapitalize="none" autoCorrect={false} autoComplete="off"
              placeholder={bitvavoCopy.key} placeholderTextColor={colors.textDim}
              secureTextEntry style={[styles.deletionInput, { borderColor: colors.border, color: colors.text }]}
              value={apiKey} onChangeText={setApiKey} />
            <TextInput autoCapitalize="none" autoCorrect={false} autoComplete="off"
              placeholder={bitvavoCopy.secret} placeholderTextColor={colors.textDim}
              secureTextEntry style={[styles.deletionInput, { borderColor: colors.border, color: colors.text }]}
              value={apiSecret} onChangeText={setApiSecret} />
            <TextInput autoCapitalize="none" autoCorrect={false} autoComplete="off" placeholder="API-passphrase (optioneel)" accessibilityLabel="API-passphrase (optioneel)" placeholderTextColor={colors.textDim} secureTextEntry style={[styles.deletionInput, {borderColor: colors.border, color: colors.text}]} value={apiPassphrase} onChangeText={setApiPassphrase}/>
            <Pressable disabled={!apiKey.trim() || !apiSecret.trim()} onPress={handleConnectBitvavo}
              style={({ pressed }) => [styles.secondaryButton, (!apiKey.trim() || !apiSecret.trim()) && styles.disabled, pressed && styles.pressed]}>
              <Text style={styles.secondaryButtonText}>{bitvavoCopy.connect}</Text>
            </Pressable>
          </>
        ) : null}
        {brokerSelection?.owner === user?.id && brokerSelection?.exchange === selectedExchange && !exchangeLoading ? (
          <Pressable onPress={handleDisconnectBitvavo}
            style={({ pressed }) => [styles.secondaryButton, styles.warningButton, pressed && styles.pressed]}>
            <Text style={styles.secondaryButtonText}>{bitvavoCopy.disconnect}</Text>
          </Pressable>
        ) : null}
      </BottomSheet>

      <BottomSheet
        visible={sheet === 'delete'}
        title={deletionCopy.title}
        onClose={() => setSheet(null)}
        allowClose={!deletionBusy}
      >
        {user?.deletion_requested_at ? (
          <Text style={[styles.sheetCopy, { color: colors.textMuted }]}>
            {deletionCopy.pendingDetail}
          </Text>
        ) : (
          <>
            <Text style={[styles.sheetCopy, { color: colors.textMuted }]}>
              {deletionCopy.description}
            </Text>
            <TextInput
              autoCapitalize="none"
              placeholder={deletionCopy.password}
              placeholderTextColor={colors.textDim}
              secureTextEntry
              style={[styles.deletionInput, { borderColor: colors.border, color: colors.text }]}
              value={deletionPassword}
              onChangeText={setDeletionPassword}
            />
            <TextInput
              autoCapitalize="characters"
              placeholder="DELETE"
              placeholderTextColor={colors.textDim}
              style={[styles.deletionInput, { borderColor: colors.border, color: colors.text }]}
              value={deletionConfirmation}
              onChangeText={setDeletionConfirmation}
            />
            <Pressable
              disabled={deletionBusy || !deletionPassword || deletionConfirmation !== 'DELETE'}
              onPress={handleAccountDeletionRequest}
              style={({ pressed }) => [styles.logoutButton, (deletionBusy || !deletionPassword || deletionConfirmation !== 'DELETE') && styles.disabled, pressed && styles.pressed]}
            >
              {deletionBusy ? <ActivityIndicator color={theme.colors.white} /> : (
                <Text style={styles.logoutText}>{deletionCopy.submit}</Text>
              )}
            </Pressable>
          </>
        )}
        {deletionMessage ? <Text style={[styles.sheetCopy, { color: colors.textSoft }]}>{deletionMessage}</Text> : null}
      </BottomSheet>
    </ScreenContainer>
  );
}

type PreferenceColors = ReturnType<typeof preferenceColors>;
type PreferenceLabels = ReturnType<typeof preferenceLabels>;

function ProfileCard({ colors, labels, user }: { colors: PreferenceColors; labels: PreferenceLabels; user: ReturnType<typeof useAuth>['user'] }) {
  const initials = userInitials(user?.first_name, user?.last_name, user?.email);
  const fullName = [user?.first_name, user?.last_name].filter(Boolean).join(' ') || 'Mobile user';

  return (
    <CardShell emphasis="primary" style={{borderRadius:16,borderWidth:1,padding:16}}>
      <View style={styles.profileRow}>
        <View style={[styles.avatarLarge, { backgroundColor: colors.accent, borderColor: 'transparent', borderRadius:16, width:48, height:48 }]}>
          <Text style={[styles.avatarLargeText,{color:'#FFFFFF',fontSize:20,fontWeight:'900'}]}>{initials}</Text>
        </View>
        <View style={styles.profileCopy}>
          <Text style={[styles.profileName, { color: colors.text }]}>{fullName}</Text>
          <Text style={[styles.profileEmail, { color: colors.textDim }]}>{user?.email || labels.emailFallback}</Text>
          <View style={styles.profileChips}>
            <StatusChip compact label={user?.is_active ? labels.active : 'Inactive'} tone={user?.is_active ? 'success' : 'warning'} />
            <StatusChip compact label={labels.mobileSession} tone="accent" />
          </View>
        </View>
      </View>
      <Text style={{ marginTop: 12, color: colors.textDim, fontSize: 12 }}>{user?.role || '—'}</Text>
    </CardShell>
  );
}

function MenuRow({
  colors,
  icon,
  title,
  subtitle,
  onPress,
}: {
  colors: PreferenceColors;
  icon: string;
  title: string;
  subtitle: string;
  onPress: () => void;
}) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={async () => {
        await triggerHaptic('selection');
        onPress();
      }}
      style={({ pressed }) => [styles.menuRow, pressed && styles.pressed]}
    >
      <View style={[styles.menuIcon, { backgroundColor: colors.backgroundSoft, borderColor: colors.border }]}>
        <Text style={styles.menuIconText}>{icon}</Text>
      </View>
      <View style={styles.menuCopy}>
        <Text style={[styles.menuTitle, { color: colors.text }]}>{title}</Text>
        <Text style={[styles.menuSubtitle, { color: colors.textDim }]}>{subtitle}</Text>
      </View>
      <Text style={[styles.chevron, { color: colors.textDim }]}>›</Text>
    </Pressable>
  );
}

function ProfileDetail({ colors, labels, user }: { colors: PreferenceColors; labels: PreferenceLabels; user: ReturnType<typeof useAuth>['user'] }) {
  const fullName = [user?.first_name, user?.last_name].filter(Boolean).join(' ') || 'Mobile user';

  return (
    <View style={styles.detailStack}>
      <DetailRow colors={colors} label={labels.name} value={fullName} />
      <DetailRow colors={colors} label="Email" value={user?.email || labels.emailFallback} />
      <DetailRow colors={colors} label={labels.status} value={user?.is_active ? labels.active : 'Inactive'} />
    </View>
  );
}

function DetailRow({ colors, label, value }: { colors: PreferenceColors; label: string; value: string }) {
  return (
    <View style={[styles.detailRow, { backgroundColor: colors.backgroundSoft, borderColor: colors.border }]}>
      <Text style={[styles.detailLabel, { color: colors.textDim }]}>{label}</Text>
      <Text style={[styles.detailValue, { color: colors.text }]}>{value}</Text>
    </View>
  );
}

function OptionList<TValue extends string>({
  colors,
  labels,
  options,
  selected,
  onSelect,
}: {
  colors: PreferenceColors;
  labels: PreferenceLabels;
  options: { label: string; value: TValue }[];
  selected: TValue;
  onSelect: (value: TValue) => Promise<void>;
}) {
  return (
    <View style={styles.detailStack}>
      {options.map((option) => {
        const active = option.value === selected;
        return (
          <Pressable
            key={option.value}
            onPress={async () => {
              await triggerHaptic('selection');
              await onSelect(option.value);
            }}
            style={({ pressed }) => [
              styles.optionRow,
              { backgroundColor: colors.backgroundSoft, borderColor: colors.border },
              active && styles.optionRowActive,
              pressed && styles.pressed,
            ]}
          >
            <Text style={[styles.optionText, { color: colors.text }, active && styles.optionTextActive]}>{option.label}</Text>
            <Text style={[styles.optionMarker, { color: colors.textDim }, active && styles.optionTextActive]}>
              {active ? labels.selected : labels.select}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

function languageLabel(language: AppLanguage) {
  if (language === 'nl') return 'Nederlands';
  if (language === 'de') return 'Deutsch';
  return 'English';
}

function appearanceLabel(appearance: AppAppearance, labels: PreferenceLabels) {
  if (appearance === 'light') return labels.light;
  if (appearance === 'dark') return labels.dark;
  return labels.systemDefault;
}

function userInitials(firstName?: string | null, lastName?: string | null, email?: string | null) {
  const first = firstName?.trim().charAt(0);
  const last = lastName?.trim().charAt(0);
  if (first || last) return `${first ?? ''}${last ?? ''}`.toUpperCase();
  return (email?.trim().charAt(0) || 'U').toUpperCase();
}

const styles = StyleSheet.create({
  deletionInput: {
    borderRadius: theme.radius.md,
    borderWidth: 1,
    fontSize: theme.typography.body,
    marginTop: theme.spacing.md,
    minHeight: 50,
    paddingHorizontal: theme.spacing.md,
  },
  avatarLarge: {
    alignItems: 'center',
    backgroundColor: theme.colors.accentSoft,
    borderColor: '#1D4ED880',
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    height: 64,
    justifyContent: 'center',
    width: 64,
  },
  avatarLargeText: {
    color: theme.colors.text,
    fontSize: 22,
    fontWeight: '700',
  },
  backButton: {
    alignItems: 'center',
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderRadius: theme.radius.button,
    borderWidth: 1,
    minHeight: 40,
    paddingHorizontal: theme.spacing.md,
  },
  backText: {
    color: theme.colors.textSoft,
    fontSize: 12,
    fontWeight: '700',
    lineHeight: 38,
    textTransform: 'uppercase',
  },
  cardLabel: {
    color: theme.colors.accent,
    fontSize: theme.typography.label,
    fontWeight: '700',
    letterSpacing: 0.8,
    textTransform: 'uppercase',
  },
  disabled: {
    opacity: 0.45,
  },
  chevron: {
    color: theme.colors.textDim,
    fontSize: 22,
    fontWeight: '700',
    lineHeight: 30,
  },
  detailLabel: {
    color: theme.colors.textDim,
    fontSize: theme.typography.label,
    fontWeight: '700',
    letterSpacing: 1.1,
    textTransform: 'uppercase',
  },
  detailRow: {
    backgroundColor: theme.colors.backgroundSoft,
    borderColor: theme.colors.border,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    gap: 5,
    padding: theme.spacing.md,
  },
  detailStack: {
    gap: theme.spacing.sm,
  },
  detailValue: {
    color: theme.colors.text,
    fontSize: theme.typography.body,
    fontWeight: '700',
    lineHeight: 22,
  },
  logoutButton: {
    alignItems: 'center',
    backgroundColor: theme.colors.danger,
    borderRadius: theme.radius.button,
    justifyContent: 'center',
    marginTop: theme.spacing.lg,
    minHeight: 50,
  },
  logoutText: {
    color: theme.colors.white,
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1.2,
    textTransform: 'uppercase',
  },
  menuCopy: {
    flex: 1,
  },
  menuIcon: {
    alignItems: 'center',
    backgroundColor: theme.colors.backgroundSoft,
    borderColor: theme.colors.border,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    height: 42,
    justifyContent: 'center',
    width: 42,
  },
  menuIconText: {
    color: theme.colors.accent,
    fontSize: 12,
    fontWeight: '700',
  },
  menuRow: {
    alignItems: 'center',
    borderBottomColor: theme.colors.borderSubtle,
    borderBottomWidth: 1,
    flexDirection: 'row',
    gap: theme.spacing.md,
    minHeight: 68,
    paddingVertical: theme.spacing.md,
  },
  menuSubtitle: {
    color: theme.colors.textDim,
    fontSize: theme.typography.small,
    fontWeight: '700',
    marginTop: 2,
  },
  menuTitle: {
    color: theme.colors.text,
    fontSize: theme.typography.body,
    fontWeight: '700',
  },
  pressed: {
    opacity: 0.84,
    transform: [{ scale: 0.99 }],
  },
  optionMarker: {
    color: theme.colors.textDim,
    fontSize: theme.typography.label,
    fontWeight: '700',
    textTransform: 'uppercase',
  },
  optionRow: {
    alignItems: 'center',
    backgroundColor: theme.colors.backgroundSoft,
    borderColor: theme.colors.border,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    flexDirection: 'row',
    justifyContent: 'space-between',
    minHeight: 54,
    paddingHorizontal: theme.spacing.md,
  },
  optionRowActive: {
    backgroundColor: theme.colors.accentSoft,
    borderColor: theme.colors.accent,
  },
  optionText: {
    color: theme.colors.text,
    fontSize: theme.typography.body,
    fontWeight: '700',
  },
  optionTextActive: {
    color: theme.colors.accent,
  },
  profileChips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: theme.spacing.xs,
    marginTop: theme.spacing.sm,
  },
  profileCopy: {
    flex: 1,
    gap: 2,
  },
  profileEmail: {
    color: theme.colors.textDim,
    fontSize: theme.typography.small,
    fontWeight: '700',
  },
  profileName: {
    color: theme.colors.text,
    fontSize: 24,
    fontWeight: '900',
    lineHeight: 30,
  },
  profileRow: {
    alignItems: 'center',
    flexDirection: 'row',
    gap: theme.spacing.md,
  },
  sessionCopy: {
    color: theme.colors.textMuted,
    fontSize: theme.typography.body,
    fontWeight: '600',
    lineHeight: 22,
    marginTop: theme.spacing.md,
  },
  secondaryButton: {
    alignItems: 'center',
    backgroundColor: theme.colors.accent,
    borderRadius: theme.radius.button,
    justifyContent: 'center',
    marginTop: theme.spacing.lg,
    minHeight: 50,
  },
  pushStatus: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.borderStrong,
    borderRadius: theme.radius.md,
    borderWidth: 1,
    fontSize: theme.typography.small,
    fontWeight: '700',
    lineHeight: 19,
    marginTop: theme.spacing.sm,
    padding: theme.spacing.md,
  },
  secondaryButtonText: {
    color: theme.colors.white,
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1.2,
    textTransform: 'uppercase',
  },
  sheetCopy: {
    color: theme.colors.textMuted,
    fontSize: theme.typography.body,
    fontWeight: '600',
    lineHeight: 22,
  },
  warningButton: {
    backgroundColor: theme.colors.warning,
  },
  topBar: {
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
  },
});
