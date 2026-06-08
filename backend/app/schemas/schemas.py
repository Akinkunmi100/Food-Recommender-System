"""Pydantic schemas for API request/response validation."""

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from typing import Any, Optional, List
from uuid import UUID
from datetime import datetime

from app.models.enums import (
    Region, MealTiming, DishCategory, Difficulty,
    TrendStatus, IngredientCategory, HealthGoal, NoveltyGradient,
    InteractionType, InteractionSource, VarietyRank, EquivalenceConfidence
)


# ─── Dish Schemas ─────────────────────────────────────────

class DishBase(BaseModel):
    name_english: str = Field(min_length=2, max_length=255)
    region: Region
    meal_timings: List[str] = Field(min_length=1)
    cooking_methods: List[str] = Field(default_factory=list)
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
    allergen_flags: List[str] = Field(default_factory=list)
    novelty_score: Optional[int] = Field(default=3, ge=1, le=5)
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
    allergen_flags: List[str] = Field(default_factory=list)
    instructions: Optional[list] = None
    is_nutritionist_verified: bool = False


# ─── Ingredient Schemas ───────────────────────────────────

class IngredientResponse(BaseModel):
    id: UUID
    canonical_name: str
    synonyms: List[str] = Field(default_factory=list)
    yoruba_name: Optional[str] = None
    igbo_name: Optional[str] = None
    hausa_name: Optional[str] = None
    category: IngredientCategory
    is_base_ingredient: bool

    class Config:
        from_attributes = True


class IngredientCreate(BaseModel):
    canonical_name: str = Field(min_length=2, max_length=255)
    synonyms: List[str] = Field(default_factory=list)
    yoruba_name: Optional[str] = None
    igbo_name: Optional[str] = None
    hausa_name: Optional[str] = None
    category: IngredientCategory
    is_base_ingredient: bool = True


# ─── User Schemas ─────────────────────────────────────────

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    full_name: Optional[str] = None

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, password: str) -> str:
        if len(password.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return password


class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(min_length=20)


class PasswordResetRequest(BaseModel):
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    token: str = Field(min_length=20)
    new_password: str = Field(min_length=8, max_length=72)


class PasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=72)
    new_password: str = Field(min_length=8, max_length=72)


class AccountDeleteRequest(BaseModel):
    password: str = Field(min_length=1, max_length=72)


class UserOnboarding(BaseModel):
    health_goal: HealthGoal
    dietary_restrictions: List[str] = Field(default_factory=list)
    preferred_regions: List[str] = Field(default_factory=list)
    medical_conditions: List[str] = Field(default_factory=list)
    allergens: List[str] = Field(default_factory=list)
    novelty_gradient: NoveltyGradient = NoveltyGradient.BALANCED
    daily_calorie_target: Optional[int] = Field(default=2000, ge=800, le=6000)
    spice_tolerance: Optional[float] = Field(default=0.5, ge=0, le=1)


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, max_length=255)
    phone_number: Optional[str] = Field(default=None, max_length=20)
    whatsapp_number: Optional[str] = Field(default=None, max_length=20)
    dietary_restrictions: Optional[List[str]] = None
    preferred_regions: Optional[List[str]] = None
    medical_conditions: Optional[List[str]] = None
    allergens: Optional[List[str]] = None
    novelty_gradient: Optional[NoveltyGradient] = None
    daily_calorie_target: Optional[int] = Field(default=None, ge=800, le=6000)
    spice_tolerance: Optional[float] = Field(default=None, ge=0, le=1)
    cooking_skill: Optional[str] = Field(default=None, pattern="^(beginner|intermediate|advanced)$")
    max_prep_time_minutes: Optional[int] = Field(default=None, ge=5, le=1440)
    language_preference: Optional[str] = Field(default=None, pattern="^(en|pcm)$")


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: Optional[str] = None
    health_goal: Optional[HealthGoal] = None
    novelty_gradient: NoveltyGradient
    is_premium: bool
    is_admin: bool
    subscription_plan: str
    subscription_status: str
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Meal History Schemas ─────────────────────────────────

class MealHistoryCreate(BaseModel):
    dish_id: UUID
    interaction_type: InteractionType
    source: Optional[InteractionSource] = None
    meal_slot: Optional[MealTiming] = None
    rating: Optional[int] = Field(default=None, ge=1, le=5)

    @model_validator(mode="after")
    def validate_rating(self):
        if self.interaction_type == InteractionType.RATED and self.rating is None:
            raise ValueError("rating is required for rated interactions")
        if self.interaction_type != InteractionType.RATED and self.rating is not None:
            raise ValueError("rating is only valid for rated interactions")
        return self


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
    score_history: Optional[list] = Field(default_factory=list)
    last_calculated: datetime

    class Config:
        from_attributes = True


# ─── Recommendation Schemas ──────────────────────────────

class KitchenIngredients(BaseModel):
    """Input for 'What's in My Kitchen' — list of ingredient names."""
    ingredients: List[str] = Field(min_length=1, max_length=100)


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


class EquivalenceExplorerResponse(EquivalenceResponse):
    nigerian_dish_name: str


# Productivity Schemas

class PantryItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    ingredient_id: Optional[UUID] = None
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = Field(default=None, max_length=30)
    expires_at: Optional[datetime] = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.lower().split())


class PantryItemUpdate(BaseModel):
    quantity: Optional[float] = Field(default=None, ge=0)
    unit: Optional[str] = Field(default=None, max_length=30)
    expires_at: Optional[datetime] = None


class PantryItemResponse(PantryItemCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ShoppingListRequest(BaseModel):
    dish_ids: List[UUID] = Field(min_length=1, max_length=50)
    servings: float = Field(default=1, gt=0, le=50)
    exclude_pantry: bool = True


class SavedMealPlanCreate(BaseModel):
    name: str = Field(default="My meal plan", min_length=1, max_length=255)
    plan: dict[str, Any]


class SavedMealPlanUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    plan: Optional[dict[str, Any]] = None


class SavedMealPlanResponse(SavedMealPlanCreate):
    id: UUID
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class GenerateAndSavePlanRequest(BaseModel):
    name: str = Field(default="Weekly meal plan", min_length=1, max_length=255)
    days: int = Field(default=7, ge=1, le=7)


# ─── Auth Schemas ─────────────────────────────────────────

class Token(BaseModel):
    access_token: str
    refresh_token: Optional[str] = None
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[str] = None
