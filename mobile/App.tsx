import { StatusBar } from 'expo-status-bar';
import { StyleSheet, Text, View, TouchableOpacity, ActivityIndicator } from 'react-native';
import { useState, useEffect } from 'react';
import { getToken, hydrateToken } from './src/api';

import HomeScreen from './src/screens/HomeScreen';
import KitchenScreen from './src/screens/KitchenScreen';
import ProfileScreen from './src/screens/ProfileScreen';
import LoginScreen from './src/screens/LoginScreen';
import OnboardingScreen from './src/screens/OnboardingScreen';

const C = { bg: '#0A0A0F', card: '#1A1A24', border: 'rgba(255,255,255,0.08)', primary: '#E85D04', textMuted: '#6B6B7B' };

export default function App() {
  const [activeTab, setActiveTab] = useState<'home' | 'kitchen' | 'profile'>('home');
  const [authView, setAuthView] = useState<'none' | 'login' | 'onboarding'>('none');
  const [isInitializing, setIsInitializing] = useState(true);

  useEffect(() => {
    let active = true;
    hydrateToken().then((token) => {
      if (!active) return;
      if (!token) setAuthView('login');
      setIsInitializing(false);
    });
    return () => { active = false; };
  }, []);

  if (isInitializing) {
    return <View style={styles.center}><ActivityIndicator color={C.primary} size="large" /></View>;
  }

  // Auth/Onboarding Flow Overrides
  if (authView === 'login') {
    return (
      <View style={styles.container}>
        <StatusBar style="light" />
        <LoginScreen onLoginSuccess={() => setAuthView('none')} />
        <TouchableOpacity style={styles.skipBtn} onPress={() => setAuthView('none')}>
          <Text style={styles.skipText}>Skip for now</Text>
        </TouchableOpacity>
      </View>
    );
  }

  if (authView === 'onboarding') {
    return (
      <View style={styles.container}>
        <StatusBar style="light" />
        <OnboardingScreen onComplete={() => setAuthView('none')} />
        <TouchableOpacity style={styles.skipBtn} onPress={() => setAuthView('none')}>
          <Text style={styles.skipText}>Skip Onboarding</Text>
        </TouchableOpacity>
      </View>
    );
  }

  // Main App Content
  return (
    <View style={styles.container}>
      <StatusBar style="light" />

      {activeTab === 'home' && <HomeScreen onAuthRequired={() => setAuthView('login')} />}
      {activeTab === 'kitchen' && <KitchenScreen />}
      {activeTab === 'profile' && <ProfileScreen onLogout={() => { setActiveTab('home'); setAuthView('login'); }} />}

      {/* Bottom Tab Bar */}
      <View style={styles.tabBar}>
        {[
          { key: 'home' as const, icon: '🏠', label: 'Home' },
          { key: 'kitchen' as const, icon: '🍳', label: 'Kitchen' },
          { key: 'profile' as const, icon: '👤', label: 'Profile' },
        ].map((tab) => (
          <TouchableOpacity
            key={tab.key}
            style={[styles.tab, activeTab === tab.key && styles.tabActive]}
            onPress={() => {
              if (tab.key !== 'home' && !getToken()) {
                setAuthView('login');
              } else {
                setActiveTab(tab.key);
              }
            }}
          >
            <Text style={{ fontSize: 20, opacity: activeTab === tab.key ? 1 : 0.6 }}>{tab.icon}</Text>
            <Text style={[styles.tabLabel, activeTab === tab.key && styles.tabLabelActive]}>
              {tab.label}
            </Text>
          </TouchableOpacity>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: C.bg },
  center: { flex: 1, backgroundColor: C.bg, justifyContent: 'center', alignItems: 'center' },
  tabBar: {
    flexDirection: 'row', backgroundColor: C.card,
    borderTopWidth: 1, borderTopColor: C.border,
    paddingBottom: 34, paddingTop: 10,
  },
  tab: { flex: 1, alignItems: 'center', gap: 4 },
  tabActive: {},
  tabLabel: { fontSize: 11, color: C.textMuted },
  tabLabelActive: { color: C.primary, fontWeight: '600' },
  skipBtn: { position: 'absolute', bottom: 50, alignSelf: 'center' },
  skipText: { color: C.textMuted, fontSize: 14, textDecorationLine: 'underline' }
});
