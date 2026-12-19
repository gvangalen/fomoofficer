import { ReactNode } from 'react';
import { StyleProp, StyleSheet, View, ViewStyle } from 'react-native';

import { theme } from '../../constants/theme';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';

type CardShellProps = {
  children: ReactNode;
  emphasis?: 'primary' | 'standard' | 'muted';
  flat?: boolean;
  edgeToEdge?: boolean;
  style?: StyleProp<ViewStyle>;
};

export function CardShell({
  children,
  emphasis = 'standard',
  flat = false,
  edgeToEdge = false,
  style,
}: CardShellProps) {
  const { appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);

  return (
    <View
      style={[
        styles.card,
        {
          backgroundColor: colors.surface,
          borderColor: colors.border,

        },
        emphasis === 'primary' && styles.primary,
        emphasis === 'primary' && { borderColor: colors.borderStrong },
        emphasis === 'muted' && styles.muted,
        emphasis === 'muted' && { borderColor: colors.borderSubtle },
        flat && styles.flat,
        edgeToEdge && styles.edgeToEdge,
        style,
      ]}
    >
      {children}
    </View>
  );
}

const styles = StyleSheet.create({
  card: {
    borderColor: theme.colors.border,
    borderRadius: theme.radius.card,
    borderWidth: 1,
    marginBottom: 12,
    padding: 16,
  },
  muted: {
    backgroundColor: 'transparent',
  },
  primary: {
    borderColor: theme.colors.border,
    borderWidth: 1,
  },
  flat: {
    borderWidth: 0,
    borderRadius: 0,
    backgroundColor: 'transparent',
    paddingHorizontal: 0,
  },
  edgeToEdge: {
    borderRadius: 0,
    borderLeftWidth: 0,
    borderRightWidth: 0,
    paddingHorizontal: theme.spacing.md,
  },
});
