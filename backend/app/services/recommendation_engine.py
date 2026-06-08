"""
Content-based recommendation engine with medical filters and anti-repetition.

Implements Layers 1-3 and 6 of the 6-layer pipeline:
  Layer 1: Medical Filters (hard gate)
  Layer 2: Content-Based Scoring (user vector ↔ dish attributes)
  Layer 3: Anti-Repetition (down-rank recent, up-rank novel)
  Layer 6: Trend Weighting
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dish import Dish
from app.models.user import User
from app.models.meal_history import MealHistory, VarietyScore
from app.models.enums import (
    InteractionType, TrendStatus, NoveltyGradient, MedicalCondition
)


# ─── LAYER 1: MEDICAL FILTERS ──────────────────────────────

def apply_medical_filters(query, medical_conditions: List[str]):
    """Hard-gate filter — removes unsafe dishes for medical users."""
    for condition in medical_conditions:
        if condition == MedicalCondition.DIABETES.value or condition == "diabetes":
            query = query.where(Dish.glycemic_index_estimate <= 55)
        elif condition == MedicalCondition.HYPERTENSION.value or condition == "hypertension":
            query = query.where(Dish.sodium_mg <= 500)
        elif condition == MedicalCondition.HIGH_CHOLESTEROL.value or condition == "high_cholesterol":
            query = query.where(Dish.fat_g <= 15)
        elif condition == MedicalCondition.OBESITY.value or condition == "obesity":
            query = query.where(Dish.calories_per_serving <= 500)
    return query


def apply_user_safety_filters(query, user: User):
    """Exclude dishes that conflict with declared medical or allergen needs."""
    query = apply_medical_filters(query, user.medical_conditions or [])
    excluded_allergens = {item.lower() for item in (user.allergens or [])}
    restriction_allergens = {
        "gluten_free": "gluten",
        "dairy_free": "dairy",
        "nut_free": "nuts",
        "egg_free": "eggs",
        "soy_free": "soy",
        "shellfish_free": "shellfish",
    }
    for restriction in user.dietary_restrictions or []:
        allergen = restriction_allergens.get(restriction.lower())
        if allergen:
            excluded_allergens.add(allergen)
    if excluded_allergens:
        query = query.where(
            ~Dish.allergen_flags.overlap(sorted(excluded_allergens))
        )
    return query


# ─── LAYER 2: CONTENT-BASED SCORING ────────────────────────

def compute_content_score(dish: Dish, user: User) -> float:
    """Score based on how well the dish matches user preferences."""
    score = 0.0

    # Region match (0.0 or 0.25)
    if user.preferred_regions:
        if dish.region.value in user.preferred_regions:
            score += 0.25

    # Calorie appropriateness (0.0 to 0.2)
    if user.daily_calorie_target and dish.calories_per_serving:
        per_meal = user.daily_calorie_target / 3
        cal_ratio = dish.calories_per_serving / per_meal if per_meal > 0 else 1.0
        if 0.6 <= cal_ratio <= 1.2:
            score += 0.2
        elif 0.4 <= cal_ratio <= 1.5:
            score += 0.1

    # Spice tolerance match (0.0 to 0.15)
    if user.spice_tolerance is not None and dish.flavor_profile is not None:
        dish_spice = dish.flavor_profile[0]  # First dim = spicy
        spice_diff = abs(dish_spice - user.spice_tolerance)
        if spice_diff <= 0.2:
            score += 0.15
        elif spice_diff <= 0.4:
            score += 0.08

    # Difficulty appropriateness (0.0 to 0.1)
    if user.cooking_skill:
        skill_map = {"beginner": 0, "intermediate": 1, "advanced": 2}
        diff_map = {"easy": 0, "medium": 1, "advanced": 2}
        user_level = skill_map.get(user.cooking_skill, 1)
        dish_level = diff_map.get(dish.difficulty.value, 1)
        if dish_level <= user_level:
            score += 0.1

    # Prep time match (0.0 to 0.1)
    if user.max_prep_time_minutes and dish.prep_time_minutes:
        total_time = (dish.prep_time_minutes or 0) + (dish.cook_time_minutes or 0)
        if total_time <= user.max_prep_time_minutes:
            score += 0.1

    # Base score for having nutritional data (0.1)
    if dish.calories_per_serving and dish.protein_g:
        score += 0.1

    health_goal = user.health_goal.value if user.health_goal else None
    if health_goal == "gain_muscle" and (dish.protein_g or 0) >= 20:
        score += 0.1
    elif health_goal == "lose_weight" and (dish.fiber_g or 0) >= 5:
        score += 0.1
    elif health_goal == "eat_healthier" and dish.is_nutritionist_verified:
        score += 0.1

    return min(score, 1.0)


# ─── LAYER 3: ANTI-REPETITION ──────────────────────────────

async def get_recent_dish_ids(
    db: AsyncSession, user_id: UUID, days: int = 7
) -> Set[UUID]:
    """Get dish IDs the user has interacted with recently."""
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(MealHistory.dish_id).where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type.in_([
                InteractionType.COOKED,
                InteractionType.SAVED,
                InteractionType.RATED,
            ]),
            MealHistory.timestamp >= since,
        )
    )
    return {row[0] for row in result.all()}


async def get_dish_frequency(
    db: AsyncSession, user_id: UUID, dish_id: UUID, days: int = 7
) -> int:
    """Count how many times user interacted with a specific dish recently."""
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(func.count()).where(
            MealHistory.user_id == user_id,
            MealHistory.dish_id == dish_id,
            MealHistory.timestamp >= since,
        )
    )
    return result.scalar() or 0


async def get_recent_dish_frequencies(
    db: AsyncSession, user_id: UUID, days: int = 7
) -> Dict[UUID, int]:
    """Fetch recent interaction frequencies in one query."""
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(MealHistory.dish_id, func.count(MealHistory.id))
        .where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type.in_([
                InteractionType.COOKED,
                InteractionType.RATED,
            ]),
            MealHistory.timestamp >= since,
        )
        .group_by(MealHistory.dish_id)
    )
    return {dish_id: count for dish_id, count in result.all()}


async def get_all_tried_dish_ids(db: AsyncSession, user_id: UUID) -> Set[UUID]:
    """Get all dish IDs user has ever interacted with (for novelty detection)."""
    result = await db.execute(
        select(MealHistory.dish_id).where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type.in_([
                InteractionType.COOKED, InteractionType.RATED
            ]),
        ).distinct()
    )
    return {row[0] for row in result.all()}


def compute_anti_repetition_score(
    dish: Dish,
    recently_eaten_ids: Set[UUID],
    all_tried_ids: Set[UUID],
    novelty_gradient: NoveltyGradient,
    variety_score_value: int = 50,
    recent_frequency: int = 0,
) -> float:
    """
    Anti-repetition scoring:
    - Penalty for recently eaten dishes (proportional to recency)
    - Bonus for never-tried dishes
    - Scaled by user's novelty gradient and variety score
    """
    score = 0.0

    # Recently eaten penalty
    if dish.id in recently_eaten_ids:
        score -= min(0.45, 0.15 + recent_frequency * 0.10)

    # Never-tried bonus
    if dish.id not in all_tried_ids:
        novelty_multiplier = {
            NoveltyGradient.CONSERVATIVE: 0.8,
            NoveltyGradient.BALANCED: 1.0,
            NoveltyGradient.ADVENTUROUS: 1.3,
        }.get(novelty_gradient, 1.0)

        base_novelty_bonus = 0.15
        # If variety score is low, be more aggressive about novelty
        if variety_score_value < 40:
            base_novelty_bonus = 0.25
        elif variety_score_value > 70:
            base_novelty_bonus = 0.10

        score += base_novelty_bonus * novelty_multiplier

    # Novelty score of the dish itself (higher = more adventurous)
    if dish.novelty_score and dish.novelty_score >= 4:
        adventurous_boost = {
            NoveltyGradient.CONSERVATIVE: 0.0,
            NoveltyGradient.BALANCED: 0.05,
            NoveltyGradient.ADVENTUROUS: 0.12,
        }.get(novelty_gradient, 0.05)
        score += adventurous_boost

    return score


# ─── LAYER 6: TREND WEIGHTING ──────────────────────────────

def compute_trend_score(dish: Dish) -> float:
    """Trend bonus based on current trend status and score."""
    base = dish.trend_score * 0.15  # 0.0 to 0.15

    # Extra boost for viral/rising
    if dish.trend_status == TrendStatus.VIRAL:
        base += 0.05
    elif dish.trend_status == TrendStatus.RISING:
        base += 0.03

    return base


# ─── COMBINED PIPELINE ──────────────────────────────────────

def determine_trend_badge(dish: Dish, is_new_to_user: bool) -> Optional[str]:
    """Generate the appropriate trend/novelty badge."""
    badges = []
    if dish.trend_status == TrendStatus.VIRAL:
        badges.append("🔥 Viral")
    elif dish.trend_status == TrendStatus.RISING:
        badges.append("📈 Rising")
    elif dish.trend_status == TrendStatus.SEASONAL:
        badges.append("🎉 Seasonal")

    if is_new_to_user:
        badges.append("✨ New to You")

    return " · ".join(badges) if badges else None


def generate_anti_rep_note(
    dish: Dish, is_new_to_user: bool, recently_eaten: bool
) -> Optional[str]:
    """Generate contextual anti-repetition message."""
    if is_new_to_user and dish.novelty_score and dish.novelty_score >= 3:
        region_names = {
            "yoruba": "Yoruba", "igbo": "Igbo", "hausa_fulani": "Northern",
            "efik_delta": "South-South", "middle_belt": "Middle Belt",
            "diaspora_adapted": "fusion"
        }
        region = region_names.get(dish.region.value, "Nigerian")
        return f"✨ You've never tried this {region} dish — it's a great way to explore!"

    if is_new_to_user:
        return "✨ New to you! Give it a try."

    return None


async def get_recommendations(
    db: AsyncSession,
    user: User,
    meal_slot: Optional[str] = None,
    limit: int = 5,
) -> list:
    """
    Main recommendation pipeline — returns scored and ranked dishes.

    Full 6-layer pipeline:
    1. Medical filters (hard gate)
    2. Content-based scoring (45% or 50% without CF)
    3. Anti-repetition scoring (30% or 35% without CF)
    5. Collaborative filtering (10% when available)
    6. Trend weighting (15% or 20% without CF)
    Final: Combine scores, rank, return top N
    """
    from app.schemas.schemas import DishResponse, RecommendationResponse
    from app.services.collaborative_filtering import get_cf_scores

    # --- Layer 1: Build filtered query ---
    query = apply_user_safety_filters(select(Dish), user)

    if meal_slot:
        query = query.where(Dish.meal_timings.any(meal_slot))

    result = await db.execute(query)
    candidates = result.scalars().all()

    if not candidates:
        return []

    # --- Fetch anti-repetition context ---
    recently_eaten_ids = await get_recent_dish_ids(db, user.id)
    recent_frequencies = await get_recent_dish_frequencies(db, user.id)
    all_tried_ids = await get_all_tried_dish_ids(db, user.id)

    # Get current variety score
    vs_result = await db.execute(
        select(VarietyScore).where(VarietyScore.user_id == user.id)
    )
    variety = vs_result.scalar_one_or_none()
    variety_value = variety.current_score if variety else 50

    # --- Layer 5: Collaborative filtering (may return empty on cold start) ---
    candidate_ids = [d.id for d in candidates]
    cf_scores = await get_cf_scores(db, user.id, candidate_ids, all_tried_ids)
    has_cf = len(cf_scores) > 0

    # Weights adjust based on whether CF data is available
    if has_cf:
        w_content, w_anti_rep, w_cf, w_trend = 0.40, 0.30, 0.10, 0.20
    else:
        w_content, w_anti_rep, w_cf, w_trend = 0.45, 0.30, 0.0, 0.25

    # --- Score each candidate ---
    scored = []
    effective_gradient = user.novelty_gradient
    if user.adventure_mode_until and user.adventure_mode_until > datetime.utcnow():
        effective_gradient = NoveltyGradient.ADVENTUROUS
    for dish in candidates:
        content = compute_content_score(dish, user)
        anti_rep = compute_anti_repetition_score(
            dish, recently_eaten_ids, all_tried_ids,
            effective_gradient, variety_value,
            recent_frequencies.get(dish.id, 0),
        )
        trend = compute_trend_score(dish)
        cf = cf_scores.get(dish.id, 0.0)

        # Weighted final score
        final = max(0.0, min(1.0, (
            content * w_content +
            anti_rep * w_anti_rep +
            cf * w_cf +
            trend * w_trend
        )))

        is_new = dish.id not in all_tried_ids
        recently_eaten = dish.id in recently_eaten_ids

        scored.append(RecommendationResponse(
            dish=DishResponse.model_validate(dish),
            match_score=round(final, 4),
            is_new_to_user=is_new,
            trend_badge=determine_trend_badge(dish, is_new),
            anti_repetition_note=generate_anti_rep_note(
                dish, is_new, recently_eaten
            ),
        ))

    # --- Rank and return ---
    scored.sort(key=lambda x: x.match_score or 0, reverse=True)
    return scored[:limit]
