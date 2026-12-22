import { ReactNode, useCallback, useEffect, useRef, useState } from 'react';
import { RefreshControl, ScrollView, StyleSheet, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useMobileChrome } from '../../hooks/useMobileChrome';
import { useWorkspaceLayout } from '../../hooks/useWorkspaceLayout';
import { DesktopWorkspaceFrame } from '../workspace/DesktopWorkspaceFrame';

import { theme } from '../../constants/theme';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { triggerHaptic } from '../../utils/haptics';

type ScreenContainerProps = {
  children: ReactNode;
  scroll?: boolean;
  refreshingEnabled?: boolean;
  refreshing?: boolean;
  onRefresh?: () => Promise<void> | void;
  edgeToEdge?: boolean;
  workspaceHelp?: ReactNode;
  scrollResetKey?: string;
};

export function ScreenContainer({
  children,
  scroll = true,
  refreshingEnabled = true,
  refreshing: externalRefreshing,
  onRefresh,
  workspaceHelp,
  scrollResetKey,
}: ScreenContainerProps) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const chrome = useMobileChrome();
  const layout = useWorkspaceLayout();
  const scrollRef = useRef<ScrollView>(null);
  useEffect(() => { if (scrollResetKey !== undefined) scrollRef.current?.scrollTo({ y: 0, animated: false }); }, [scrollResetKey]);
  const [refreshing, setRefreshing] = useState(false);
  const isRefreshing = externalRefreshing ?? refreshing;

  const handleRefresh = useCallback(async () => {
    if (!refreshingEnabled) return;
    if (onRefresh) {
      await triggerHaptic('selection');
      await onRefresh();
      return;
    }
    setRefreshing(true);
    await triggerHaptic('selection');
    setTimeout(() => setRefreshing(false), 700);
  }, [onRefresh, refreshingEnabled]);

  if (!scroll) {
    return (
    <SafeAreaView edges={['left', 'right']} style={[styles.safeArea, { backgroundColor: colors.background }]}>
        <View
          style={[
            styles.staticContent,
            { backgroundColor: colors.background },
            { paddingHorizontal: layout.pageGutter },
          ]}
        >
          <DesktopWorkspaceFrame help={workspaceHelp}>{children}</DesktopWorkspaceFrame>
        </View>
      </SafeAreaView>
    );
  }

  return (
    <SafeAreaView edges={['left', 'right']} style={[styles.safeArea, { backgroundColor: colors.background }]}>
      <ScrollView
        ref={scrollRef}
        automaticallyAdjustKeyboardInsets
        automaticallyAdjustContentInsets={false}
        contentInsetAdjustmentBehavior="never"
        contentContainerStyle={[
          styles.content,
          { paddingBottom: chrome.contentBottom },
          { paddingHorizontal: layout.pageGutter },
        ]}
        keyboardShouldPersistTaps="handled"
        style={styles.scroll}
        refreshControl={
          <RefreshControl
            refreshing={isRefreshing}
            tintColor={theme.colors.accent}
            onRefresh={handleRefresh}
          />
        }
        showsVerticalScrollIndicator={false}
      >
        <DesktopWorkspaceFrame help={workspaceHelp}>{children}</DesktopWorkspaceFrame>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  content: {
    alignItems: 'stretch',
    gap: 8,
    width: '100%',
    maxWidth: 1280,
    alignSelf: 'center',
    paddingHorizontal: 12,
    paddingTop: 20,
  },
  scroll: {
    marginTop: 0,
  },
  safeArea: {
    backgroundColor: theme.colors.background,
    flex: 1,
  },
  staticContent: {
    alignItems: 'stretch',
    backgroundColor: theme.colors.background,
    flex: 1,
    width: '100%',
    maxWidth: 1280,
    alignSelf: 'center',
    paddingHorizontal: 12,
    paddingTop: 20,
  },
});
