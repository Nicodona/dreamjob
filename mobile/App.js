import { BottomTabBar, createBottomTabNavigator } from '@react-navigation/bottom-tabs';
import { createNavigationContainerRef, DefaultTheme, NavigationContainer } from '@react-navigation/native';
import { createNativeStackNavigator } from '@react-navigation/native-stack';
import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Platform, Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';
import Svg, { Circle, Path, Rect } from 'react-native-svg';

import { api, loadToken, saveToken, setSignedOutHandler } from './src/api';
import { AppContext, Loading } from './src/components';
import { SIDEBAR, useLayout } from './src/layout';
import ApplicationScreen from './src/screens/ApplicationScreen';
import JobScreen from './src/screens/JobScreen';
import JobsScreen from './src/screens/JobsScreen';
import LearnScreen from './src/screens/LearnScreen';
import LessonScreen from './src/screens/LessonScreen';
import MeScreen from './src/screens/MeScreen';
import PracticeScreen from './src/screens/PracticeScreen';
import SignInScreen from './src/screens/SignInScreen';
import SkillScreen from './src/screens/SkillScreen';
import TodayScreen from './src/screens/TodayScreen';
import TrackScreen from './src/screens/TrackScreen';
import { colors } from './src/theme';

const Tabs = createBottomTabNavigator();
const Stack = createNativeStackNavigator();

const ICONS = {
  Today: <><Circle cx="12" cy="12" r="4" /><Path d="M12 2v3M12 19v3M2 12h3M19 12h3M5 5l2 2M17 17l2 2M19 5l-2 2M7 17l-2 2" /></>,
  Jobs: <><Rect x="3" y="7" width="18" height="13" rx="2" /><Path d="M9 7V5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2v2M3 13h18" /></>,
  Track: <><Path d="M4 6h10M4 12h16M4 18h7" /><Circle cx="18" cy="6" r="2" /><Circle cx="15" cy="18" r="2" /></>,
  Practice: <><Path d="M21 12a8 8 0 0 1-12 7l-5 1 1-4.5A8 8 0 1 1 21 12z" /><Path d="M9 10h6M9 14h4" /></>,
  Learn: <><Path d="M3 6l9-3 9 3-9 3-9-3z" /><Path d="M7 9v6c2 2 8 2 10 0V9M21 6v6" /></>,
  Me: <><Circle cx="12" cy="8" r="4" /><Path d="M4 21c1-5 15-5 16 0" /></>,
};
const LABELS = { Today: 'Today', Jobs: 'Jobs', Track: 'My applications', Practice: 'Practice', Learn: 'Learn', Me: 'Me' };
const SHORT = { ...LABELS, Track: 'Track' };

// The website keeps its place in the address bar, so Back and reload work.
const linking = Platform.OS === 'web' ? {
  prefixes: [],
  config: {
    initialRouteName: 'Main',
    screens: {
      SignIn: 'sign-in',
      Main: { path: '', screens: { Today: '', Jobs: 'jobs', Track: 'applications', Practice: 'practice', Learn: 'learn' } },
      Job: { path: 'jobs/:id', parse: { id: Number } },
      Application: { path: 'applications/:id', parse: { id: Number } },
      Lesson: { path: 'learn/:number', parse: { number: Number } },
      Skill: { path: 'learn/stack/:track/:number', parse: { number: Number } },
      Me: 'me',
    },
  },
} : undefined;
const documentTitle = { formatter: () => 'DreamJob' };
const theme = { ...DefaultTheme, colors: { ...DefaultTheme.colors, background: colors.bg } };
const nav = createNavigationContainerRef();
const SECTION = { Job: 'Jobs', Application: 'Track', Lesson: 'Learn', Skill: 'Learn', Me: 'Me' };

function TabIcon({ name, color }) {
  return <Svg width={22} height={22} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round">{ICONS[name]}</Svg>;
}

// On a computer (or a tablet on its side) the tabs become a menu on the left.
function Sidebar({ current, tab, me }) {
  const insets = useSafeAreaInsets();
  const section = SECTION[current] || tab || 'Today';
  const item = (name) => {
    const on = section === name;
    return (
      <Pressable key={name} accessibilityRole="button" accessibilityState={{ selected: on }} accessibilityLabel={LABELS[name]}
        onPress={() => (name === 'Me' ? nav.navigate('Me') : nav.navigate('Main', { screen: name }))}
        style={({ hovered }) => [s.navItem, on ? s.navOn : hovered && s.navHover]}>
        <TabIcon name={name} color={on ? colors.gold : colors.navyText} />
        <Text style={[s.navText, on && s.navTextOn]}>{LABELS[name]}</Text>
      </Pressable>
    );
  };
  return (
    <View style={[s.sidebar, { paddingTop: insets.top + 28 }]}>
      <Text style={s.brand}>Dream<Text style={{ color: colors.gold }}>Job</Text></Text>
      <Text style={s.brandSmall} numberOfLines={2}>{me?.full_name || ''}</Text>
      <View style={{ height: 18 }} />
      {['Today', 'Jobs', 'Track', 'Practice', 'Learn'].map(item)}
      <View style={s.grow} />
      {item('Me')}
    </View>
  );
}

