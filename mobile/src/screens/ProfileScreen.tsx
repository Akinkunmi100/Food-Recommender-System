import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, TouchableOpacity, ActivityIndicator } from 'react-native';
import { getProfile, getVarietyScore, removeToken, type UserProfile, type VarietyScoreData } from '../api';

export default function ProfileScreen({ onLogout }: { onLogout: () => void }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [vs, setVs] = useState<VarietyScoreData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      getProfile().catch(() => null),
      getVarietyScore().catch(() => null)
    ]).then(([u, v]) => {
      setUser(u);
      setVs(v);
    }).finally(() => setLoading(false));
  }, []);

  function handleLogout() {
    removeToken().then(onLogout);
  }

  if (loading) {
    return <View style={[styles.container, { justifyContent: 'center' }]}><ActivityIndicator color="#E85D04" /></View>;
  }

  if (!user) {
    return (
      <View style={[styles.container, { justifyContent: 'center', alignItems: 'center' }]}>
        <Text style={styles.errorText}>Unable to load profile.</Text>
        <TouchableOpacity style={styles.logoutBtn} onPress={handleLogout}>
          <Text style={styles.logoutText}>Sign In Again</Text>
        </TouchableOpacity>
      </View>
    );
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={{ padding: 20, paddingTop: 60 }}>
      <View style={styles.header}>
        <View style={styles.avatar}>
          <Text style={styles.avatarText}>{user.full_name?.[0]?.toUpperCase() || '👤'}</Text>
        </View>
        <View style={styles.headerInfo}>
          <Text style={styles.name}>{user.full_name || 'Food Explorer'}</Text>
          <Text style={styles.email}>{user.email}</Text>
          <View style={styles.badges}>
            {user.is_premium && <Text style={styles.premiumBadge}>⭐ Premium</Text>}
            <Text style={styles.gradientBadge}>{user.novelty_gradient.replace('_', ' ')}</Text>
          </View>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Variety Stats</Text>
        <View style={styles.statsRow}>
          <View style={styles.statBox}>
            <Text style={styles.statValue}>{vs?.current_score || 0}</Text>
            <Text style={styles.statLabel}>Score</Text>
          </View>
          <View style={styles.statDivider} />
          <View style={styles.statBox}>
            <Text style={styles.statValue}>{vs?.rank_label.replace('_', ' ') || 'Newbie'}</Text>
            <Text style={styles.statLabel}>Current Rank</Text>
          </View>
        </View>
      </View>

      <View style={styles.card}>
        <Text style={styles.cardTitle}>Account Settings</Text>
        <TouchableOpacity style={styles.menuItem}>
          <Text style={styles.menuText}>Dietary Preferences</Text>
          <Text style={styles.menuArrow}>›</Text>
        </TouchableOpacity>
        <View style={styles.menuDivider} />
        <TouchableOpacity style={styles.menuItem}>
          <Text style={styles.menuText}>Subscription Plan</Text>
          <Text style={styles.menuArrow}>›</Text>
        </TouchableOpacity>
      </View>

      <TouchableOpacity style={styles.logoutBtn} onPress={handleLogout}>
        <Text style={styles.logoutText}>Log Out</Text>
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0A0A0F' },
  errorText: { color: '#EF4444', marginBottom: 20 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 15, marginBottom: 30 },
  avatar: { width: 70, height: 70, borderRadius: 35, backgroundColor: 'rgba(232,93,4,0.15)', alignItems: 'center', justifyContent: 'center', borderWidth: 2, borderColor: '#E85D04' },
  avatarText: { fontSize: 30, color: '#FFF' },
  headerInfo: { flex: 1 },
  name: { fontSize: 22, fontWeight: '700', color: '#FFF', marginBottom: 2 },
  email: { fontSize: 13, color: '#A0A0B0', marginBottom: 8 },
  badges: { flexDirection: 'row', gap: 6 },
  premiumBadge: { color: '#FFB703', backgroundColor: 'rgba(255,183,3,0.1)', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 10, fontSize: 10, fontWeight: '700', overflow: 'hidden' },
  gradientBadge: { color: '#34D399', backgroundColor: 'rgba(52,211,153,0.1)', paddingHorizontal: 8, paddingVertical: 3, borderRadius: 10, fontSize: 10, fontWeight: '700', overflow: 'hidden', textTransform: 'capitalize' },
  card: { backgroundColor: '#1A1A24', borderRadius: 16, padding: 20, marginBottom: 20, borderWidth: 1, borderColor: 'rgba(255,255,255,0.05)' },
  cardTitle: { color: '#FFF', fontSize: 16, fontWeight: '600', marginBottom: 15 },
  statsRow: { flexDirection: 'row', alignItems: 'center' },
  statBox: { flex: 1, alignItems: 'center' },
  statDivider: { width: 1, height: 40, backgroundColor: 'rgba(255,255,255,0.08)' },
  statValue: { color: '#E85D04', fontSize: 24, fontWeight: '800', marginBottom: 4, textTransform: 'capitalize' },
  statLabel: { color: '#A0A0B0', fontSize: 12 },
  menuItem: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', paddingVertical: 12 },
  menuText: { color: '#E4E4E7', fontSize: 15 },
  menuArrow: { color: '#6B6B7B', fontSize: 20 },
  menuDivider: { height: 1, backgroundColor: 'rgba(255,255,255,0.05)' },
  logoutBtn: { backgroundColor: 'rgba(239,68,68,0.1)', padding: 16, borderRadius: 12, alignItems: 'center', marginTop: 10, borderWidth: 1, borderColor: 'rgba(239,68,68,0.3)' },
  logoutText: { color: '#EF4444', fontSize: 15, fontWeight: '600' },
});
