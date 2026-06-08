"""Kitchen matching endpoints — 'What's in My Kitchen' feature."""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.deps import get_current_premium_user
from app.models.user import User
from app.models.dish import Dish
from app.models.ingredient import Ingredient
from app.schemas.schemas import KitchenIngredients, RecommendationResponse, DishResponse
from app.models.meal_history import MealHistory
from app.models.enums import InteractionType
from app.services.recommendation_engine import apply_user_safety_filters

router = APIRouter()


@router.post("/match", response_model=List[RecommendationResponse])
async def match_kitchen_ingredients(
    kitchen: KitchenIngredients,
    current_user: User = Depends(get_current_premium_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Match user's available ingredients to dishes.

    Returns dishes ranked by ingredient match percentage,
    showing which ingredients are missing and substitution tips.
    """
    if not kitchen.ingredients:
        return []

    # Normalize input
    user_ingredients = {ing.strip().lower() for ing in kitchen.ingredients}

    ingredients_result = await db.execute(select(Ingredient))
    ingredients = ingredients_result.scalars().all()
    ingredient_names = {
        name.lower(): ingredient.id
        for ingredient in ingredients
        for name in [ingredient.canonical_name, *(ingredient.synonyms or [])]
    }
    ingredient_by_id = {ingredient.id: ingredient for ingredient in ingredients}
    matched_ingredient_ids = {
        ingredient_names[name]
        for name in user_ingredients
        if name in ingredient_names
    }

    if not matched_ingredient_ids:
        return []

    # Find all dishes and their required ingredients
    dish_query = apply_user_safety_filters(
        select(Dish).options(selectinload(Dish.dish_ingredients)),
        current_user,
    )
    dishes_result = await db.execute(dish_query)
    all_dishes = dishes_result.scalars().all()
    tried_result = await db.execute(
        select(MealHistory.dish_id).where(
            MealHistory.user_id == current_user.id,
            MealHistory.interaction_type.in_([
                InteractionType.COOKED,
                InteractionType.RATED,
            ]),
        ).distinct()
    )
    tried_ids = {row[0] for row in tried_result.all()}

    scored = []
    for dish in all_dishes:
        dish_ingredients = [
            mapping for mapping in dish.dish_ingredients
            if mapping.is_required
        ]

        if not dish_ingredients:
            continue

        # Calculate match percentage
        required_ids = {di.ingredient_id for di in dish_ingredients}
        matched = required_ids & matched_ingredient_ids
        match_pct = int((len(matched) / len(required_ids)) * 100) if required_ids else 0

        if match_pct < 30:
            continue

        # Find missing ingredients
        missing_ids = required_ids - matched_ingredient_ids
        missing_names = [
            ingredient_by_id[mid].canonical_name
            for mid in missing_ids
            if mid in ingredient_by_id
        ]

        # Get substitution tips for missing ingredients
        sub_tips = []
        for di in dish_ingredients:
            if di.ingredient_id in missing_ids and di.substitution_notes:
                sub_tips.append(di.substitution_notes)

        scored.append(RecommendationResponse(
            dish=DishResponse.model_validate(dish),
            match_percentage=match_pct,
            match_score=match_pct / 100.0,
            missing_ingredients=missing_names[:5],
            substitution_tips=sub_tips[:3],
            is_new_to_user=dish.id not in tried_ids,
        ))

    scored.sort(key=lambda x: x.match_percentage or 0, reverse=True)
    return scored[:10]
