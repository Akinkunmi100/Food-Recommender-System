"""Pydantic schemas for API request/response validation."""

from pydantic import BaseModel, EmailStr
from typing import Optional, List
from uuid import UUID
from datetime import datetime

from app.models.enums import (
    Region, MealTiming, DishCategory, CookingMethod, Difficulty,
    TrendStatus, IngredientCategory, HealthGoal, NoveltyGradient,
    InteractionType, InteractionSource, VarietyRank, EquivalenceConfidence
)


# ─── Dish Schemas ─────────────────────────────────────────

class DishBase(BaseModel):
    name_english: str
    region: Region
    meal_timings: List[str]
    cooking_methods: List[str]
    base_category: DishCategory
    difficulty: Difficulty = Difficulty.MEDIUM
    description: Optional[str] = None


class DishCreate(DishBase):
    name_yoruba: Optional[str] = None
    name_igbo: Optional[str] = None
    name_hausa: Optional[str] = None
    name_pidgin: Optional[str] = None
    prep_time_minutes: Optional[int] = None
    cook_time_minutes: Optional[int] = None
    serving_size_grams: Optional[int] = None
    calories_per_serving: Optional[int] = None
    protein_g: Optional[float] = None
    carbs_g: Optional[float] = None
    fat_g: Optional[float] = None
    fiber_g: Optional[float] = None
    glycemic_index_estimate: Optional[int] = None
    sodium_mg: Optional[float] = None
    allergen_flags: List[str] = []
    novelty_score: Optional[int] = 3
    flavor_profile: Optional[List[float]] = None  # [spicy, smoky, mild, fermented, sweet, umami]


class DishResponse(DishBase):
    id: UUID
    image_url: Optional[str] = None
    calories_per_serving: Optional[int] = None
    protein_g: Optional[float] = None
    carbs_g: Optional[float] = None
    fat_g: Optional[float] = None
    glycemic_index_estimate: Optional[int] = None
    trend_status: TrendStatus
    trend_score: float
    novelty_score: Optional[int] = None
    is_verified: bool
    created_at: datetime

    class Config:
        from_attributes = True


class DishDetail(DishResponse):
    """Extended dish response with full nutritional data and instructions."""
    name_yoruba: Optional[str] = None
    name_igbo: Optional[str] = None
    name_hausa: Optional[str] = None
    name_pidgin: Optional[str] = None
    prep_time_minutes: Optional[int] = None
    cook_time_minutes: Optional[int] = None
    serving_size_grams: Optional[int] = None
    fiber_g: Optional[float] = None
    iron_mg: Optional[float] = None
    folate_mcg: Optional[float] = None
    vitamin_a_mcg: Optional[float] = None
    sodium_mg: Optional[float] = None
    potassium_mg: Optional[float] = None
    allergen_flags: List[str] = []
    instructions: Optional[list] = None
    is_nutritionist_verified: bool = False


# ─── Ingredient Schemas ───────────────────────────────────

class IngredientResponse(BaseModel):
    id: UUID
    canonical_name: str
    synonyms: List[str]
    yoruba_name: Optional[str] = None
    igbo_name: Optional[str] = None
    hausa_name: Optional[str] = None
    category: IngredientCategory
    is_base_ingredient: bool

    class Config:
        from_attributes = True


class IngredientCreate(BaseModel):
    canonical_name: str
    synonyms: List[str] = []
    yoruba_name: Optional[str] = None
    igbo_name: Optional[str] = None
    hausa_name: Optional[str] = None
    category: IngredientCategory
    is_base_ingredient: bool = True


# ─── User Schemas ─────────────────────────────────────────

class UserCreate(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = None


class UserOnboarding(BaseModel):
    health_goal: HealthGoal
    dietary_restrictions: List[str] = []
    preferred_regions: List[str] = []
    medical_conditions: List[str] = []
    novelty_gradient: NoveltyGradient = NoveltyGradient.BALANCED
    daily_calorie_target: Optional[int] = 2000
    spice_tolerance: Optional[float] = 0.5


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: Optional[str] = None
    health_goal: Optional[HealthGoal] = None
    novelty_gradient: NoveltyGradient
    is_premium: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Meal History Schemas ─────────────────────────────────

class MealHistoryCreate(BaseModel):
    dish_id: UUID
    interaction_type: InteractionType
    source: Optional[InteractionSource] = None
    meal_slot: Optional[MealTiming] = None
    rating: Optional[int] = None


class MealHistoryResponse(BaseModel):
    id: UUID
    dish_id: UUID
    interaction_type: InteractionType
    source: Optional[InteractionSource] = None
    meal_slot: Optional[MealTiming] = None
    rating: Optional[int] = None
    timestamp: datetime

    class Config:
        from_attributes = True


# ─── Variety Score Schemas ────────────────────────────────

class VarietyScoreResponse(BaseModel):
    current_score: int
    rank_label: VarietyRank
    score_history: Optional[list] = []
    last_calculated: datetime

    class Config:
        from_attributes = True


# ─── Recommendation Schemas ──────────────────────────────

class KitchenIngredients(BaseModel):
    """Input for 'What's in My Kitchen' — list of ingredient names."""
    ingredients: List[str]


class RecommendationResponse(BaseModel):
    dish: DishResponse
    match_score: Optional[float] = None
    match_percentage: Optional[int] = None
    missing_ingredients: Optional[List[str]] = None
    substitution_tips: Optional[List[str]] = None
    is_new_to_user: bool = False
    anti_repetition_note: Optional[str] = None
    trend_badge: Optional[str] = None


# ─── Equivalence Schemas ─────────────────────────────────

class EquivalenceResponse(BaseModel):
    id: UUID
    nigerian_dish_id: UUID
    international_dish_name: str
    international_cuisine: str
    similarity_basis: str
    nutritional_comparison: Optional[dict] = None
    confidence: EquivalenceConfidence

    class Config:
        from_attributes = True


# ─── Auth Schemas ─────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[str] = None
