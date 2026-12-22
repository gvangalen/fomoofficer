import { useCallback, useState } from 'react';
import { Text, View } from 'react-native';
import Svg, { Circle, Polyline } from 'react-native-svg';
import { useAnalysisResource } from '../../hooks/useAnalysisResource';
import { apiClient } from '../../services/apiClient';
import { periodHours, type AnalysisPeriod } from '../../services/analysisPeriod';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';

type Point = { value: number; timestamp: string };

export function IndicatorHistory({ symbol, marketId, category, indicator, period }: {
  symbol: string; marketId?: number | null; category: string; indicator: string; period: AnalysisPeriod;
}) {
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [chartWidth, setChartWidth] = useState(1);
  const fetcher = useCallback(() => apiClient.get<Point[]>(
    category === 'technical' ? `/api/technical/history/${encodeURIComponent(indicator)}`
      : `/api/indicator/history/${encodeURIComponent(category)}/${encodeURIComponent(indicator)}`,
    { symbol, market_id: marketId ?? undefined, hours: periodHours[period], limit: 500 },
  ), [symbol, marketId, category, indicator, period]);
  const resource = useAnalysisResource<Point[]>({ resourceKey: `${symbol}/${marketId ?? 'asset'}/${category}/${indicator}/${period}`,
    fetcher, fallbackData: [] });
  const points = (Array.isArray(resource.data) ? resource.data : []).filter(point => Number.isFinite(point.value) && Number.isFinite(Date.parse(point.timestamp)))
    .sort((a, b) => Date.parse(a.timestamp) - Date.parse(b.timestamp));
  const nl = language === 'nl';
  if (resource.error) return <Text style={{ color: colors.danger }}>{nl ? 'Historie kon niet worden geladen.' : 'History could not be loaded.'}</Text>;
  if (resource.loading) return <Text style={{ color: colors.textDim }}>{nl ? 'Historie laden…' : 'Loading history…'}</Text>;
  if (points.length < 2) return <Text style={{ color: colors.textDim }}>{nl ? 'Te weinig gedateerde metingen in deze periode.' : 'Too few dated readings in this period.'}</Text>;
  const values = points.map(point => point.value);
  const low = Math.min(...values), high = Math.max(...values);
  const start = Date.parse(points[0].timestamp), end = Date.parse(points[points.length - 1].timestamp);
  const x = (point: Point) => 4 + (Date.parse(point.timestamp) - start) / Math.max(end - start, 1) * (chartWidth - 8);
  const y = (point: Point) => 84 - (point.value - low) / Math.max(high - low, 0.000001) * 70;
  const locale = nl ? 'nl-NL' : language === 'de' ? 'de-DE' : 'en-US';
  const number = (value: number) => new Intl.NumberFormat(locale, { maximumFractionDigits: 3 }).format(value);
  const date = (value: string) => new Date(value).toLocaleString(locale, { dateStyle: 'short', timeStyle: 'short' });
  return <View onLayout={event => setChartWidth(Math.max(1, event.nativeEvent.layout.width))} style={{ gap: 8 }}>
    <Text style={{ color: colors.text, fontWeight: '700' }}>{nl ? 'Verloop' : 'History'} · {points.length} {nl ? 'metingen' : 'readings'}</Text>
    <Svg width={chartWidth} height={96} accessibilityLabel={`${number(points[0].value)} → ${number(points[points.length - 1].value)}`}>
      {points.slice(1).map((point, index) => {
        const previous = points[index];
        return Date.parse(point.timestamp) - Date.parse(previous.timestamp) <= Math.min(periodHours[period], 24) * 3600000
          ? <Polyline key={`line-${index}`} points={`${x(previous)},${y(previous)} ${x(point)},${y(point)}`} stroke={colors.accent} strokeWidth={2} fill="none" /> : null;
      })}
      {points.map((point, index) => <Circle key={index} cx={x(point)} cy={y(point)} r={2} fill={colors.accent} />)}
    </Svg>
    <Text style={{ color: colors.text }}>{number(points[0].value)} → {number(points[points.length - 1].value)}</Text>
    <Text style={{ color: colors.textDim, fontSize: 12 }}>{date(points[0].timestamp)} – {date(points[points.length - 1].timestamp)}</Text>
  </View>;
}
