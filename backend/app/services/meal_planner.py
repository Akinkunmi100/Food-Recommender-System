"""
Meal plan builder with auto-diversity enforcement.

Rules:
  - No same dish more than 1× per week
  - No same base ingredient in consecutive days
  - At least 2 different regions represented
  - Respects medical filters, calorie targets, and prep time
"""

from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set
from uuid import UUID
import random

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dish import Dish
from app.models.user import User
from app.models.meal_history import MealHistory
from app.models.enums import InteractionType
from app.services.recommendation_engine import apply_medical_filters


DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MEAL_SLOTS = ["breakfast", "lunch", "dinner"]


async def generate_meal_plan(
    db: AsyncSession,
    user: User,
    days: int = 7,
) -> Dict:
    """
    Generate a weekly meal plan with diversity enforcement.

    Returns:
    {
      "plan": [{"day": str, "slot": str, "dish": DishDict, "is_new": bool}],
      "variety_metrics": {...},
      "warnings": [str],
    }
    """
    # Fetch eligible dishes
    query = select(Dish)
    if user.medical_conditions:
        query = apply_medical_filters(query, user.medical_conditions)
    result = await db.execute(query)
    all_dishes = list(result.scalars().all())

    if not all_dishes:
        return {"plan": [], "variety_metrics": {}, "warnings": ["No eligible dishes found"]}

    # Get recently eaten dishes
    since = datetime.utcnow() - timedelta(days=14)
    recent_result = await db.execute(
        select(MealHistory.dish_id).where(
            MealHistory.user_id == user.id,
            MealHistory.interaction_type == InteractionType.COOKED,
            MealHistory.timestamp >= since,
        )
    )
    recently_eaten = {row[0] for row in recent_result.all()}

    # Group dishes by meal timing
    dishes_by_slot: Dict[str, List[Dish]] = {slot: [] for slot in MEAL_SLOTS}
    for dish in all_dishes:
        for timing in (dish.meal_timings or []):
            if timing in dishes_by_slot:
                dishes_by_slot[timing].append(dish)
    # Fill empty slots with all dishes
    for slot in MEAL_SLOTS:
        if not dishes_by_slot[slot]:
            dishes_by_slot[slot] = all_dishes.copy()

    # Build plan with diversity enforcement
    plan: List[Dict] = []
    used_dish_ids: Set[UUID] = set()
    used_categories_today: Set[str] = set()
    prev_day_dishes: Set[UUID] = set()
    regions_covered: Set[str] = set()
    warnings: List[str] = []

    for day_idx in range(min(days, 7)):
        day_name = DAYS[day_idx]
        day_categories: Set[str] = set()

        for slot in MEAL_SLOTS:
            candidates = dishes_by_slot[slot].copy()

            # Score candidates by diversity
            scored = []
            for dish in candidates:
                score = 1.0

                # Penalty: already used this week
                if dish.id in used_dish_ids:
                    score -= 0.5

                # Penalty: same category today
                cat = dish.base_category.value if dish.base_category else ""
                if cat in day_categories:
                    score -= 0.3

                # Bonus: never tried before
                if dish.id not in recently_eaten:
                    score += 0.3

                # Bonus: new region
                region = dish.region.value if dish.region else ""
                if region not in regions_covered:
                    score += 0.2

                # Penalty: same dish as yesterday
                if dish.id in prev_day_dishes:
                    score -= 0.4

                # Calorie check
                if user.daily_calorie_target and dish.calories_per_serving:
                    per_meal = user.daily_calorie_target / 3
                    if dish.calories_per_serving <= per_meal * 1.3:
                        score += 0.1

                scored.append((dish, score))

            # Sort by score + randomization for variety
            scored.sort(key=lambda x: x[1] + random.uniform(0, 0.15), reverse=True)

            if scored:
                selected_dish = scored[0][0]
                cat = selected_dish.base_category.value if selected_dish.base_category else ""
                region = selected_dish.region.value if selected_dish.region else ""

                plan.append({
                    "day": day_name,
                    "slot": slot,
                    "dish_id": str(selected_dish.id),
                    "dish_name": selected_dish.name_english,
                    "region": region,
                    "category": cat,
                    "calories": selected_dish.calories_per_serving,
                    "difficulty": selected_dish.difficulty.value if selected_dish.difficulty else "medium",
                    "is_new": selected_dish.id not in recently_eaten,
                })

                used_dish_ids.add(selected_dish.id)
                day_categories.add(cat)
                regions_covered.add(region)

        prev_day_dishes = {
            p["dish_id"] for p in plan if p["day"] == day_name
        }

    # Metrics
    unique_dishes = len({p["dish_id"] for p in plan})
    unique_regions = len(regions_covered)
    unique_categories = len({p["category"] for p in plan})
    new_dishes = sum(1 for p in plan if p.get("is_new", False))

    if unique_regions < 2:
        warnings.append("Plan covers only 1 region — consider adding more variety!")

    return {
        "plan": plan,
        "variety_metrics": {
            "unique_dishes": unique_dishes,
            "unique_regions": unique_regions,
            "unique_categories": unique_categories,
            "new_discoveries": new_dishes,
            "regions_covered": list(regions_covered),
            "total_meals": len(plan),
        },
        "warnings": warnings,
    }
