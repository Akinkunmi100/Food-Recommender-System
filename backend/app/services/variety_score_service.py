"""
Variety Score calculation service.

Computes a 0-100 score measuring dietary diversity based on:
- Unique dishes tried (30%)
- Regional diversity (25%)
- Ingredient variety via flavor profiles (20%)
- Cooking method diversity (15%)
- Nutritional balance (10%)
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dish import Dish
from app.models.meal_history import MealHistory, VarietyScore
from app.models.enums import InteractionType, VarietyRank


# Rank thresholds
RANK_THRESHOLDS = [
    (0, 20, VarietyRank.CREATURE_OF_HABIT),
    (21, 40, VarietyRank.STEADY_EATER),
    (41, 60, VarietyRank.CURIOUS_COOK),
    (61, 80, VarietyRank.FOOD_EXPLORER),
    (81, 100, VarietyRank.CULINARY_ADVENTURER),
]


def get_rank_for_score(score: int) -> VarietyRank:
    """Map score (0-100) to a rank label."""
    for low, high, rank in RANK_THRESHOLDS:
        if low <= score <= high:
            return rank
    return VarietyRank.CURIOUS_COOK


async def calculate_variety_score(
    db: Optional[AsyncSession] = None,
    user_id: UUID | str | None = None,
    window_days: int = 30,
    history: Optional[List[Dict]] = None,
) -> Dict | int:
    """
    Calculate the Variety Score for a user based on their meal history.

    Returns dict with score, breakdown, and rank.
    """
    if history is not None:
        return _calculate_history_variety_score(history)
    if db is None or user_id is None:
        raise ValueError("db and user_id are required when history is not provided")

    since = datetime.utcnow() - timedelta(days=window_days)

    # Get all cooked/rated dishes in the window with dish data
    result = await db.execute(
        select(MealHistory, Dish).join(
            Dish, MealHistory.dish_id == Dish.id
        ).where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type.in_([
                InteractionType.COOKED, InteractionType.RATED
            ]),
            MealHistory.timestamp >= since,
        )
    )
    rows = result.all()

    if not rows:
        return {"score": 50, "rank": VarietyRank.CURIOUS_COOK, "breakdown": {}}

    # Extract dish data
    dishes = [row[1] for row in rows]
    unique_dishes = {d.id for d in dishes}
    total_interactions = len(dishes)

    # --- Dimension 1: Unique Dishes (30%) ---
    # Score: unique_count / total * 100, capped at 100
    dish_ratio = len(unique_dishes) / max(total_interactions, 1)
    dish_score = min(dish_ratio * 100, 100)

    # --- Dimension 2: Regional Diversity (25%) ---
    # Score: regions_tried / 6 * 100
    regions = {d.region.value for d in dishes}
    total_regions = 6  # yoruba, igbo, hausa, efik, middle_belt, diaspora
    region_score = (len(regions) / total_regions) * 100

    # --- Dimension 3: Flavor Profile Diversity (20%) ---
    # Calculate variance across flavor vectors
    flavor_vecs = [d.flavor_profile for d in dishes if d.flavor_profile is not None]
    if flavor_vecs and len(flavor_vecs) >= 2:
        # Average standard deviation across dimensions
        import numpy as np
        arr = np.array(flavor_vecs)
        std_per_dim = np.std(arr, axis=0)
        avg_std = float(np.mean(std_per_dim))
        # Normalize: 0.3+ std = 100, 0.0 = 0
        flavor_score = min(avg_std / 0.3 * 100, 100)
    else:
        flavor_score = 30  # Default for insufficient data

    # --- Dimension 4: Cooking Method Diversity (15%) ---
    methods = set()
    for d in dishes:
        if d.cooking_methods:
            methods.update(d.cooking_methods)
    total_methods = 7  # boiled, fried, grilled, steamed, etc.
    method_score = (len(methods) / total_methods) * 100

    # --- Dimension 5: Nutritional Balance (10%) ---
    # Check macro spread: ideal is 50/25/25 carb/protein/fat ratio
    avg_carb = sum(d.carbs_g or 0 for d in dishes) / len(dishes)
    avg_protein = sum(d.protein_g or 0 for d in dishes) / len(dishes)
    avg_fat = sum(d.fat_g or 0 for d in dishes) / len(dishes)
    total = avg_carb + avg_protein + avg_fat
    if total > 0:
        carb_pct = avg_carb / total
        protein_pct = avg_protein / total
        fat_pct = avg_fat / total
        # Distance from ideal (0.5/0.25/0.25)
        balance_error = (
            abs(carb_pct - 0.5) + abs(protein_pct - 0.25) + abs(fat_pct - 0.25)
        )
        nutrition_score = max(0, (1 - balance_error) * 100)
    else:
        nutrition_score = 50

    # --- Weighted Total ---
    total_score = int(
        dish_score * 0.30 +
        region_score * 0.25 +
        flavor_score * 0.20 +
        method_score * 0.15 +
        nutrition_score * 0.10
    )
    total_score = max(0, min(100, total_score))

    rank = get_rank_for_score(total_score)

    breakdown = {
        "dish_diversity": round(dish_score, 1),
        "regional_diversity": round(region_score, 1),
        "flavor_diversity": round(flavor_score, 1),
        "method_diversity": round(method_score, 1),
        "nutritional_balance": round(nutrition_score, 1),
        "unique_dishes": len(unique_dishes),
        "total_interactions": total_interactions,
        "regions_covered": list(regions),
    }

    return {"score": total_score, "rank": rank, "breakdown": breakdown}


def _calculate_history_variety_score(history: List[Dict]) -> int:
    """Calculate a lightweight score for imported or preview meal history."""
    if not history:
        return 50

    total = len(history)
    dish_score = len({item.get("dish_name") for item in history if item.get("dish_name")}) / total
    region_score = len({item.get("region") for item in history if item.get("region")}) / min(total, 6)
    category_score = len({item.get("category") for item in history if item.get("category")}) / min(total, 5)

    score = int((dish_score * 0.5 + region_score * 0.3 + category_score * 0.2) * 100)
    return max(0, min(100, score))


async def update_user_variety_score(
    db: AsyncSession, user_id: UUID
) -> VarietyScore:
    """Recalculate and persist a user's variety score."""
    result = await calculate_variety_score(db=db, user_id=user_id)

    vs_query = await db.execute(
        select(VarietyScore).where(VarietyScore.user_id == user_id)
    )
    variety = vs_query.scalar_one_or_none()

    if not variety:
        variety = VarietyScore(user_id=user_id)
        db.add(variety)

    variety.current_score = result["score"]
    variety.rank_label = result["rank"]
    variety.last_calculated = datetime.utcnow()

    # Append to history (keep last 30 entries)
    history = variety.score_history or []
    history.append({
        "date": datetime.utcnow().isoformat(),
        "score": result["score"],
        "breakdown": result["breakdown"],
    })
    variety.score_history = history[-30:]

    await db.flush()
    return variety
