import React from 'react';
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
  const styles = createStyles(preferenceColors(appearance));
  return (
    <View style={styles.container}>
      <View style={styles.header}>
        <Text style={styles.heading}>{translate(language, 'finn.feedTitle')}</Text>
        <Pressable onPress={onToggleHistory} accessibilityRole="button">
          <Text style={styles.link}>{translate(language, history ? 'finn.feedCurrent' : 'finn.feedAll')}</Text>
        </Pressable>
      </View>
      {events.length === 0 ? (
        <Text style={styles.empty}>{translate(language, 'finn.feedEmpty')}</Text>
      ) : events.map((item) => (
        <View key={item.id} style={styles.item}>
          <View style={styles.row}>
            <View style={styles.eventIcon}><Feather name={item.event_type.endsWith('_report_ready') ? 'file-text' : 'bell'} size={20} color={theme.colors.accent} /></View>
            <Text style={styles.title}>{item.title}</Text>
            {item.symbol ? <Text style={styles.symbol}>{['plan_review', 'position_risk', 'improvement_suggestion', 'analysis_ready', 'strategy_next_step', 'paper_next_step'].includes(item.event_type) && item.evidence?.trading_pair ? item.evidence.trading_pair : item.symbol}</Text> : null}
          </View>
          <Text style={styles.description}>{item.description}</Text>
          <Text style={styles.time}>{formatCoachFeedInstant(item.created_at, language)}</Text>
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
        </View>
      ))}
    </View>
  );
}

const createStyles = (colors: ReturnType<typeof preferenceColors>) => StyleSheet.create({
  container: { backgroundColor: colors.surface, borderRadius: 0, paddingVertical: 6, gap: 10 },
  header: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  heading: { color: colors.text, fontSize: 17, fontWeight: '800' },
  item: { borderTopWidth: 1, borderTopColor: colors.borderSubtle, paddingVertical: 16, gap: 8 },
  row: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  title: { color: colors.text, fontSize: 16, fontWeight: '700', flex: 1 },
  symbol: { color: theme.colors.accent, fontSize: 12, fontWeight: '700' },
  description: { color: colors.text, fontSize: 14, lineHeight: 21 },
  time: { color: colors.text, opacity: 0.55, fontSize: 11 },
  actions: { flexDirection: 'row', flexWrap: 'wrap', gap: 18, paddingTop: 6 },
  eventIcon: { width: 36, height: 36, borderRadius: 10, backgroundColor: '#285CFF12', alignItems: 'center', justifyContent: 'center' },
  link: { minHeight: 44, paddingVertical: 12, color: theme.colors.accent, fontWeight: '700', fontSize: 13 },
  secondary: { minHeight: 44, paddingVertical: 12, color: colors.text, opacity: 0.65, fontSize: 13 },
  empty: { color: colors.text, opacity: 0.65, paddingVertical: 12 },
});
