import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { StyleSheet, View } from 'react-native';

import { MaterialCommunityIcons } from '@expo/vector-icons';
import { AutomationScreen } from '../screens/AutomationScreen';
import { GlassBackdrop } from '../components/layout/GlassBackdrop';
import { FloatingFinnComposer } from '../components/layout/FloatingFinnComposer';
import { CFOScreen } from '../screens/CFOScreen';
import { useMobileChrome } from '../hooks/useMobileChrome';
import { useWorkspaceLayout } from '../hooks/useWorkspaceLayout';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { PortfolioScreen } from '../screens/PortfolioScreen';
import { ReportEntryScreen } from '../screens/ReportScreen';
import { SettingsScreen } from '../screens/SettingsScreen';
import { AdminScreen } from '../screens/AdminScreen';
import { StrategyScreen } from '../screens/StrategyScreen';
import { SetupScreen } from '../screens/SetupScreen';
import { WatchlistScreen } from '../screens/WatchlistScreen';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import { WorkspaceHeader } from '../components/layout/WorkspaceHeader';
import { translate } from '../i18n';
import { useIntelligenceContext } from '../contexts/ActiveIntelligenceContext';

export type ReportNavigationParams = { section?: 'reports' | 'reviews'; notificationType?: string; symbol?: string; tradeReviewId?: number; reportDate?: string; reportType?: 'daily' | 'weekly' | 'monthly' | 'quarterly' };

export type MainTabParamList = {
  Admin: undefined;
  CFO: ReportNavigationParams | undefined;
  Strategy: undefined;
  Watchlist: undefined;
  Setup: { notificationType?: string; symbol?: string; setupId?: number } | undefined;
  Automation: { notificationType?: string; symbol?: string } | undefined;
  Portfolio: undefined;
  Report: ReportNavigationParams | undefined;
  Settings: { portfolioEnvironment?: 'live' | 'paper'; section?: 'portfolio' | 'trader'; returnToPortfolio?: boolean } | undefined;
};

type TabIconName = keyof typeof MaterialCommunityIcons.glyphMap;
const TAB_ICONS: Record<keyof MainTabParamList, { outline: TabIconName; filled: TabIconName }> = {
  Portfolio: { outline: 'wallet-outline', filled: 'wallet' },
  Watchlist: { outline: 'chart-box-outline', filled: 'chart-box' },
  Setup: { outline: 'clipboard-check-outline', filled: 'clipboard-check' },
  Automation: { outline: 'robot-outline', filled: 'robot' },
  CFO: { outline: 'chat-processing-outline', filled: 'chat-processing' },
  Admin: { outline: 'shield-account-outline', filled: 'shield-account' },
  Strategy: { outline: 'layers-outline', filled: 'layers' },
  Report: { outline: 'file-chart-outline', filled: 'file-chart' },
  Settings: { outline: 'account-cog-outline', filled: 'account-cog' },
};

const Tab = createBottomTabNavigator<MainTabParamList>();

export function MainTabNavigator() {
  const { appearance, language } = useAppPreferences();
  const { updateContext } = useIntelligenceContext();
  const colors = preferenceColors(appearance);
  const insets = useSafeAreaInsets();
  const chrome = useMobileChrome();
  const layout = useWorkspaceLayout();
  const tabLabel = (name: keyof MainTabParamList) => name === 'CFO' ? 'CFO'
    : name === 'Watchlist' ? translate(language, 'workspace.analysis')
    : name === 'Setup' ? 'Plan'
    : name === 'Automation' ? 'Bots'
    : name === 'Portfolio' ? translate(language, 'workspace.portfolio')
    : name === 'Report' ? language === 'nl' ? 'Rapporten' : language === 'de' ? 'Berichte' : 'Reports'
    : translate(language, 'workspace.settings');


  return (
    <View style={styles.shell}>
      <Tab.Navigator
        initialRouteName="Portfolio"
        screenListeners={({ route }) => ({
          focus: () => {
            const workspace: Record<keyof MainTabParamList, string> = {
              Admin: 'Settings',
              CFO: 'CFO',
              Strategy: 'My Plan',
              Watchlist: 'Analysis',
              Setup: 'My Plan',
              Automation: 'Automation',
              Portfolio: 'Portfolio',
              Report: 'Reflection',
              Settings: 'Settings',
            };
            updateContext({ screen: workspace[route.name] });
          },
        })}
        screenOptions={({ route, navigation }) => ({
          header: () => <WorkspaceHeader routeName={route.name} onOpenProfile={() => navigation.navigate('Settings')} />,
          headerStatusBarHeight: 0,
          headerStyle: {
            height: 56 + insets.top,
          },
          tabBarActiveTintColor: colors.accent,
          tabBarHideOnKeyboard: true,
          tabBarBackground: () => <GlassBackdrop />,
          tabBarActiveBackgroundColor: appearance === 'light' ? 'rgba(15,23,42,0.07)' : 'rgba(255,255,255,0.12)',
          tabBarInactiveTintColor: colors.textDim,
          tabBarShowLabel: false,
          // Labels remain available to VoiceOver/TalkBack and keyboard users.
          tabBarLabel: tabLabel(route.name),
          tabBarAccessibilityLabel: tabLabel(route.name),
          tabBarButtonTestID: `mobile-tab-${route.name.toLowerCase()}`,
          tabBarIcon: ({ color, focused }) => {
            const icon = TAB_ICONS[route.name];
            return <MaterialCommunityIcons accessible={false}
              name={focused ? icon.filled : icon.outline} size={28} color={color} />;
          },
          tabBarIconStyle: { width: 32, height: 32 },
          tabBarStyle: {
            position: 'absolute',
            start: layout.dockInset,
            end: layout.dockInset,
            bottom: chrome.tabBottom,
            backgroundColor: 'transparent',
            borderTopWidth: 0,
            borderWidth: 1,
            borderColor: appearance === 'light' ? 'rgba(255,255,255,0.9)' : 'rgba(255,255,255,0.18)',
            borderRadius: 32,
            overflow: 'hidden',
            height: chrome.tabHeight,
            paddingBottom: 6,
            paddingTop: 6,
            paddingHorizontal: 5,
            elevation: 8,
          },
          tabBarItemStyle: {
            justifyContent: 'center',
            borderRadius: 26,
            overflow: 'hidden',
          },
          sceneStyle: {
            backgroundColor: colors.background,
          },
        })}
      >
        <Tab.Screen name="Portfolio" component={PortfolioScreen} />
        <Tab.Screen name="Watchlist" component={WatchlistScreen} />
        <Tab.Screen name="Setup" component={SetupScreen} />
        <Tab.Screen name="Automation" component={AutomationScreen} />
        <Tab.Screen name="CFO" component={CFOScreen} />
        <Tab.Screen name="Admin" component={AdminScreen} options={{ tabBarButton: () => null, tabBarItemStyle: { display: 'none' } }} />
        <Tab.Screen name="Strategy" component={StrategyScreen} options={{ tabBarButton: () => null, tabBarItemStyle: { display: 'none' } }} />
        <Tab.Screen name="Report" component={ReportEntryScreen} options={{ tabBarButton: () => null, tabBarItemStyle: { display: 'none' } }} />
        <Tab.Screen
          name="Settings"
          component={SettingsScreen}
          options={{
            tabBarButton: () => null,
            tabBarItemStyle: { display: 'none' },
          }}
        />
      </Tab.Navigator>
      <FloatingFinnComposer />
    </View>
  );
}

const styles = StyleSheet.create({
  shell: {
    flex: 1,
  },
});
