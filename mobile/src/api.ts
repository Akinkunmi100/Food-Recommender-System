/**
 * API client for the NaijaFood AI mobile app.
 * Mirrors the web frontend client with React Native-compatible storage.
 */

import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const API_BASE = process.env.EXPO_PUBLIC_API_URL || Platform.select({
  android: "http://10.0.2.2:8000/api/v1",
  default: "http://localhost:8000/api/v1",
});
const ACCESS_TOKEN_KEY = "naijafood.access_token";
const REFRESH_TOKEN_KEY = "naijafood.refresh_token";

let authToken: string | null = null;
export async function hydrateToken() {
  authToken = await SecureStore.getItemAsync(ACCESS_TOKEN_KEY);
  return authToken;
}
export async function setToken(token: string, refreshToken?: string) {
  authToken = token;
  await SecureStore.setItemAsync(ACCESS_TOKEN_KEY, token);
  if (refreshToken) await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, refreshToken);
}
export async function removeToken() {
  authToken = null;
  await Promise.all([
    SecureStore.deleteItemAsync(ACCESS_TOKEN_KEY),
    SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY),
  ]);
}
export function getToken() { return authToken; }

async function apiFetch<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}),
  };

  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 15_000);
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
      signal: options.signal || controller.signal,
    });
  } catch (error) {
    if (error instanceof Error && error.name === "AbortError") {
      throw new Error("Request timed out");
    }
    throw error;
  } finally {
    clearTimeout(timeout);
  }

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || `API error: ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

// ─── Auth ───
export const login = (email: string, password: string) =>
  apiFetch<{ access_token: string; refresh_token?: string }>("/users/login", {
    method: "POST", body: JSON.stringify({ email, password }),
  });

export const register = (email: string, password: string, fullName?: string) =>
  apiFetch<{ id: string }>("/users/register", {
    method: "POST", body: JSON.stringify({ email, password, full_name: fullName }),
  });

export const getProfile = () => apiFetch<UserProfile>("/users/me");

export const completeOnboarding = (data: OnboardingData) =>
  apiFetch<UserProfile>("/users/onboarding", {
    method: "POST", body: JSON.stringify(data),
  });

// ─── Dishes ───
export const getTrendingDishes = (limit = 6) =>
  apiFetch<Dish[]>(`/dishes/trending?limit=${limit}`);

export const getDishes = (params?: Record<string, string>) => {
  const q = params ? "?" + new URLSearchParams(params).toString() : "";
  return apiFetch<Dish[]>(`/dishes/${q}`);
};

// ─── Recommendations ───
export const getRecommendations = (mealSlot?: string, limit = 5) => {
  const p = new URLSearchParams({ limit: String(limit) });
  if (mealSlot) p.set("meal_slot", mealSlot);
  return apiFetch<Recommendation[]>(`/recommendations/daily?${p}`);
};

// ─── Kitchen ───
export const matchKitchen = (ingredients: string[]) =>
  apiFetch<Recommendation[]>("/kitchen/match", {
    method: "POST", body: JSON.stringify({ ingredients }),
  });

// ─── Variety ───
export const getVarietyScore = () =>
  apiFetch<VarietyScoreData>("/users/me/variety-score");

export const getRepetitionAlerts = () =>
  apiFetch<RepetitionAlert[]>("/variety/alerts");

export const getWeeklyReport = () =>
  apiFetch<WeeklyReport>("/variety/weekly-report");

// ─── Meal History ───
export const logMeal = (dishId: string, type: string) =>
  apiFetch("/history/", {
    method: "POST",
    body: JSON.stringify({ dish_id: dishId, interaction_type: type }),
  });

// ─── Types ───
export interface UserProfile {
  id: string; email: string; full_name?: string;
  health_goal?: string; novelty_gradient: string;
  is_premium: boolean; created_at: string;
}

export interface OnboardingData {
  health_goal: string;
  dietary_restrictions: string[];
  preferred_regions: string[];
  medical_conditions: string[];
  allergens?: string[];
  novelty_gradient: string;
}

export interface Dish {
  id: string; name_english: string; region: string;
  meal_timings: string[]; base_category: string;
  difficulty: string; calories_per_serving?: number;
  protein_g?: number; carbs_g?: number; fat_g?: number;
  trend_status: string; trend_score: number;
  novelty_score?: number; description?: string;
}

export interface Recommendation {
  dish: Dish; match_score?: number; match_percentage?: number;
  missing_ingredients?: string[]; substitution_tips?: string[]; is_new_to_user: boolean;
  anti_repetition_note?: string; trend_badge?: string;
}

export interface VarietyScoreData {
  current_score: number; rank_label: string;
  score_history: { date: string; score: number }[];
}

export interface RepetitionAlert {
  type: string; count: number; message: string;
  dish_name?: string; category?: string; method?: string;
}

export interface WeeklyReport {
  total_meals_logged: number; unique_dishes_tried: number;
  diversity_ratio: number; alerts: RepetitionAlert[];
  summary: string;
}