function MainTabs() {
  const { wide } = useLayout();
  const screen = (name, Component) => (
    <Tabs.Screen name={name} component={Component}
      options={{ tabBarLabel: SHORT[name], tabBarIcon: ({ color }) => <TabIcon name={name} color={color} /> }} />
  );
  return (
    <Tabs.Navigator
      tabBar={(props) => (wide ? null : <BottomTabBar {...props} />)}
      screenOptions={{ headerShown: false, tabBarActiveTintColor: colors.navy, tabBarInactiveTintColor: colors.faint,
        tabBarLabelStyle: { fontSize: 11, fontWeight: '600' }, tabBarStyle: { borderTopColor: colors.line } }}>
      {screen('Today', TodayScreen)}
      {screen('Jobs', JobsScreen)}
      {screen('Track', TrackScreen)}
      {screen('Practice', PracticeScreen)}
      {screen('Learn', LearnScreen)}
    </Tabs.Navigator>
  );
}

export default function App() {
  const [ready, setReady] = useState(false);
  const [me, setMe] = useState(null);
  const { wide } = useLayout();
  const [where, setWhere] = useState({ current: 'Today', tab: 'Today' });
  const track = useCallback(() => {
    const main = nav.getRootState()?.routes?.find((r) => r.name === 'Main')?.state;
    setWhere({ current: nav.getCurrentRoute()?.name || 'Today', tab: main ? main.routes[main.index ?? 0]?.name : 'Today' });
  }, []);

  const signIn = useCallback(async (session) => {
    await saveToken(session.token);
    setMe(session.me);
  }, []);
  const signOut = useCallback(async () => {
    await saveToken(null);
    setMe(null);
  }, []);

  useEffect(() => {
    setSignedOutHandler(() => setMe(null));
    (async () => {
      if (await loadToken()) {
        try {
          setMe((await api.me()).me);
        } catch (error) {
          // No network: keep the session and let the pages say so.
          if (error.response?.status !== 401) setMe({ full_name: '' });
        }
      }
      setReady(true);
    })();
  }, []);

  const value = useMemo(() => ({ me, setMe, signIn, signOut }), [me, signIn, signOut]);
  if (!ready) return <SafeAreaProvider><View style={s.shell}><Loading /></View></SafeAreaProvider>;

  return (
    <SafeAreaProvider>
      <AppContext.Provider value={value}>
        <StatusBar style="light" />
        <NavigationContainer ref={nav} theme={theme} linking={linking} documentTitle={documentTitle} onReady={track} onStateChange={track}>
          <View style={s.shell}>
            {wide && me ? <Sidebar current={where.current} tab={where.tab} me={me} /> : null}
            <View style={s.grow}>
              <Stack.Navigator screenOptions={{ headerShown: false, contentStyle: { backgroundColor: colors.bg } }}>
                {me ? (
                  <>
                    <Stack.Screen name="Main" component={MainTabs} />
                    <Stack.Screen name="Job" component={JobScreen} />
                    <Stack.Screen name="Application" component={ApplicationScreen} />
                    <Stack.Screen name="Lesson" component={LessonScreen} />
                    <Stack.Screen name="Skill" component={SkillScreen} />
                    <Stack.Screen name="Me" component={MeScreen} />
                  </>
                ) : (
                  <Stack.Screen name="SignIn" component={SignInScreen} />
                )}
              </Stack.Navigator>
            </View>
          </View>
        </NavigationContainer>
      </AppContext.Provider>
    </SafeAreaProvider>
  );
}

const s = StyleSheet.create({
  shell: { flex: 1, flexDirection: 'row', backgroundColor: colors.bg },
  grow: { flex: 1, minWidth: 0 },
  sidebar: { width: SIDEBAR, backgroundColor: colors.navy, paddingHorizontal: 16, paddingBottom: 20, gap: 4 },
  brand: { color: colors.white, fontSize: 26, fontWeight: '800', paddingHorizontal: 12, letterSpacing: -0.5 },
  brandSmall: { color: colors.navyText, fontSize: 13, paddingHorizontal: 12, marginTop: 2 },
  navItem: { flexDirection: 'row', alignItems: 'center', gap: 12, paddingHorizontal: 12, paddingVertical: 11, borderRadius: 10 },
  navOn: { backgroundColor: 'rgba(255,255,255,0.10)' },
  navHover: { backgroundColor: 'rgba(255,255,255,0.06)' },
  navText: { color: colors.navyText, fontSize: 15, fontWeight: '600' },
  navTextOn: { color: colors.white },
});
