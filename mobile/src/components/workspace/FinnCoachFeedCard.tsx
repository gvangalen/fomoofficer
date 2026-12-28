import { useForegroundSync } from '../../hooks/useForegroundSync';
import { useCallback, useEffect, useRef, useState } from 'react';
import { useIsFocused, useNavigation, type NavigationProp } from '@react-navigation/native';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';

import { MobileFINNFeed } from '../assistant/MobileFINNFeed';
import { useFinnOverlay } from '../../contexts/FinnOverlayContext';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { coachFeedApi, type MobileCoachFeedItem } from '../../services/tradamindApi';
import { coachFeedDiscussionPrompt, coachFeedQuoteCurrency } from '../../services/coachFeedDiscussion';
import { reviewDestinationId } from '../../services/reviewEvidence';
import { visibleCoachFeedItems } from '../../services/coachFeedVisibility';
import { useAuth } from '../../auth/AuthProvider';
import type { MainTabParamList } from '../../navigation/MainTabNavigator';

export function FinnCoachFeedCard({ visible = true }: { visible?: boolean }) {
  const focused = useIsFocused();
  const navigation = useNavigation<NavigationProp<MainTabParamList>>();
  const { language, appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const { user } = useAuth();
  const { openFinn } = useFinnOverlay();
  const [items, setItems] = useState<MobileCoachFeedItem[]>([]);
  const [itemsOwner, setItemsOwner] = useState<number | null>(null);
  const [itemsLanguage, setItemsLanguage] = useState<string | null>(null);
  const [history, setHistory] = useState(false);
  const requestGeneration = useRef(0);
  const currentOwner = useRef(user?.id);
  const currentLanguage = useRef(language);
  currentOwner.current = user?.id;
  currentLanguage.current = language;

  const refresh = useCallback(async () => {
    if (!user?.id) return;
    const owner = user.id;
    const requestedLanguage = language;
    const generation = ++requestGeneration.current;
    try {
      const rows = await coachFeedApi.list(history);
      if (generation === requestGeneration.current && currentOwner.current === owner && currentLanguage.current === requestedLanguage) {
        setFailed(false);
        setLoading(false);
        setItems(rows);
        setItemsOwner(owner);
        setItemsLanguage(requestedLanguage);
      }
    } catch {
      if (generation === requestGeneration.current && currentOwner.current === owner && currentLanguage.current === requestedLanguage) { setFailed(true); setLoading(false); }
      // A failed read leaves the last persisted feed on screen. It never
      // triggers a replacement briefing or a model call.
    }
  }, [history, language, user?.id]);

  useEffect(() => () => { requestGeneration.current += 1; }, [refresh]);
  useForegroundSync(refresh, focused && visible && Boolean(user?.id), `${user?.id}:${language}:${history}`, 60_000);

  const handleDiscuss = (item: MobileCoachFeedItem) => {
    openFinn({
      prefill: coachFeedDiscussionPrompt(item, language),
      source: 'coach-feed',
      symbol: item.symbol || null,
      quoteCurrency: coachFeedQuoteCurrency(item),
      feedItemId: item.id,
    });
  };

  const handleArchive = (id: string) => {
    void coachFeedApi.mark(id, 'handled').then(refresh).catch(() => {});
  };

  const scopedItems = itemsOwner === user?.id && itemsLanguage === language ? items : [];
  const visibleItems = visibleCoachFeedItems(scopedItems);
  return (
    <View>
      {loading && <ActivityIndicator color={colors.accent} accessibilityLabel={language === 'nl' ? 'Updates laden' : 'Loading updates'} />}
      {failed && <Pressable onPress={() => void refresh()} accessibilityRole="button" style={{ paddingVertical: 12 }}><Text style={{ color: colors.textDim }}>{language === 'nl' ? 'Updates konden niet worden vernieuwd. Tik om opnieuw te proberen.' : language === 'de' ? 'Updates konnten nicht geladen werden. Erneut versuchen.' : 'Updates could not be refreshed. Tap to retry.'}</Text></Pressable>}
      {!loading && (!failed || scopedItems.length > 0) && <MobileFINNFeed
        events={history ? scopedItems : visibleItems}
        history={history}
        language={language}
        onArchive={handleArchive}
        onDiscuss={handleDiscuss}
        onViewReport={(item) => {
          void coachFeedApi.mark(item.id, 'read').then(refresh).catch(() => {});
          navigation.navigate('Report', {
            tradeReviewId: reviewDestinationId(item),
            reportDate: item.evidence?.report_date,
            reportType: item.evidence?.report_type,
          });
        }}
        onToggleHistory={() => setHistory((value) => !value)}
      />}
    </View>
  );
}
