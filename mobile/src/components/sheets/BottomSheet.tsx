import { ReactNode } from 'react';
import { KeyboardAvoidingView, Modal, Platform, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { theme } from '../../constants/theme';
import { preferenceColors, preferenceLabels, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { triggerHaptic } from '../../utils/haptics';
import { useWorkspaceLayout } from '../../hooks/useWorkspaceLayout';

type BottomSheetProps = {
  visible: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
  allowClose?: boolean;
  closeOnBackdropPress?: boolean;
};

export function BottomSheet({
  visible,
  title,
  children,
  onClose,
  allowClose = true,
  closeOnBackdropPress = true,
}: BottomSheetProps) {
  const insets = useSafeAreaInsets();
  const layout = useWorkspaceLayout();
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const labels = preferenceLabels(language);
  const handleClose = () => {
    if (!allowClose) return;
    onClose();
  };

  return (
    <Modal animationType="slide" transparent visible={visible} onRequestClose={handleClose}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : Platform.OS === 'android' ? 'height' : undefined}>
      <View style={styles.overlay}>
        <Pressable style={styles.backdrop} disabled={!allowClose || !closeOnBackdropPress} onPress={handleClose} />
        <View
          style={[
            styles.sheet,
            layout.tablet && { width: '100%', maxWidth: 720, alignSelf: 'center', borderRadius: 28 },
            {
              backgroundColor: colors.surface,
              borderColor: colors.border,
              paddingBottom: Math.max(insets.bottom, theme.spacing.lg),
            },
          ]}
        >
          <View style={[styles.handle, { backgroundColor: colors.borderStrong }]} />
          <View style={styles.header}>
            <Text style={[styles.title, { color: colors.text }]}>{title}</Text>
            <Pressable
              accessibilityRole="button"
              accessibilityLabel={labels.close}
              accessibilityState={{ disabled: !allowClose }}
              disabled={!allowClose}
              onPress={async () => {
                if (!allowClose) return;
                await triggerHaptic('selection');
                onClose();
              }}
              style={({ pressed }) => [styles.close, { backgroundColor: colors.surfaceMuted }, !allowClose && styles.disabled, pressed && styles.pressed]}
            >
              <Text style={[styles.closeText, { color: colors.textSoft }]}>{labels.close}</Text>
            </Pressable>
          </View>
          <ScrollView
            contentContainerStyle={styles.content}
            keyboardShouldPersistTaps="handled"
            showsVerticalScrollIndicator={false}
          >
            {children}
          </ScrollView>
        </View>
      </View>
      </KeyboardAvoidingView>
    </Modal>
  );
}

const styles = StyleSheet.create({
  backdrop: {
    ...StyleSheet.absoluteFillObject,
  },
  close: {
    backgroundColor: theme.colors.surfaceMuted,
    borderColor: theme.colors.borderStrong,
    borderRadius: theme.radius.pill,
    borderWidth: 1,
    minHeight: 44,
    minWidth: 44,
    justifyContent: 'center',
    alignItems: 'center',
    paddingHorizontal: theme.spacing.md,
    paddingVertical: theme.spacing.sm,
  },
  closeText: {
    color: theme.colors.textSoft,
    fontSize: 12,
    fontWeight: '700',
  },
  content: {
    gap: theme.spacing.md,
  },
  disabled: {
    opacity: 0.45,
  },
  handle: {
    alignSelf: 'center',
    backgroundColor: theme.colors.borderStrong,
    borderRadius: theme.radius.pill,
    height: 4,
    marginBottom: theme.spacing.md,
    width: 44,
  },
  header: {
    alignItems: 'center',
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: theme.spacing.lg,
    gap: 12,
  },
  overlay: {
    backgroundColor: 'rgba(2, 6, 23, 0.62)',
    flex: 1,
    justifyContent: 'flex-end',
  },
  pressed: {
    opacity: 0.82,
  },
  sheet: {
    backgroundColor: theme.colors.surface,
    borderColor: theme.colors.border,
    borderTopLeftRadius: 28,
    borderTopRightRadius: 28,
    borderWidth: 1,
    maxHeight: '88%',
    paddingHorizontal: theme.spacing.lg,
    paddingTop: theme.spacing.md,
    ...theme.shadows.sheet,
  },
  title: {
    color: theme.colors.text,
    flex: 1,
    minWidth: 0,
    flexShrink: 1,
    fontSize: theme.typography.title,
    fontWeight: '700',
  },
});
