import { BrandMark } from '../components/assets/BrandMark';
import { useEffect, useState } from 'react';
import {
  ActivityIndicator,
  KeyboardAvoidingView,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { useAuth } from '../auth/AuthProvider';
import { StatusChip } from '../components/layout/StatusChip';
import { theme } from '../constants/theme';
import { translate } from '../i18n';
import desktopAuthCopy from '../components/workspace/desktopAuthCopy.json';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import { authApi } from '../services/authApi';
import { API_BASE_URL } from '../services/apiClient';
import { triggerHaptic } from '../utils/haptics';

type HealthState = 'checking' | 'online' | 'offline';
type AuthMode = 'login' | 'register' | 'forgot';
const IS_LOCAL_DEV_API = /127\.0\.0\.1|localhost|192\.168\./.test(API_BASE_URL);
const DEV_PREFILL_EMAIL = __DEV__ ? (
  process.env.EXPO_PUBLIC_SIMULATOR_AUTO_LOGIN_EMAIL?.trim() ||
  (IS_LOCAL_DEV_API ? 'gerrit@example.com' : '')) : '';
const DEV_PREFILL_PASSWORD = __DEV__ ? (
  process.env.EXPO_PUBLIC_SIMULATOR_AUTO_LOGIN_PASSWORD?.trim() ||
  (IS_LOCAL_DEV_API ? 'test123' : '')) : '';

export function LoginScreen() {
  const { error, loading, login } = useAuth();
  const { language } = useAppPreferences();
  const colors = preferenceColors('light');
  const styles = createStyles(colors);
  const desktopAuth = desktopAuthCopy[language as keyof typeof desktopAuthCopy] || desktopAuthCopy.nl;
  const [healthState, setHealthState] = useState<HealthState>('checking');
  const [email, setEmail] = useState(DEV_PREFILL_EMAIL);
  const [password, setPassword] = useState(DEV_PREFILL_PASSWORD);
  const [passwordVisible, setPasswordVisible] = useState(false);
  const [mode, setMode] = useState<AuthMode>('login');
  const [name, setName] = useState('');
  const [formBusy, setFormBusy] = useState(false);
  const [formError, setFormError] = useState('');
  const [formStatus, setFormStatus] = useState('');

  const canSubmit = mode === 'login'
    ? email.trim().length > 3 && password.length > 0 && !loading
    : !formBusy && email.trim().length > 3 && (mode !== 'register' || name.trim().length > 0);

  useEffect(() => {
    let mounted = true;
    const fallback = setTimeout(() => {
      if (mounted) setHealthState('offline');
    }, 4500);

    authApi
      .health()
      .then(() => {
        if (mounted) setHealthState('online');
      })
      .catch(() => {
        if (mounted) setHealthState('offline');
      });

    return () => {
      mounted = false;
      clearTimeout(fallback);
    };
  }, []);

  async function handleLogin() {
    if (mode !== 'login' || !canSubmit) return;
    await triggerHaptic('selection');
    await login(email, password);
  }

  function showMode(nextMode: AuthMode) {
    setMode(nextMode);
    setFormError('');
    setFormStatus('');
    setPassword('');
  }

  async function handleEmailAction() {
    if (!canSubmit || mode === 'login') return;
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setFormError(translate(language, 'login.invalidEmail'));
      return;
    }
    if (mode === 'register' && !name.trim()) {
      setFormError(translate(language, 'login.requiredName'));
      return;
    }

    setFormBusy(true);
    setFormError('');
    setFormStatus('');
    try {
      if (mode === 'register') {
        await authApi.register(name.trim(), email.trim(), language);
        setFormStatus(translate(language, 'login.registerSuccess'));
      } else {
        await authApi.requestPasswordReset(email.trim(), language);
        setFormStatus(translate(language, 'login.resetSuccess'));
      }
    } catch {
      setFormError(translate(language, 'login.requestFailed'));
    } finally {
      setFormBusy(false);
    }
  }

  async function resendVerification() {
    if (formBusy || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setFormError(translate(language, 'login.invalidEmail'));
      return;
    }
    setFormBusy(true);
    setFormError('');
    try {
      await authApi.resendVerification(email.trim(), language);
      setFormStatus(translate(language, 'login.resendSuccess'));
    } catch {
      setFormError(translate(language, 'login.requestFailed'));
    } finally {
      setFormBusy(false);
    }
  }

  return (
    <SafeAreaView style={styles.safeArea}>
      <KeyboardAvoidingView
        behavior={Platform.OS === 'ios' ? 'padding' : Platform.OS === 'android' ? 'height' : undefined}
        style={styles.keyboard}
      >
        <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
          <View>
            <View style={styles.topRow}>
              <BrandMark size={44} color={colors.text}/><Text style={{fontSize:24,fontWeight:'700',color:colors.text}}>Fomo Officer</Text>
              {__DEV__ ? <StatusChip
                compact
                label={
                  healthState === 'checking'
                    ? translate(language, 'login.syncing')
                    : healthState === 'online'
                      ? translate(language, 'login.apiLive')
                      : translate(language, 'login.apiOffline')
                }
                tone={healthState === 'online' ? 'success' : healthState === 'offline' ? 'danger' : 'warning'}
              /> : null}
            </View>
            <Text style={styles.title}>
              {mode === 'login' ? desktopAuth.signIn : translate(language, mode === 'register' ? 'login.registerTitle' : 'login.resetTitle')}
            </Text>
            <Text style={styles.subtitle}>
              {mode === 'login' ? desktopAuth.loginWelcome : translate(language, mode === 'register' ? 'login.registerSubtitle' : 'login.resetSubtitle')}
            </Text>
          </View>

          <View>
            {mode === 'register' ? (
              <>
                <Text style={styles.formLabel}>{translate(language, 'login.name')}</Text>
                <TextInput
                  autoCapitalize="words"
                  autoComplete="name"
                  onChangeText={setName}
                  placeholder={translate(language, 'login.name')}
                  placeholderTextColor={theme.colors.textDim}
                  style={styles.input}
                  textContentType="name"
                  value={name}
                />
              </>
            ) : null}
            <Text style={styles.formLabel}>{translate(language, 'login.email')}</Text>
            <TextInput
              autoCapitalize="none"
              autoComplete="email"
              keyboardType="email-address"
              onChangeText={setEmail}
              onSubmitEditing={() => mode === 'login' ? void handleLogin() : void handleEmailAction()}
              placeholder="you@example.com"
              placeholderTextColor={theme.colors.textDim}
              returnKeyType="next"
              style={styles.input}
              textContentType="username"
              value={email}
            />

            {mode === 'login' ? <><Text style={styles.formLabel}>{translate(language, 'login.password')}</Text>
            <View style={styles.passwordRow}>
              <TextInput
                autoCapitalize="none"
                onChangeText={setPassword}
                onSubmitEditing={handleLogin}
                placeholder={translate(language, 'login.passwordPlaceholder')}
                placeholderTextColor={theme.colors.textDim}
                returnKeyType="done"
                secureTextEntry={!passwordVisible}
                style={styles.passwordInput}
                textContentType="password"
                value={password}
              />
              <Pressable
                accessibilityLabel={
                  passwordVisible
                    ? translate(language, 'login.hidePassword')
                    : translate(language, 'login.showPassword')
                }
                onPress={async () => {
                  await triggerHaptic('selection');
                  setPasswordVisible((visible) => !visible);
                }}
                style={({ pressed }) => [styles.passwordToggle, pressed && styles.pressed]}
              >
                <Text style={styles.toggleText}>
                  {passwordVisible
                    ? translate(language, 'login.hidePassword')
                    : translate(language, 'login.showPassword')}
                </Text>
              </Pressable>
            </View></> : null}

            {mode === 'login' && error ? <Text style={styles.error}>{error}</Text> : null}
            {formError ? <Text accessibilityRole="alert" style={styles.error}>{formError}</Text> : null}
            {formStatus ? <Text accessibilityRole="alert" style={styles.status}>{formStatus}</Text> : null}

            <Pressable
              disabled={!canSubmit}
              onPress={mode === 'login' ? handleLogin : handleEmailAction}
              style={({ pressed }) => [
                styles.button,
                (!canSubmit || loading || formBusy) && styles.disabled,
                pressed && styles.pressed,
              ]}
            >
              {loading || formBusy ? (
                <ActivityIndicator color={theme.colors.white} />
              ) : (
                <Text style={styles.buttonText}>
                  {mode === 'login'
                    ? translate(language, 'login.logIn')
                    : translate(language, mode === 'register' ? 'login.createAccount' : 'login.sendLink')}
                </Text>
              )}
            </Pressable>

            {mode === 'register' && formStatus ? (
              <Pressable onPress={resendVerification} disabled={formBusy} style={styles.linkButton}>
                <Text style={styles.linkText}>{translate(language, 'login.resendVerification')}</Text>
              </Pressable>
            ) : null}

            <View style={styles.linkRow}>
              {mode !== 'login' ? (
                <Pressable onPress={() => showMode('login')} style={styles.linkButton}>
                  <Text style={styles.linkText}>{translate(language, 'login.backToLogin')}</Text>
                </Pressable>
              ) : (
                <>
                  <Pressable onPress={() => showMode('register')} style={styles.linkButton}>
                    <Text style={styles.linkText}>{translate(language, 'login.createAccount')}</Text>
                  </Pressable>
                  <Pressable onPress={() => showMode('forgot')} style={styles.linkButton}>
                    <Text style={styles.linkText}>{translate(language, 'login.forgotPassword')}</Text>
                  </Pressable>
                </>
              )}
            </View>

            {__DEV__ ? <View style={styles.securityRow}>
              <Text style={styles.securityText}>{translate(language, 'login.bearerAuth')}</Text>
              <Text style={styles.securityDivider}>·</Text>
              <Text style={styles.securityText}>{translate(language, 'login.secureTokenStorage')}</Text>
              <Text style={styles.securityDivider}>·</Text>
              <Text style={styles.securityText}>{translate(language, 'login.autoRefresh')}</Text>
            </View> : null}
          </View>

          {__DEV__ ? <Text style={styles.meta}>API: {API_BASE_URL}</Text> : null}
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const createStyles = (colors: ReturnType<typeof preferenceColors>) => StyleSheet.create({
  button: {
    alignItems: 'center',
    backgroundColor: colors.accent,
    borderRadius: theme.radius.button,
    justifyContent: 'center',
    marginTop: theme.spacing.lg,
    minHeight: 56,
  },
  buttonText: {
    color: theme.colors.white,
    fontSize: 16,
    fontWeight: '600',
  },
  container: {
    width: '100%',
    maxWidth: 480,
    alignSelf: 'center',
    flexGrow: 1,
    gap: theme.spacing.xl,
    justifyContent: 'center',
    padding: theme.spacing.lg,
  },
  disabled: {
    opacity: 0.45,
  },
  error: {
    color: colors.danger,
    fontSize: theme.typography.small,
    fontWeight: '700',
    lineHeight: 19,
    marginTop: theme.spacing.md,
  },
  status: {
    color: colors.text,
    fontSize: theme.typography.body,
    lineHeight: 22,
    marginTop: theme.spacing.md,
  },
  linkRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: theme.spacing.md,
    justifyContent: 'space-between',
    marginTop: theme.spacing.lg,
  },
  linkButton: {
    paddingVertical: theme.spacing.sm,
  },
  linkText: {
    color: colors.accent,
    fontSize: theme.typography.small,
    fontWeight: '700',
  },
  formLabel: {
    color: colors.textDim,
    fontSize: 14,
    fontWeight: '600',
    marginBottom: theme.spacing.xs,
    marginTop: theme.spacing.md,
  },
  input: {
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 12,
    borderWidth: 1,
    color: colors.text,
    fontSize: 16,
    fontWeight: '400',
    minHeight: 56,
    paddingHorizontal: theme.spacing.md,
  },
  keyboard: {
    flex: 1,
  },
  meta: {
    color: colors.textDim,
    fontSize: theme.typography.small,
    fontWeight: '700',
    textAlign: 'center',
  },
  passwordInput: {
    color: colors.text,
    flex: 1,
    fontSize: 16,
    fontWeight: '400',
    minHeight: 56,
    paddingHorizontal: theme.spacing.md,
  },
  passwordRow: {
    alignItems: 'center',
    backgroundColor: colors.surface,
    borderColor: colors.border,
    borderRadius: 12,
    borderWidth: 1,
    flexDirection: 'row',
  },
  passwordToggle: {
    alignItems: 'center',
    borderLeftColor: colors.border,
    borderLeftWidth: 1,
    justifyContent: 'center',
    minHeight: 56,
    paddingHorizontal: theme.spacing.md,
  },
  pressed: {
    opacity: 0.86,
    transform: [{ scale: 0.99 }],
  },
  safeArea: {
    backgroundColor: colors.background,
    flex: 1,
  },
  subtitle: {
    color: colors.textMuted,
    fontSize: theme.typography.body,
    fontWeight: '600',
    lineHeight: 23,
    marginTop: theme.spacing.md,
  },
  securityDivider: {
    color: colors.textDim,
    fontSize: theme.typography.small,
    fontWeight: '700',
  },
  securityRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: theme.spacing.xs,
    marginTop: theme.spacing.md,
  },
  securityText: {
    color: colors.textDim,
    fontSize: theme.typography.small,
    fontWeight: '700',
  },
  toggleText: {
    color: colors.accent,
    fontSize: theme.typography.small,
    fontWeight: '700',
  },
  title: {
    color: colors.text,
    fontSize: 36,
    fontWeight: '700',
    lineHeight: 39,
    marginTop: theme.spacing.md,
  },
  topRow: {
    alignItems: 'center',
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: theme.spacing.sm,
  },
});
