import React, { useState, useEffect } from 'react';
import { View, Text, StyleSheet, ScrollView, ActivityIndicator, TouchableOpacity } from 'react-native';
import { getRecommendations, getVarietyScore, type Recommendation, type VarietyScoreData, getToken } from '../api';

// ─── Color Palette ───
const C = {
  bg: '#0A0A0F', card: '#1A1A24', border: 'rgba(255,255,255,0.08)',
  primary: '#E85D04', secondary: '#2D6A4F', accent: '#FFB703',
  success: '#34D399', textPrimary: '#F5F5F5', textSecondary: '#A0A0B0', textMuted: '#6B6B7B',
};

// ─── Variety Ring ───
function VarietyRing({ score, rank }: { score: number; rank: string }) {
  const color = score >= 80 ? C.success : score >= 60 ? C.secondary : score >= 40 ? C.accent : C.primary;
  const rankLabels: Record<string, string> = {
    creature_of_habit: 'Creature of Habit', steady_eater: 'Steady Eater',
    curious_cook: 'Curious Cook', food_explorer: 'Food Explorer',
    culinary_adventurer: 'Culinary Adventurer',
  };
  return (
    <View style={styles.ringContainer}>
      <View style={[styles.ringOuter, { borderColor: color }]}>
        <Text style={[styles.ringScore, { color }]}>{score}</Text>
        <Text style={styles.ringRank}>{rankLabels[rank] || rank}</Text>
      </View>
    </View>
  );
}

// ─── Dish Card ───
function DishCard({ rec }: { rec: Recommendation }) {
  const { dish } = rec;
  const emoji: Record<string, string> = {
    soup: '🥘', stew: '🫕', rice_dish: '🍚', swallow: '🫓',
    porridge: '🥣', protein: '🍗', snack: '🥟', drink: '🥤',
  };
  return (
    <View style={styles.dishCard}>
      <View style={styles.dishEmoji}>
        <Text style={{ fontSize: 36 }}>{emoji[dish.base_category] || '🍽️'}</Text>
      </View>
      <View style={styles.dishInfo}>
        <Text style={styles.dishName}>{dish.name_english}</Text>
        <View style={styles.dishMeta}>
          <Text style={styles.dishRegion}>{dish.region.replace('_', ' ')}</Text>
          {dish.calories_per_serving && <Text style={styles.dishCal}>{dish.calories_per_serving} cal</Text>}
        </View>
        {rec.trend_badge && <Text style={styles.trendBadge}>{rec.trend_badge}</Text>}
        {rec.anti_repetition_note && <Text style={styles.antiRepNote}>{rec.anti_repetition_note}</Text>}
      </View>
    </View>
  );
}

export default function HomeScreen({ onAuthRequired }: { onAuthRequired: () => void }) {
  const [recs, setRecs] = useState<Recommendation[]>([]);
  const [vs, setVs] = useState<VarietyScoreData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadData() {
      if (getToken()) {
        try {
          const [recsData, vsData] = await Promise.all([
            getRecommendations(undefined, 6).catch(() => []),
            getVarietyScore().catch(() => null),
          ]);
          setRecs(recsData);
          setVs(vsData);
        } finally {
          setLoading(false);
        }
      } else {
        setLoading(false);
      }
    }
    loadData();
  }, []);

  return (
    <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
      {/* Header */}
      <View style={styles.header}>
        <Text style={styles.logo}>🍲 NaijaFood</Text>
        <Text style={styles.logoAI}>AI</Text>
      </View>

      {/* Variety Score Card */}
      <View style={styles.scoreSection}>
        <VarietyRing score={vs?.current_score || 50} rank={vs?.rank_label || 'curious_cook'} />
        <View style={styles.scoreText}>
          <Text style={styles.scoreTitle}>Your Variety Score</Text>
          <Text style={styles.scoreSubtitle}>
            {vs && vs.current_score >= 60 ? 'Great diversity! Keep exploring.' : 'Try dishes from new regions!'}
          </Text>
        </View>
      </View>

      {/* Recommendations */}
      <View style={styles.section}>
        <Text style={styles.sectionTitle}>🍽️ Today's Picks</Text>
        {loading ? (
          <ActivityIndicator size="large" color={C.primary} />
        ) : recs.length > 0 ? (
          recs.map((rec) => <DishCard key={rec.dish.id} rec={rec} />)
        ) : (
          <View style={styles.emptyState}>
            <Text style={{ fontSize: 40, textAlign: 'center' }}>🔍</Text>
            <Text style={styles.emptyText}>Sign in to get personalized recommendations</Text>
            <TouchableOpacity style={styles.loginBtn} onPress={onAuthRequired}>
              <Text style={styles.loginBtnText}>Sign In</Text>
            </TouchableOpacity>
          </View>
        )}
      </View>
    </ScrollView>
  );
}

