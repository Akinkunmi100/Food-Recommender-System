"""Pantry, saved plan, shopping list, favorites, and nutrition endpoints."""

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.deps import get_current_premium_user, get_current_user
from app.models.dish import Dish
from app.models.enums import InteractionType
from app.models.ingredient import DishIngredient, Ingredient
from app.models.meal_history import MealHistory
from app.models.productivity import PantryItem, SavedMealPlan
from app.models.user import User
from app.schemas.schemas import (
    DishResponse,
    GenerateAndSavePlanRequest,
    PantryItemCreate,
    PantryItemResponse,
    PantryItemUpdate,
    SavedMealPlanCreate,
    SavedMealPlanResponse,
    SavedMealPlanUpdate,
    ShoppingListRequest,
)
from app.services.meal_planner import generate_meal_plan

router = APIRouter()


@router.get("/pantry", response_model=list[PantryItemResponse])
async def list_pantry(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PantryItem)
        .where(PantryItem.user_id == current_user.id)
        .order_by(PantryItem.expires_at.asc().nullslast(), PantryItem.name)
    )
    return result.scalars().all()


@router.post("/pantry", response_model=PantryItemResponse, status_code=201)
async def add_pantry_item(
    item: PantryItemCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if item.ingredient_id and not await db.scalar(
        select(Ingredient.id).where(Ingredient.id == item.ingredient_id)
    ):
        raise HTTPException(status_code=404, detail="Ingredient not found")
    existing = await db.scalar(
        select(PantryItem).where(
            PantryItem.user_id == current_user.id,
            PantryItem.name == item.name,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Pantry item already exists")

    pantry_item = PantryItem(user_id=current_user.id, **item.model_dump())
    db.add(pantry_item)
    await db.flush()
    await db.refresh(pantry_item)
    return pantry_item


@router.patch("/pantry/{item_id}", response_model=PantryItemResponse)
async def update_pantry_item(
    item_id: UUID,
    item: PantryItemUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    pantry_item = await db.scalar(
        select(PantryItem).where(
            PantryItem.id == item_id,
            PantryItem.user_id == current_user.id,
        )
    )
    if not pantry_item:
        raise HTTPException(status_code=404, detail="Pantry item not found")
    for field, value in item.model_dump(exclude_unset=True).items():
        setattr(pantry_item, field, value)
    await db.flush()
    await db.refresh(pantry_item)
    return pantry_item


@router.delete("/pantry/{item_id}", status_code=204)
async def delete_pantry_item(
    item_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        delete(PantryItem).where(
            PantryItem.id == item_id,
            PantryItem.user_id == current_user.id,
        )
    )
    if not result.rowcount:
        raise HTTPException(status_code=404, detail="Pantry item not found")


@router.post("/shopping-list")
async def build_shopping_list(
    request: ShoppingListRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Dish)
        .where(Dish.id.in_(request.dish_ids))
        .options(
            selectinload(Dish.dish_ingredients).selectinload(
                DishIngredient.ingredient
            )
        )
    )
    dishes = list(result.scalars().all())
    if len(dishes) != len(set(request.dish_ids)):
        raise HTTPException(status_code=404, detail="One or more dishes were not found")

    pantry_names: set[str] = set()
    if request.exclude_pantry:
        pantry_names = set(
            await db.scalars(
                select(PantryItem.name).where(PantryItem.user_id == current_user.id)
            )
        )

    combined: dict[str, dict[str, Any]] = defaultdict(
        lambda: {"quantity_grams": 0.0, "used_in": set(), "required": False}
    )
    for dish in dishes:
        for mapping in dish.dish_ingredients:
            name = mapping.ingredient.canonical_name.lower()
            if name in pantry_names:
                continue
            entry = combined[name]
            entry["quantity_grams"] += (mapping.quantity_grams or 0) * request.servings
            entry["used_in"].add(dish.name_english)
            entry["required"] = entry["required"] or bool(mapping.is_required)

    return {
        "items": [
            {
                "name": name,
                "quantity_grams": round(data["quantity_grams"], 1) or None,
                "used_in": sorted(data["used_in"]),
                "required": data["required"],
            }
            for name, data in sorted(combined.items())
        ],
        "excluded_pantry_items": sorted(pantry_names) if request.exclude_pantry else [],
    }


@router.get("/meal-plans", response_model=list[SavedMealPlanResponse])
async def list_saved_meal_plans(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(SavedMealPlan)
        .where(SavedMealPlan.user_id == current_user.id)
        .order_by(SavedMealPlan.created_at.desc())
    )
    return result.scalars().all()


@router.post("/meal-plans", response_model=SavedMealPlanResponse, status_code=201)
async def save_meal_plan(
    request: SavedMealPlanCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    saved = SavedMealPlan(user_id=current_user.id, **request.model_dump())
    db.add(saved)
    await db.flush()
    await db.refresh(saved)
    return saved


@router.patch("/meal-plans/{plan_id}", response_model=SavedMealPlanResponse)
async def update_saved_meal_plan(
    plan_id: UUID,
    request: SavedMealPlanUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    saved = await db.scalar(
        select(SavedMealPlan).where(
            SavedMealPlan.id == plan_id,
            SavedMealPlan.user_id == current_user.id,
        )
    )
    if not saved:
        raise HTTPException(status_code=404, detail="Saved meal plan not found")
    for field, value in request.model_dump(exclude_unset=True).items():
        setattr(saved, field, value)
    await db.flush()
    await db.refresh(saved)
    return saved


@router.post(
    "/meal-plans/generate",
    response_model=SavedMealPlanResponse,
    status_code=201,
)
async def generate_and_save_meal_plan(
    request: GenerateAndSavePlanRequest,
    current_user: User = Depends(get_current_premium_user),
    db: AsyncSession = Depends(get_db),
):
    plan = await generate_meal_plan(db, current_user, days=request.days)
    saved = SavedMealPlan(user_id=current_user.id, name=request.name, plan=plan)
    db.add(saved)
    await db.flush()
    await db.refresh(saved)
    return saved


@router.delete("/meal-plans/{plan_id}", status_code=204)
async def delete_saved_meal_plan(
    plan_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        delete(SavedMealPlan).where(
            SavedMealPlan.id == plan_id,
            SavedMealPlan.user_id == current_user.id,
        )
    )
    if not result.rowcount:
        raise HTTPException(status_code=404, detail="Saved meal plan not found")


@router.get("/favorites", response_model=list[DishResponse])
async def list_favorites(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Dish)
        .join(MealHistory, MealHistory.dish_id == Dish.id)
        .where(
            MealHistory.user_id == current_user.id,
            MealHistory.interaction_type == InteractionType.SAVED,
        )
        .distinct()
        .order_by(Dish.name_english)
    )
    return result.scalars().all()


@router.delete("/favorites/{dish_id}", status_code=204)
async def remove_favorite(
    dish_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        delete(MealHistory).where(
            MealHistory.user_id == current_user.id,
            MealHistory.dish_id == dish_id,
            MealHistory.interaction_type == InteractionType.SAVED,
        )
    )
    if not result.rowcount:
        raise HTTPException(status_code=404, detail="Favorite not found")


@router.get("/nutrition-summary")
async def get_nutrition_summary(
    days: int = Query(default=7, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(Dish)
        .join(MealHistory, MealHistory.dish_id == Dish.id)
        .where(
            MealHistory.user_id == current_user.id,
            MealHistory.interaction_type == InteractionType.COOKED,
            MealHistory.timestamp >= since,
        )
    )
    dishes = list(result.scalars().all())
    totals = {
        "calories": sum(dish.calories_per_serving or 0 for dish in dishes),
        "protein_g": round(sum(dish.protein_g or 0 for dish in dishes), 1),
        "carbs_g": round(sum(dish.carbs_g or 0 for dish in dishes), 1),
        "fat_g": round(sum(dish.fat_g or 0 for dish in dishes), 1),
        "fiber_g": round(sum(dish.fiber_g or 0 for dish in dishes), 1),
        "sodium_mg": round(sum(dish.sodium_mg or 0 for dish in dishes), 1),
    }
    daily_divisor = max(days, 1)
    return {
        "period_days": days,
        "meals_logged": len(dishes),
        "totals": totals,
        "daily_average": {
            key: round(value / daily_divisor, 1) for key, value in totals.items()
        },
        "daily_calorie_target": current_user.daily_calorie_target,
    }
