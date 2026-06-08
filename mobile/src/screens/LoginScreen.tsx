import React, { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet, ActivityIndicator } from 'react-native';
import { login, setToken } from '../api';

export default function LoginScreen({ onLoginSuccess }: { onLoginSuccess: () => void }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleLogin() {
    if (!email || !password) {
      setError('Please fill all fields');
      return;
    }
    setLoading(true);
    setError('');
    try {
      const { access_token, refresh_token } = await login(email, password);
      await setToken(access_token, refresh_token);
      onLoginSuccess();
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : 'Login failed');
    } finally {
      setLoading(false);
    }
  }

  return (
    <View style={styles.container}>
      <Text style={styles.title}>🍲 NaijaFood AI</Text>
      <Text style={styles.subtitle}>Sign in to your account</Text>

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <TextInput
        style={styles.input}
        placeholder="Email"
        placeholderTextColor="#6B6B7B"
        value={email}
        onChangeText={setEmail}
        autoCapitalize="none"
        keyboardType="email-address"
      />
      <TextInput
        style={styles.input}
        placeholder="Password"
        placeholderTextColor="#6B6B7B"
        value={password}
        onChangeText={setPassword}
        secureTextEntry
      />

      <TouchableOpacity style={styles.button} onPress={handleLogin} disabled={loading}>
        {loading ? <ActivityIndicator color="#FFF" /> : <Text style={styles.buttonText}>Sign In</Text>}
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, backgroundColor: '#0A0A0F', justifyContent: 'center', padding: 20 },
  title: { fontSize: 32, fontWeight: '800', color: '#E85D04', textAlign: 'center', marginBottom: 10 },
  subtitle: { fontSize: 16, color: '#A0A0B0', textAlign: 'center', marginBottom: 30 },
  error: { color: '#EF4444', textAlign: 'center', marginBottom: 15 },
  input: {
    backgroundColor: '#1A1A24', borderWidth: 1, borderColor: 'rgba(255,255,255,0.08)',
    color: '#F5F5F5', padding: 16, borderRadius: 12, marginBottom: 16, fontSize: 16,
  },
  button: {
    backgroundColor: '#E85D04', padding: 16, borderRadius: 12, alignItems: 'center', marginTop: 10,
  },
  buttonText: { color: '#FFF', fontSize: 16, fontWeight: '700' },
});
