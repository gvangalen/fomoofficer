import { createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { StyleSheet, View } from 'react-native';

import { Feather } from '@expo/vector-icons';
import { AutomationScreen } from '../screens/AutomationScreen';
import { GlassBackdrop } from '../components/layout/GlassBackdrop';
import { FloatingFinnComposer } from '../components/layout/FloatingFinnComposer';
import { CFOScreen } from '../screens/CFOScreen';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { PortfolioScreen } from '../screens/PortfolioScreen';
import { ReportScreen } from '../screens/ReportScreen';
import { SettingsScreen } from '../screens/SettingsScreen';
import { AdminScreen } from '../screens/AdminScreen';
import { StrategyScreen } from '../screens/StrategyScreen';
import { SetupScreen } from '../screens/SetupScreen';
import { WatchlistScreen } from '../screens/WatchlistScreen';
import { preferenceColors, useAppPreferences } from '../preferences/AppPreferencesProvider';
import { WorkspaceHeader } from '../components/layout/WorkspaceHeader';
import { translate } from '../i18n';
import { useIntelligenceContext } from '../contexts/ActiveIntelligenceContext';

export type MainTabParamList = {
  Admin: undefined;
  CFO: undefined;
  Strategy: undefined;
  Watchlist: undefined;
  Setup: { notificationType?: string; symbol?: string } | undefined;
  Automation: { notificationType?: string; symbol?: string } | undefined;
  Portfolio: undefined;
  Report: { notificationType?: string; symbol?: string; tradeReviewId?:number; reportDate?: string; reportType?: 'daily' | 'weekly' | 'monthly' | 'quarterly' } | undefined;
  Settings: { portfolioEnvironment?: 'live' | 'paper'; section?: 'portfolio' | 'trader' } | undefined;
};

const Tab = createBottomTabNavigator<MainTabParamList>();

export function MainTabNavigator() {
  const { appearance, language } = useAppPreferences();
  const { updateContext } = useIntelligenceContext();
  const colors = preferenceColors(appearance);
  const insets = useSafeAreaInsets();
  const bottomOffset = Math.max(insets.bottom, 12);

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
          tabBarActiveTintColor: colors.text,
          tabBarHideOnKeyboard: true,
          tabBarBackground: () => <GlassBackdrop />,
          tabBarActiveBackgroundColor: appearance === 'light' ? 'rgba(15,23,42,0.07)' : 'rgba(255,255,255,0.12)',
          tabBarInactiveTintColor: colors.textDim,
          tabBarIcon: ({ color, size }) => {
            let iconName: "bar-chart-2" | "sliders" | "briefcase" | "file-text" | "cpu" | "message-circle" = 'bar-chart-2';
            if (route.name === 'Watchlist') iconName = 'bar-chart-2';
            else if (route.name === 'Setup') iconName = 'sliders';
            else if (route.name === 'Automation') iconName = 'cpu';
            else if (route.name === 'Portfolio') iconName = 'briefcase';
            else if (route.name === 'Report') iconName = 'file-text';
            else if (route.name === 'CFO') iconName = 'message-circle';

            return <Feather name={iconName} size={20} color={color} />;
          },
          tabBarLabel: route.name === 'CFO' ? 'CFO'
            : route.name === 'Watchlist' ? translate(language, 'workspace.analysis')
            : route.name === 'Setup' ? 'Plan'
            : route.name === 'Automation' ? 'Bots'
            : route.name === 'Portfolio' ? translate(language, 'workspace.portfolio')
            : route.name === 'Report' ? translate(language, 'workspace.reflection')
            : translate(language, 'workspace.settings'),
          tabBarLabelStyle: {
            fontSize: 10,
            fontWeight: '700',
            letterSpacing: 0,
            marginTop: 2,
          },
          tabBarStyle: {
            position: 'absolute',
            start: 12,
            end: 12,
            bottom: bottomOffset,
            backgroundColor: 'transparent',
            borderTopWidth: 0,
            borderWidth: 1,
            borderColor: appearance === 'light' ? 'rgba(255,255,255,0.9)' : 'rgba(255,255,255,0.18)',
            borderRadius: 32,
            overflow: 'hidden',
            height: 66,
            paddingBottom: 5,
            paddingTop: 5,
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
        <Tab.Screen name="Report" component={ReportScreen} options={{ tabBarButton: () => null, tabBarItemStyle: { display: 'none' } }} />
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
