import React, { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ScrollView, ActivityIndicator } from 'react-native';
import { matchKitchen, type Recommendation } from '../api';

const COMMON = ['Rice', 'Beans', 'Plantain', 'Yam', 'Garri', 'Chicken', 'Egg', 'Tomato', 'Pepper', 'Onion'];

export default function KitchenScreen() {
  const [ingredients, setIngredients] = useState<string[]>([]);
  const [input, setInput] = useState('');
  const [results, setResults] = useState<Recommendation[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  function toggleItem(item: string) {
    if (ingredients.includes(item)) setIngredients(ingredients.filter(i => i !== item));
    else setIngredients([...ingredients, item]);
  }

  function addInput() {
    if (input.trim() && !ingredients.includes(input.trim())) {
      setIngredients([...ingredients, input.trim()]);
      setInput('');
    }
  }

  async function handleSearch() {
    if (!ingredients.length) return;
    setLoading(true);
    setSearched(true);
    try {
      const recs = await matchKitchen(ingredients);
      setResults(recs);
    } catch {
      alert('Failed to find matches');
    } finally {
      setLoading(false);
    }
  }

  return (
    <View style={styles.container}>
      <Text style={styles.header}>🍳 Smart Kitchen</Text>
      <Text style={styles.subtitle}>What do you have at home?</Text>

      <View style={styles.inputRow}>
        <TextInput
          style={styles.input}
          placeholder="Add an ingredient..."
          placeholderTextColor="#6B6B7B"
          value={input}
          onChangeText={setInput}
          onSubmitEditing={addInput}
        />
        <TouchableOpacity style={styles.addBtn} onPress={addInput}>
          <Text style={styles.addBtnText}>+</Text>
        </TouchableOpacity>
      </View>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={styles.tagsScroll}>
        <View style={styles.tagsContainer}>
          {COMMON.map(item => (
            <TouchableOpacity 
              key={item} 
              style={[styles.tag, ingredients.includes(item) && styles.tagActive]}
              onPress={() => toggleItem(item)}
            >
              <Text style={[styles.tagText, ingredients.includes(item) && styles.tagTextActive]}>{item}</Text>
            </TouchableOpacity>
          ))}
        </View>
      </ScrollView>

      {ingredients.length > 0 && (
        <View style={styles.selectedArea}>
          <View style={styles.selectedTags}>
            {ingredients.filter(i => !COMMON.includes(i)).map(item => (
              <TouchableOpacity key={item} style={styles.tagActive} onPress={() => toggleItem(item)}>
                <Text style={styles.tagTextActive}>{item} ✕</Text>
              </TouchableOpacity>
            ))}
          </View>
          <TouchableOpacity style={styles.searchBtn} onPress={handleSearch} disabled={loading}>
            {loading ? <ActivityIndicator color="#FFF" /> : <Text style={styles.searchBtnText}>Find Matches ({ingredients.length})</Text>}
          </TouchableOpacity>
        </View>
      )}

      <ScrollView style={styles.resultsArea}>
        {searched && !loading && results.length === 0 && (
          <Text style={styles.emptyText}>No exact matches found. Try adding more items!</Text>
        )}
        {results.map((r, i) => (
          <View key={i} style={styles.resultCard}>
            <View style={styles.resultHeader}>
              <Text style={styles.dishName}>{r.dish.name_english}</Text>
              <Text style={styles.matchScore}>{r.match_percentage}% Match</Text>
            </View>
            {r.missing_ingredients && r.missing_ingredients.length > 0 && (
              <Text style={styles.missing}>Missing: {r.missing_ingredients.join(', ')}</Text>
            )}
            {r.substitution_tips && r.substitution_tips.length > 0 && (
              <View style={styles.tips}>
                {r.substitution_tips.map((tip, j) => <Text key={j} style={styles.tipText}>💡 {tip}</Text>)}
              </View>
            )}
          </View>
        ))}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0A0A0F', paddingTop: 60, paddingHorizontal: 20 },
  header: { fontSize: 24, fontWeight: '800', color: '#FFF' },
  subtitle: { fontSize: 14, color: '#A0A0B0', marginBottom: 20, marginTop: 4 },
  inputRow: { flexDirection: 'row', gap: 10, marginBottom: 15 },
  input: { flex: 1, backgroundColor: '#1A1A24', borderWidth: 1, borderColor: 'rgba(255,255,255,0.08)', borderRadius: 12, padding: 12, color: '#FFF' },
  addBtn: { backgroundColor: '#E85D04', width: 48, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  addBtnText: { color: '#FFF', fontSize: 24, fontWeight: '600' },
  tagsScroll: { flexGrow: 0, marginBottom: 15 },
  tagsContainer: { flexDirection: 'row', gap: 8, paddingBottom: 5 },
  tag: { paddingVertical: 8, paddingHorizontal: 14, borderRadius: 20, backgroundColor: '#1A1A24', borderWidth: 1, borderColor: '#22222E' },
  tagActive: { backgroundColor: 'rgba(45,106,79,0.2)', borderColor: '#2D6A4F', paddingVertical: 8, paddingHorizontal: 14, borderRadius: 20, margin: 4 },
  tagText: { color: '#888', fontSize: 13 },
  tagTextActive: { color: '#34D399', fontSize: 13, fontWeight: '600' },
  selectedArea: { borderTopWidth: 1, borderTopColor: 'rgba(255,255,255,0.05)', paddingTop: 15, marginBottom: 15 },
  selectedTags: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 15 },
  searchBtn: { backgroundColor: '#E85D04', padding: 14, borderRadius: 12, alignItems: 'center' },
  searchBtnText: { color: '#FFF', fontWeight: '700', fontSize: 15 },
  resultsArea: { flex: 1 },
  emptyText: { color: '#A0A0B0', textAlign: 'center', marginTop: 30 },
  resultCard: { backgroundColor: '#1A1A24', borderRadius: 12, padding: 16, marginBottom: 12, borderWidth: 1, borderColor: 'rgba(255,255,255,0.08)' },
  resultHeader: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 },
  dishName: { color: '#FFF', fontSize: 16, fontWeight: '600', flex: 1 },
  matchScore: { color: '#34D399', fontSize: 13, fontWeight: '700', backgroundColor: 'rgba(52,211,153,0.1)', paddingHorizontal: 8, paddingVertical: 4, borderRadius: 8 },
  missing: { color: '#EF4444', fontSize: 12, marginBottom: 8 },
  tips: { backgroundColor: 'rgba(255,183,3,0.1)', padding: 10, borderRadius: 8 },
  tipText: { color: '#FFB703', fontSize: 12, marginBottom: 4 },
});
