import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, TextInput, View } from 'react-native';
import { BottomSheet } from '../sheets/BottomSheet';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { apiClient } from '../../services/apiClient';
import { selectableSearchMarkets, verifiedSearchMarketId, type SearchAsset, type SearchMarket } from '../../services/marketSearchSelection';

type AddedAsset = SearchAsset & { quote_currency?: string; market_id?: number };
export function MarketSearchSheet({ onAdded, onClose }: { onAdded: (asset: AddedAsset) => void; onClose: () => void }) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [query, setQuery] = useState('');
  const [results, setResults] = useState<SearchAsset[]>([]);
  const [selected, setSelected] = useState<SearchAsset | null>(null);
  const [markets, setMarkets] = useState<SearchMarket[]>([]);
  const [quote, setQuote] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [pairLoading, setPairLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const generation = useRef(0);
  const pairGeneration = useRef(0);
  const submitting = useRef(false);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; generation.current++; pairGeneration.current++; }; }, []);
  useEffect(() => {
    const request = ++generation.current;
    setResults([]); setError(null);
    if (!query.trim()) { setLoading(false); return; }
    setLoading(true);
    const timer = setTimeout(() => {
      apiClient.get<SearchAsset[]>('/api/assets/search', { q: query.trim(), asset_classes: 'crypto,stock,etf', limit: 12 }).then(rows => {
        if (alive.current && request === generation.current) setResults(rows.filter(row => ['crypto', 'stock', 'etf'].includes(row.asset_class)));
      }).catch(e => { if (alive.current && request === generation.current) setError(e.message || 'Zoeken mislukt.'); }).finally(() => { if (alive.current && request === generation.current) setLoading(false); });
    }, 250);
    return () => { clearTimeout(timer); generation.current++; };
  }, [query]);
  async function choose(asset: SearchAsset) {
    const request = ++pairGeneration.current;
    setSelected(asset); setQuote(null); setMarkets([]); setError(null); setPairLoading(asset.asset_class === 'crypto');
    if (asset.asset_class !== 'crypto') return;
    try {
      const response = await apiClient.get<{ markets: SearchMarket[] }>(`/api/assets/${encodeURIComponent(asset.symbol)}/trading-markets`);
      if (alive.current && request === pairGeneration.current) setMarkets(selectableSearchMarkets(asset.symbol, response.markets));
    } catch (e) { if (alive.current && request === pairGeneration.current) setError(e instanceof Error ? e.message : 'Handelsparen laden mislukt.'); }
    finally { if (alive.current && request === pairGeneration.current) setPairLoading(false); }
  }
  async function add() {
    if (submitting.current || !selected || (selected.asset_class === 'crypto' && !quote)) return;
    submitting.current = true; setSaving(true); setError(null);
    const asset = selected; const selectedQuote = quote;
    try {
      let marketId: number | undefined;
      if (asset.asset_class === 'crypto' && selectedQuote) {
        const verified = await apiClient.post<{ market_id: number; pair: string; quote_currency: string }>(`/api/assets/${encodeURIComponent(asset.symbol)}/trading-markets/${encodeURIComponent(selectedQuote)}/select`, {});
        marketId = verifiedSearchMarketId(asset.symbol, selectedQuote, verified);
      }
      await apiClient.post('/api/watchlist', { symbol: asset.symbol, asset_class: asset.asset_class, display_name: asset.display_name, tradingview_symbol: asset.tradingview_symbol, ...(marketId ? { market_id: marketId } : {}) });
      if (alive.current) onAdded({ ...asset, ...(marketId ? { market_id: marketId, quote_currency: selectedQuote! } : {}) });
    } catch (e) { if (alive.current) setError(e instanceof Error ? e.message : 'Toevoegen mislukt.'); }
    finally { submitting.current = false; if (alive.current) setSaving(false); }
  }
  const button = { minHeight: 44, padding: 12, borderWidth: 1, borderColor: colors.borderSubtle, borderRadius: 12, justifyContent: 'center' as const };
  return <BottomSheet visible title="Markt toevoegen" onClose={onClose} allowClose={!saving}>
    <View style={{ gap: 12 }}>
      <TextInput accessibilityLabel="Zoek een asset" placeholder="Zoek Bitcoin, Apple of een ETF" placeholderTextColor={colors.textMuted} value={query} editable={!saving} onChangeText={value => { generation.current++; pairGeneration.current++; setSelected(null); setMarkets([]); setQuote(null); setPairLoading(false); setQuery(value); }} style={{ ...button, color: colors.text }} />
      {loading ? <ActivityIndicator accessibilityLabel="Assets zoeken" color={colors.accent} /> : null}
      {!loading && query.trim() && results.length === 0 ? <Text style={{ color: colors.textMuted }}>Geen assets gevonden.</Text> : null}
      {results.map(asset => <Pressable key={`${asset.asset_class}-${asset.symbol}`} accessibilityRole="button" accessibilityState={{ selected: selected?.symbol === asset.symbol && selected.asset_class === asset.asset_class }} disabled={saving} onPress={() => choose(asset)} style={[button, { backgroundColor: selected?.symbol === asset.symbol ? colors.surfaceMuted : colors.surface }]}>
        <Text style={{ color: colors.text, fontWeight: '700' }}>{asset.symbol} · {asset.asset_class.toUpperCase()}</Text><Text style={{ color: colors.textMuted }}>{asset.display_name}</Text>
      </Pressable>)}
      {pairLoading ? <ActivityIndicator accessibilityLabel="Handelsparen laden" color={colors.accent} /> : null}
      {selected?.asset_class === 'crypto' && !pairLoading ? <View style={{ gap: 8 }}><Text style={{ color: colors.text }}>Kies het geverifieerde handelspaar</Text>{markets.map(market => <Pressable key={market.pair} accessibilityRole="button" accessibilityState={{ selected: quote === market.quote_currency }} disabled={saving} onPress={() => setQuote(market.quote_currency)} style={[button, { borderColor: quote === market.quote_currency ? colors.accent : colors.borderSubtle }]}><Text style={{ color: colors.text }}>{market.pair}</Text></Pressable>)}{markets.length === 0 ? <Text style={{ color: colors.textMuted }}>Geen beschikbaar EUR- of USDT-paar. Kies een andere asset of probeer opnieuw.</Text> : null}</View> : null}
      {error ? <Text accessibilityRole="alert" style={{ color: colors.danger }}>{error}</Text> : null}
      <Pressable accessibilityRole="button" disabled={saving || loading || pairLoading || !selected || (selected.asset_class === 'crypto' && !quote)} onPress={add} style={[button, { backgroundColor: colors.accent, opacity: saving || !selected || pairLoading || (selected.asset_class === 'crypto' && !quote) ? 0.5 : 1 }]}><Text style={{ color: '#fff', fontWeight: '700', textAlign: 'center' }}>{saving ? 'Toevoegen…' : 'Toevoegen aan watchlist'}</Text></Pressable>
    </View>
  </BottomSheet>;
}
