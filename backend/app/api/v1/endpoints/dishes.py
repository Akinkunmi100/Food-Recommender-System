"""Dish endpoints — CRUD and browsing."""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.dish import Dish
from app.models.user import User
from app.models.enums import Region, TrendStatus
from app.schemas.schemas import DishResponse, DishDetail, DishCreate

router = APIRouter()


@router.get("/", response_model=List[DishResponse])
async def list_dishes(
    region: Optional[Region] = None,
    meal_timing: Optional[str] = None,
    category: Optional[str] = None,
    trend_status: Optional[TrendStatus] = None,
    min_calories: Optional[int] = None,
    max_calories: Optional[int] = None,
    max_glycemic_index: Optional[int] = None,
    search: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List dishes with filtering by region, meal timing, nutrition, and trend."""
    query = select(Dish)

    if region:
        query = query.where(Dish.region == region)
    if meal_timing:
        query = query.where(Dish.meal_timings.any(meal_timing))
    if category:
        query = query.where(Dish.base_category == category)
    if trend_status:
        query = query.where(Dish.trend_status == trend_status)
    if min_calories:
        query = query.where(Dish.calories_per_serving >= min_calories)
    if max_calories:
        query = query.where(Dish.calories_per_serving <= max_calories)
    if max_glycemic_index:
        query = query.where(Dish.glycemic_index_estimate <= max_glycemic_index)
    if search:
        query = query.where(
            func.lower(Dish.name_english).contains(search.lower())
        )

    query = query.order_by(Dish.trend_score.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/trending", response_model=List[DishResponse])
async def trending_dishes(
    region: Optional[Region] = None,
    limit: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """Get top trending dishes, optionally filtered by region."""
    query = select(Dish).where(
        Dish.trend_status.in_([TrendStatus.VIRAL, TrendStatus.RISING])
    )
    if region:
        query = query.where(Dish.region == region)
    query = query.order_by(Dish.trend_score.desc()).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{dish_id}", response_model=DishDetail)
async def get_dish(dish_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get full dish details including nutrition and instructions."""
    result = await db.execute(select(Dish).where(Dish.id == dish_id))
    dish = result.scalar_one_or_none()
    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found")
    return dish


@router.post("/", response_model=DishResponse, status_code=201)
async def create_dish(
    dish_in: DishCreate,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new dish entry."""
    dish = Dish(**dish_in.model_dump())
    db.add(dish)
    await db.flush()
    await db.refresh(dish)
    return dish
