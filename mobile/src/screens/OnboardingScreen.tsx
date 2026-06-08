import React, { useState } from 'react';
import { View, Text, TouchableOpacity, StyleSheet, ScrollView, ActivityIndicator } from 'react-native';
import { completeOnboarding, type OnboardingData } from '../api';

const GOALS = ['eat_healthier', 'lose_weight', 'manage_condition', 'gain_muscle', 'explore'];
const RESTRICTIONS = ['none', 'vegan', 'vegetarian', 'gluten_free', 'dairy_free', 'nut_free'];

export default function OnboardingScreen({ onComplete }: { onComplete: () => void }) {
  const [goal, setGoal] = useState<string>('explore');
  const [diet, setDiet] = useState<string[]>(['none']);
  const [loading, setLoading] = useState(false);

  function toggleDiet(val: string) {
    if (val === 'none') {
      setDiet(['none']);
    } else {
      const next = diet.includes(val) ? diet.filter(d => d !== val) : [...diet.filter(d => d !== 'none'), val];
      setDiet(next.length === 0 ? ['none'] : next);
    }
  }

  async function handleFinish() {
    setLoading(true);
    try {
      const data: OnboardingData = {
        health_goal: goal,
        dietary_restrictions: diet.includes('none') ? [] : diet,
        preferred_regions: [],
        medical_conditions: [],
        novelty_gradient: 'balanced',
      };
      await completeOnboarding(data);
      onComplete();
    } catch (e) {
      alert('Error saving preferences');
    } finally {
      setLoading(false);
    }
  }

  return (
    <ScrollView style={styles.container} contentContainerStyle={styles.content}>
      <Text style={styles.title}>Personalize Your Taste</Text>
      
      <Text style={styles.label}>What is your primary goal?</Text>
      <View style={styles.grid}>
        {GOALS.map(g => (
          <TouchableOpacity 
            key={g} 
            style={[styles.pill, goal === g && styles.pillActive]}
            onPress={() => setGoal(g)}
          >
            <Text style={[styles.pillText, goal === g && styles.pillTextActive]}>{g.replace('_', ' ')}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <Text style={styles.label}>Any dietary restrictions?</Text>
      <View style={styles.grid}>
        {RESTRICTIONS.map(r => (
          <TouchableOpacity 
            key={r} 
            style={[styles.pill, diet.includes(r) && styles.pillActive]}
            onPress={() => toggleDiet(r)}
          >
            <Text style={[styles.pillText, diet.includes(r) && styles.pillTextActive]}>{r.replace('_', ' ')}</Text>
          </TouchableOpacity>
        ))}
      </View>

      <TouchableOpacity style={styles.button} onPress={handleFinish} disabled={loading}>
        {loading ? <ActivityIndicator color="#FFF" /> : <Text style={styles.buttonText}>Finish Setup</Text>}
      </TouchableOpacity>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0A0A0F' },
  content: { padding: 20, paddingTop: 60, paddingBottom: 40 },
  title: { fontSize: 28, fontWeight: '800', color: '#FFF', marginBottom: 30 },
  label: { fontSize: 16, fontWeight: '600', color: '#A0A0B0', marginBottom: 12, marginTop: 10 },
  grid: { flexDirection: 'row', flexWrap: 'wrap', gap: 10, marginBottom: 20 },
  pill: {
    paddingVertical: 10, paddingHorizontal: 16, borderRadius: 20,
    backgroundColor: '#1A1A24', borderWidth: 1, borderColor: 'rgba(255,255,255,0.08)',
  },
  pillActive: { backgroundColor: 'rgba(232,93,4,0.15)', borderColor: '#E85D04' },
  pillText: { color: '#888', textTransform: 'capitalize' },
  pillTextActive: { color: '#E85D04', fontWeight: '600' },
  button: { backgroundColor: '#E85D04', padding: 16, borderRadius: 12, alignItems: 'center', marginTop: 40 },
  buttonText: { color: '#FFF', fontSize: 16, fontWeight: '700' },
});
