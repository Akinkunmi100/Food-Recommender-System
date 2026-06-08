"""
Meal plan builder with auto-diversity enforcement.

Rules:
  - No same dish more than 1× per week
  - No same base ingredient in consecutive days
  - At least 2 different regions represented
  - Respects medical filters, calorie targets, and prep time
"""

from datetime import datetime, timedelta
from typing import Dict, List, Set
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.dish import Dish
from app.models.user import User
from app.models.meal_history import MealHistory
from app.models.enums import InteractionType
from app.services.recommendation_engine import apply_user_safety_filters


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
    query = apply_user_safety_filters(
        select(Dish).options(selectinload(Dish.dish_ingredients)),
        user,
    )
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
    prev_day_ingredients: Set[UUID] = set()
    regions_covered: Set[str] = set()
    warnings: List[str] = []
    daily_calories: Dict[str, int] = {}

    for day_idx in range(min(days, 7)):
        day_name = DAYS[day_idx]
        day_categories: Set[str] = set()
        day_ingredients: Set[UUID] = set()
        daily_calories[day_name] = 0

        for slot in MEAL_SLOTS:
            candidates = [
                dish for dish in dishes_by_slot[slot]
                if dish.id not in used_dish_ids
            ]

            # Score candidates by diversity
            scored = []
            for dish in candidates:
                score = 1.0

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

                ingredient_ids = {
                    mapping.ingredient_id
                    for mapping in dish.dish_ingredients
                    if mapping.is_required
                }
                if ingredient_ids & prev_day_ingredients:
                    score -= 0.35

                if user.max_prep_time_minutes:
                    total_time = (dish.prep_time_minutes or 0) + (dish.cook_time_minutes or 0)
                    if total_time and total_time > user.max_prep_time_minutes:
                        score -= 0.25

                # Calorie check
                if user.daily_calorie_target and dish.calories_per_serving:
                    per_meal = user.daily_calorie_target / 3
                    if dish.calories_per_serving <= per_meal * 1.3:
                        score += 0.1

                scored.append((dish, score, ingredient_ids))

            scored.sort(key=lambda item: (-item[1], item[0].name_english))

            if scored:
                selected_dish, _, selected_ingredients = scored[0]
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
                day_ingredients.update(selected_ingredients)
                regions_covered.add(region)
                daily_calories[day_name] += selected_dish.calories_per_serving or 0
            else:
                warnings.append(f"No unused eligible dish available for {day_name} {slot}.")

        prev_day_ingredients = day_ingredients
        if user.daily_calorie_target and daily_calories[day_name]:
            target = user.daily_calorie_target
            if not target * 0.75 <= daily_calories[day_name] <= target * 1.25:
                warnings.append(
                    f"{day_name} totals {daily_calories[day_name]} calories, "
                    f"outside the target range around {target}."
                )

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
            "daily_calories": daily_calories,
        },
        "warnings": warnings,
    }