// ─── Styles ───
const styles = StyleSheet.create({
  scrollView: { flex: 1, paddingHorizontal: 20 },
  header: { flexDirection: 'row', alignItems: 'center', gap: 8, paddingTop: 60, paddingBottom: 20 },
  logo: { fontSize: 22, fontWeight: '800', color: C.primary },
  logoAI: { fontSize: 10, fontWeight: '700', color: '#FFF', backgroundColor: C.primary, paddingHorizontal: 6, paddingVertical: 2, borderRadius: 10, overflow: 'hidden' },
  scoreSection: { flexDirection: 'row', alignItems: 'center', gap: 20, backgroundColor: C.card, borderRadius: 16, padding: 20, borderWidth: 1, borderColor: C.border, marginBottom: 24 },
  ringContainer: { alignItems: 'center', justifyContent: 'center' },
  ringOuter: { width: 80, height: 80, borderRadius: 40, borderWidth: 4, alignItems: 'center', justifyContent: 'center' },
  ringScore: { fontSize: 24, fontWeight: '800' },
  ringRank: { fontSize: 8, color: C.textMuted, textAlign: 'center' },
  scoreText: { flex: 1 },
  scoreTitle: { fontSize: 16, fontWeight: '600', color: C.textPrimary, marginBottom: 4 },
  scoreSubtitle: { fontSize: 13, color: C.textSecondary, lineHeight: 18 },
  section: { marginBottom: 24 },
  sectionTitle: { fontSize: 20, fontWeight: '700', color: C.textPrimary, marginBottom: 16 },
  dishCard: { flexDirection: 'row', gap: 14, backgroundColor: C.card, borderRadius: 12, padding: 14, marginBottom: 10, borderWidth: 1, borderColor: C.border },
  dishEmoji: { width: 56, height: 56, borderRadius: 12, backgroundColor: 'rgba(232,93,4,0.08)', alignItems: 'center', justifyContent: 'center' },
  dishInfo: { flex: 1 },
  dishName: { fontSize: 15, fontWeight: '600', color: C.textPrimary, marginBottom: 4 },
  dishMeta: { flexDirection: 'row', gap: 10, marginBottom: 4 },
  dishRegion: { fontSize: 11, color: C.secondary, backgroundColor: 'rgba(45,106,79,0.15)', paddingHorizontal: 8, paddingVertical: 2, borderRadius: 10, overflow: 'hidden', textTransform: 'capitalize' },
  dishCal: { fontSize: 11, color: C.textMuted },
  trendBadge: { fontSize: 11, fontWeight: '600', color: C.accent, marginTop: 2 },
  antiRepNote: { fontSize: 11, color: C.success, marginTop: 2 },
  emptyState: { alignItems: 'center', paddingVertical: 40, backgroundColor: C.card, borderRadius: 16, borderWidth: 1, borderColor: C.border },
  emptyText: { fontSize: 14, color: C.textSecondary, textAlign: 'center', marginTop: 12, marginBottom: 16, paddingHorizontal: 20 },
  loginBtn: { backgroundColor: C.primary, paddingHorizontal: 20, paddingVertical: 10, borderRadius: 8 },
  loginBtnText: { color: '#FFF', fontWeight: '600' },
});
