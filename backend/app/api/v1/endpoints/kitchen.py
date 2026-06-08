"""Kitchen matching endpoints — 'What's in My Kitchen' feature."""

from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.dish import Dish
from app.models.ingredient import Ingredient, DishIngredient
from app.schemas.schemas import KitchenIngredients, RecommendationResponse, DishResponse

router = APIRouter()


@router.post("/match", response_model=List[RecommendationResponse])
async def match_kitchen_ingredients(
    kitchen: KitchenIngredients,
    current_user: User = Depends(get_current_user),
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

    # Find matching ingredient IDs by canonical name or synonyms
    matched_ingredient_ids = set()
    for ing_name in user_ingredients:
        result = await db.execute(
            select(Ingredient.id).where(
                func.lower(Ingredient.canonical_name) == ing_name
            )
        )
        row = result.first()
        if row:
            matched_ingredient_ids.add(row[0])
            continue

        # Try synonym match
        result = await db.execute(
            select(Ingredient.id).where(
                Ingredient.synonyms.any(ing_name)
            )
        )
        row = result.first()
        if row:
            matched_ingredient_ids.add(row[0])

    if not matched_ingredient_ids:
        return []

    # Find all dishes and their required ingredients
    dishes_result = await db.execute(
        select(Dish).limit(200)
    )
    all_dishes = dishes_result.scalars().all()

    scored = []
    for dish in all_dishes:
        # Get dish's required ingredients
        di_result = await db.execute(
            select(DishIngredient).where(
                DishIngredient.dish_id == dish.id,
                DishIngredient.is_required == True,
            )
        )
        dish_ingredients = di_result.scalars().all()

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
        missing_names = []
        for mid in missing_ids:
            ing_result = await db.execute(
                select(Ingredient.canonical_name).where(Ingredient.id == mid)
            )
            name = ing_result.scalar()
            if name:
                missing_names.append(name)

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
            is_new_to_user=False,
        ))

    scored.sort(key=lambda x: x.match_percentage or 0, reverse=True)
    return scored[:10]
