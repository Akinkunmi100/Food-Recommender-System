/**
 * API client for the NaijaFood AI backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

interface FetchOptions extends RequestInit {
  token?: string;
}

async function apiFetch<T>(endpoint: string, options: FetchOptions = {}): Promise<T> {
  const { token, ...fetchOptions } = options;

  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 15_000);
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${endpoint}`, {
      ...fetchOptions,
      headers,
      signal: options.signal || controller.signal,
    });
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError") {
      throw new Error("Request timed out");
    }
    throw error;
  } finally {
    window.clearTimeout(timeout);
  }

  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: "Request failed" }));
    throw new Error(error.detail || `API error: ${res.status}`);
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

// ─── Auth ───────────────────────────────────────────────

export async function register(email: string, password: string, fullName?: string) {
  return apiFetch<{ id: string; email: string }>("/users/register", {
    method: "POST",
    body: JSON.stringify({ email, password, full_name: fullName }),
  });
}

export async function login(email: string, password: string) {
  return apiFetch<{ access_token: string; refresh_token?: string; token_type: string }>("/users/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export async function getProfile(token: string) {
  return apiFetch<UserProfile>("/users/me", { token });
}

export async function completeOnboarding(token: string, data: OnboardingData) {
  return apiFetch<UserProfile>("/users/onboarding", {
    method: "POST",
    token,
    body: JSON.stringify(data),
  });
}

// ─── Dishes ─────────────────────────────────────────────

export async function getDishes(params?: DishFilters) {
  const query = params ? "?" + new URLSearchParams(params as Record<string, string>).toString() : "";
  return apiFetch<Dish[]>(`/dishes/${query}`);
}

export async function getTrendingDishes(limit = 10) {
  return apiFetch<Dish[]>(`/dishes/trending?limit=${limit}`);
}

export async function getDishDetail(id: string) {
  return apiFetch<DishDetail>(`/dishes/${id}`);
}

// ─── Recommendations ────────────────────────────────────

export async function getRecommendations(token: string, mealSlot?: string, limit = 5) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (mealSlot) params.set("meal_slot", mealSlot);
  return apiFetch<Recommendation[]>(`/recommendations/daily?${params}`, { token });
}

// ─── Kitchen ────────────────────────────────────────────

export async function matchKitchen(token: string, ingredients: string[]) {
  return apiFetch<Recommendation[]>("/kitchen/match", {
    method: "POST",
    token,
    body: JSON.stringify({ ingredients }),
  });
}

export async function getPantry(token: string) {
  return apiFetch<PantryItem[]>("/productivity/pantry", { token });
}

export async function addPantryItem(token: string, name: string) {
  return apiFetch<PantryItem>("/productivity/pantry", {
    method: "POST",
    token,
    body: JSON.stringify({ name }),
  });
}

export async function deletePantryItem(token: string, id: string) {
  return apiFetch<void>(`/productivity/pantry/${id}`, { method: "DELETE", token });
}

export interface PantryItem {
  id: string;
  name: string;
  quantity?: number;
  unit?: string;
  expires_at?: string;
  created_at: string;
  updated_at: string;
}

export async function buildShoppingList(token: string, dishIds: string[]) {
  return apiFetch<ShoppingList>("/productivity/shopping-list", {
    method: "POST",
    token,
    body: JSON.stringify({ dish_ids: dishIds, exclude_pantry: true }),
  });
}

export interface ShoppingList {
  items: {
    name: string;
    quantity_grams?: number;
    used_in: string[];
    required: boolean;
  }[];
  excluded_pantry_items: string[];
}

// ─── Variety Score ───────────────────────────────────────

export async function getVarietyScore(token: string) {
  return apiFetch<VarietyScoreData>("/users/me/variety-score", { token });
}

// ─── Meal History ───────────────────────────────────────

export async function logInteraction(token: string, data: MealInteraction) {
  return apiFetch<MealHistoryEntry>("/history/", {
    method: "POST",
    token,
    body: JSON.stringify(data),
  });
}

export async function getFavorites(token: string) {
  return apiFetch<Dish[]>("/productivity/favorites", { token });
}

export async function getNutritionSummary(token: string, days = 7) {
  return apiFetch<NutritionSummary>(`/productivity/nutrition-summary?days=${days}`, { token });
}

export interface NutritionSummary {
  period_days: number;
  meals_logged: number;
  totals: Record<string, number>;
  daily_average: Record<string, number>;
  daily_calorie_target?: number;
}

// ─── Types ──────────────────────────────────────────────

export interface UserProfile {
  id: string;
  email: string;
  full_name?: string;
  health_goal?: string;
  novelty_gradient: string;
  is_premium: boolean;
  is_admin: boolean;
  subscription_plan: string;
  subscription_status: string;
  created_at: string;
}

export interface OnboardingData {
  health_goal: string;
  dietary_restrictions: string[];
  preferred_regions: string[];
  medical_conditions: string[];
  novelty_gradient: string;
  daily_calorie_target?: number;
  spice_tolerance?: number;
}

export interface Dish {
  id: string;
  name_english: string;
  region: string;
  meal_timings: string[];
  cooking_methods: string[];
  base_category: string;
  difficulty: string;
  description?: string;
  image_url?: string;
  calories_per_serving?: number;
  protein_g?: number;
  carbs_g?: number;
  fat_g?: number;
  glycemic_index_estimate?: number;
  trend_status: string;
  trend_score: number;
  novelty_score?: number;
  is_verified: boolean;
  created_at: string;
}

export interface DishDetail extends Dish {
  name_yoruba?: string;
  name_igbo?: string;
  name_hausa?: string;
  prep_time_minutes?: number;
  cook_time_minutes?: number;
  serving_size_grams?: number;
  fiber_g?: number;
  sodium_mg?: number;
  allergen_flags: string[];
  instructions?: { step: number; text: string }[];
}

export interface DishFilters {
  region?: string;
  meal_timing?: string;
  category?: string;
  search?: string;
  limit?: string;
}

export interface Recommendation {
  dish: Dish;
  match_score?: number;
  match_percentage?: number;
  missing_ingredients?: string[];
  substitution_tips?: string[];
  is_new_to_user: boolean;
  anti_repetition_note?: string;
  trend_badge?: string;
}

export interface VarietyScoreData {
  current_score: number;
  rank_label: string;
  score_history: { date: string; score: number }[];
  last_calculated: string;
}

export interface MealInteraction {
  dish_id: string;
  interaction_type: "viewed" | "saved" | "cooked" | "rated" | "skipped";
  source?: string;
  meal_slot?: string;
  rating?: number;
}

export interface MealHistoryEntry extends MealInteraction {
  id: string;
  timestamp: string;
}

// ─── Meal Planner ───────────────────────────────────────

export async function getMealPlan(token: string, days = 7) {
  return apiFetch<MealPlanData>(`/meal-plan?days=${days}`, { token });
}

export async function saveMealPlan(token: string, name: string, plan: MealPlanData) {
  return apiFetch<SavedMealPlan>("/productivity/meal-plans", {
    method: "POST",
    token,
    body: JSON.stringify({ name, plan }),
  });
}

export interface SavedMealPlan {
  id: string;
  name: string;
  plan: MealPlanData;
  created_at: string;
  updated_at: string;
}

export interface MealPlanData {
  plan: MealPlanItem[];
  variety_metrics: {
    unique_dishes: number;
    unique_regions: number;
    unique_categories: number;
    new_discoveries: number;
    regions_covered: string[];
    total_meals: number;
  };
  warnings: string[];
  ai_summary?: string;
}

export interface MealPlanItem {
  day: string;
  slot: string;
  dish_id: string;
  dish_name: string;
  region: string;
  category: string;
  calories?: number;
  difficulty: string;
  is_new: boolean;
}

// ─── Diaspora ───────────────────────────────────────────

export async function getSubstitutions(ingredients: string[], country = "UK") {
  return apiFetch<SubstitutionResult>("/diaspora/substitutions", {
    method: "POST",
    body: JSON.stringify({ ingredients, country }),
  });
}

export async function getAfricanStores(country: string) {
  return apiFetch<{ country: string; stores: Store[] }>(`/diaspora/stores/${country}`);
}

export interface SubstitutionResult {
  substitutions: SubstitutionItem[];
  no_substitute_needed: string[];
  stores: Store[];
}

export interface SubstitutionItem {
  original: string;
  substitutes: string[];
  notes: string;
  available_countries: string[];
}

export interface Store {
  name: string;
  city: string;
  type: string;
  area?: string;
  url?: string;
}

// Equivalence Explorer

export async function getEquivalences(cuisine?: string) {
  const query = cuisine ? `?cuisine=${encodeURIComponent(cuisine)}` : "";
  return apiFetch<Equivalence[]>(`/equivalences/${query}`);
}

export interface Equivalence {
  id: string;
  nigerian_dish_id: string;
  nigerian_dish_name: string;
  international_dish_name: string;
  international_cuisine: string;
  similarity_basis: string;
  nutritional_comparison?: Record<string, unknown>;
  confidence: string;
}

// ─── Feedback ───────────────────────────────────────────

export async function submitFeedback(token: string, feedbackType: string, dishId?: string) {
  return apiFetch<FeedbackResponse>("/feedback", {
    method: "POST",
    token,
    body: JSON.stringify({ feedback_type: feedbackType, dish_id: dishId }),
  });
}

export interface FeedbackResponse {
  feedback_type: string;
  applied: boolean;
  new_gradient?: string;
  message: string;
}

// ─── Payments ───────────────────────────────────────────

export async function getPlans() {
  return apiFetch<Record<string, PlanDetails>>("/plans");
}

export async function subscribe(token: string, plan: string, country = "NG", callbackUrl = "") {
  return apiFetch<SubscriptionResult>("/subscribe", {
    method: "POST",
    token,
    body: JSON.stringify({ plan, country, callback_url: callbackUrl }),
  });
}

export interface PlanDetails {
  name: string;
  price_ngn: number;
  price_usd: number;
  features: string[];
}

export interface SubscriptionResult {
  authorization_url?: string;
  checkout_url?: string;
  reference?: string;
  session_id?: string;
  provider: string;
}

// ─── AI Features ────────────────────────────────────────

export async function generateRecipe(token: string, dishName: string, region: string, ingredients: string[]) {
  return apiFetch<RecipeData>("/ai/recipe", {
    method: "POST",
    token,
    body: JSON.stringify({ dish_name: dishName, region, ingredients }),
  });
}

export async function parseIngredients(token: string, text: string) {
  return apiFetch<ParsedIngredients>("/ai/parse-ingredients", {
    method: "POST",
    token,
    body: JSON.stringify({ text }),
  });
}

export interface RecipeData {
  prep_time?: number;
  cook_time?: number;
  steps: { step: number; instruction: string; tip?: string }[];
  chef_notes?: string;
}

export interface ParsedIngredients {
  ingredients: { original: string; canonical_name: string; category: string }[];
  unrecognized: string[];
}

// ─── Community ──────────────────────────────────────────

export async function submitRecipe(token: string, recipe: CommunityRecipe) {
  return apiFetch<{ submission_id: string; status: string; message: string }>("/community/submit", {
    method: "POST",
    token,
    body: JSON.stringify(recipe),
  });
}

export interface CommunityRecipe {
  name_english: string;
  region: string;
  meal_timings: string[];
  cooking_methods: string[];
  base_category: string;
  difficulty: string;
  description: string;
  ingredients: string[];
  instructions: string[];
}

// ─── Repetition Alerts ──────────────────────────────────

export async function getRepetitionAlerts(token: string) {
  return apiFetch<RepetitionAlert[]>("/variety/alerts", { token });
}

export async function getWeeklyReport(token: string) {
  return apiFetch<WeeklyReport>("/variety/weekly-report", { token });
}

export interface RepetitionAlert {
  type: string;
  count: number;
  message: string;
  dish_name?: string;
  category?: string;
  method?: string;
}

export interface WeeklyReport {
  week_ending: string;
  total_meals_logged: number;
  unique_dishes_tried: number;
  diversity_ratio: number;
  alerts: RepetitionAlert[];
  summary: string;
}
