"""Meal history endpoints — auth-protected interaction logging."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.meal_history import MealHistory
from app.schemas.schemas import MealHistoryCreate, MealHistoryResponse

router = APIRouter()


@router.post("/", response_model=MealHistoryResponse, status_code=201)
async def log_meal_interaction(
    entry: MealHistoryCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Log a meal interaction (view, save, cook, rate, skip). Requires auth."""
    history = MealHistory(
        user_id=current_user.id,
        dish_id=entry.dish_id,
        interaction_type=entry.interaction_type,
        source=entry.source,
        meal_slot=entry.meal_slot,
        rating=entry.rating,
    )
    db.add(history)
    await db.flush()
    await db.refresh(history)
    return history


@router.get("/", response_model=List[MealHistoryResponse])
async def get_meal_history(
    days: int = Query(7, ge=1, le=90),
    interaction_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get authenticated user's meal history for the past N days."""
    since = datetime.utcnow() - timedelta(days=days)
    query = select(MealHistory).where(
        MealHistory.user_id == current_user.id,
        MealHistory.timestamp >= since,
    )
    if interaction_type:
        query = query.where(MealHistory.interaction_type == interaction_type)

    query = query.order_by(MealHistory.timestamp.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()
