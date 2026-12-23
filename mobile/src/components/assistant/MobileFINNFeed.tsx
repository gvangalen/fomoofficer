import React, { useState } from 'react';
import { Feather } from '@expo/vector-icons';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { theme } from '../../constants/theme';
import { translate } from '../../i18n';
import type { AppLanguage } from '../../preferences/AppPreferencesProvider';
import type { MobileCoachFeedItem } from '../../services/tradamindApi';
import { formatCoachFeedInstant } from '../../services/coachFeedTime';
import { reviewDestinationId } from '../../services/reviewEvidence';
import { triggerHaptic } from '../../utils/haptics';

type Props = {
  events: MobileCoachFeedItem[];
  onArchive: (eventId: string) => void;
  onDiscuss: (event: MobileCoachFeedItem) => void;
  onViewReport: (event: MobileCoachFeedItem) => void;
  onToggleHistory: () => void;
  history: boolean;
  language: AppLanguage;
};

export function MobileFINNFeed({ events, onArchive, onDiscuss, onViewReport, onToggleHistory, history, language }: Props) {
  const { appearance } = useAppPreferences();
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const styles = createStyles(preferenceColors(appearance));
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.heading}>{translate(language, 'finn.feedTitle')}</Text>
        <Pressable onPress={() => { setExpandedId(null); onToggleHistory(); }} accessibilityRole="button">
          <Text style={styles.link}>{translate(language, history ? 'finn.feedCurrent' : 'finn.feedAll')}</Text>
        </Pressable>
      </View>
      {events.length === 0 ? (
        <Text style={styles.empty}>{translate(language, 'finn.feedEmpty')}</Text>
      ) : events.map((item) => (
        <View key={item.id} style={styles.item}>
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={item.title}
            accessibilityState={{ expanded: expandedId === item.id }}
            onPress={() => { void triggerHaptic('selection'); setExpandedId(current => current === item.id ? null : item.id); }}
            style={styles.row}
          >
            <View style={styles.eventIcon}><Feather name={item.event_type.endsWith('_report_ready') ? 'file-text' : 'bell'} size={17} color={item.status === 'unread' ? theme.colors.accent : styles.time.color} /></View>
            <View style={styles.rowContent}>
              <Text style={styles.title} numberOfLines={expandedId === item.id ? undefined : 2}>{item.title}</Text>
              <Text style={styles.time} numberOfLines={1}>{formatCoachFeedInstant(item.created_at, language)}</Text>
            </View>
            <Feather name={expandedId === item.id ? 'chevron-up' : 'chevron-right'} size={17} color={styles.time.color} />
          </Pressable>
          {expandedId === item.id ? <View style={styles.details}>
          {item.symbol ? <Text style={styles.symbol}>{['plan_review', 'position_risk', 'improvement_suggestion', 'analysis_ready', 'strategy_next_step', 'paper_next_step'].includes(item.event_type) && item.evidence?.trading_pair ? item.evidence.trading_pair : item.symbol}</Text> : null}
          <Text style={styles.description}>{item.description}</Text>
          {item.source_observed_at ? (
            <Text style={styles.time}>{translate(language, item.event_type === 'position_risk' ? 'finn.feedValuationSource' : item.event_type === 'plan_review' ? 'finn.feedQuoteSource' : item.event_type.endsWith('_report_ready') ? 'finn.feedReportReadyAt' : item.event_type === 'watchlist_added' ? 'finn.feedWatchlistAddedAt' : item.event_type === 'strategy_next_step' ? 'finn.feedSetupSavedAt' : item.event_type === 'paper_next_step' ? 'finn.feedStrategySavedAt' : 'finn.feedSourceMoment')}: {formatCoachFeedInstant(item.source_observed_at, language)}</Text>
          ) : item.event_type === 'analysis_ready' && /^\d{4}-\d{2}-\d{2}$/.test(item.evidence?.score_as_of || '') ? (
            <Text style={styles.time}>{translate(language, 'finn.feedScoreDate')}: {new Date(`${item.evidence?.score_as_of}T00:00:00Z`).toLocaleDateString(language, { timeZone: 'UTC' })}</Text>
          ) : null}
          {item.status === 'unread' || item.status === 'read' ? (
            <View style={styles.actions}>
              <Pressable onPress={async () => {
                await triggerHaptic('selection');
                if (item.event_type.endsWith('_report_ready') || reviewDestinationId(item)) {
                  onViewReport(item);
                } else {
                  onDiscuss(item);
                }
              }} accessibilityRole="button">
                <Text style={styles.link}>{reviewDestinationId(item) ? language==='nl'?'Open tradereview':language==='de'?'Trade-Review öffnen':'Open trade review' : translate(language, item.event_type.endsWith('_report_ready') ? 'finn.feedViewReport' : 'finn.feedDiscuss')}</Text>
              </Pressable>
              {item.event_type.endsWith('_report_ready') &&
               ['benchmark_unavailable', 'benchmark_available'].includes(item.evidence?.attention_kind || '') ? (
                <Pressable onPress={async () => { await triggerHaptic('selection'); onDiscuss(item); }} accessibilityRole="button">
                  <Text style={styles.link}>{translate(language, 'finn.feedDiscuss')}</Text>
                </Pressable>
              ) : null}
              <Pressable onPress={async () => { await triggerHaptic('selection'); onArchive(item.id); }} accessibilityRole="button">
                <Text style={styles.secondary}>{translate(language, 'finn.feedHandled')}</Text>
              </Pressable>
            </View>
          ) : null}
          </View> : null}
        </View>
      ))}
    </View>
  );
}

const createStyles = (colors: ReturnType<typeof preferenceColors>) => StyleSheet.create({
  container: { backgroundColor: colors.surface, paddingVertical: 6 },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8, marginBottom: 8 },
  heading: { color: colors.text, fontSize: 17, fontWeight: '700' },
  item: { borderTopWidth: 1, borderTopColor: colors.borderSubtle },
  row: { flexDirection: 'row', alignItems: 'center', gap: 10, paddingVertical: 12, minHeight: 72 },
  rowContent: { flex: 1, minWidth: 0, gap: 4 },
  details: { gap: 8, paddingBottom: 12 },
  title: { color: colors.text, fontSize: 14, lineHeight: 20, fontWeight: '600' },
  symbol: { color: theme.colors.accent, fontSize: 12, fontWeight: '700' },
  description: { color: colors.text, fontSize: 14, lineHeight: 21 },
  time: { color: colors.textDim, fontSize: 12, lineHeight: 16 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: 18, paddingTop: 6 },
  eventIcon: { width: 28, height: 28, borderRadius: 8, backgroundColor: colors.surfaceMuted, alignItems: 'center', justifyContent: 'center' },
  link: { minHeight: 44, paddingVertical: 12, color: theme.colors.accent, fontWeight: '700', fontSize: 14 },
  secondary: { minHeight: 44, paddingVertical: 12, color: colors.text, opacity: 0.65, fontSize: 14 },
  empty: { color: colors.text, opacity: 0.65, paddingVertical: 12 },
});
