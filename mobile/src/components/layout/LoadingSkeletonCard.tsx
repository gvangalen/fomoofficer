import { Animated, StyleSheet, View } from 'react-native';

import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';

import { theme } from '../../constants/theme';

export function LoadingSkeletonCard() {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const fill = { backgroundColor: colors.surfaceMuted };
  return (
    <View style={[styles.card, { backgroundColor: colors.surface, borderColor: colors.border }]}>
      <Animated.View style={[styles.line, fill, styles.short]} />
      <Animated.View style={[styles.line, fill, styles.long]} />
      <Animated.View style={[styles.line, fill, styles.medium]} />
      <View style={styles.row}>
        <View style={[styles.block, fill]} />
        <View style={[styles.block, fill]} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  block: {
    backgroundColor: theme.colors.surfaceMuted,
    borderRadius: theme.radius.md,
    flex: 1,
    height: 46,
  },
  card: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderRadius: theme.radius.card,
    borderWidth: 1,
    gap: theme.spacing.md,
    overflow: 'hidden',
    padding: theme.spacing.lg,
  },
  line: {
    backgroundColor: theme.colors.surfaceMuted,
    borderRadius: theme.radius.pill,
    height: 12,
  },
  long: {
    width: '88%',
  },
  medium: {
    width: '62%',
  },
  row: {
    flexDirection: 'row',
    gap: theme.spacing.md,
    marginTop: theme.spacing.xs,
  },
  short: {
    width: '34%',
  },
});
