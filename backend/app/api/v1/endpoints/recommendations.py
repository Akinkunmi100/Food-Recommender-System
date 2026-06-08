"""Recommendation endpoints — powered by the 6-layer engine."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.schemas import RecommendationResponse
from app.services.recommendation_engine import get_recommendations
from app.services.cache_service import TTL_RECS, cache_get, cache_set, recs_key

router = APIRouter()


@router.get("/daily", response_model=List[RecommendationResponse])
async def get_daily_recommendations(
    meal_slot: Optional[str] = Query(
        None, description="Filter: breakfast, lunch, dinner, snack"
    ),
    limit: int = Query(5, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get personalized meal recommendations for the authenticated user.

    Applies the 6-layer pipeline:
    1. Medical filters (hard gate)
    2. Content-based scoring (preferences)
    3. Anti-repetition layer (novelty bonus, recency penalty)
    4. Kitchen matching (Phase 2)
    5. Collaborative filtering (Phase 3)
    6. Trend weighting
    """
    cache_key = recs_key(str(current_user.id), meal_slot or "any", limit)
    cached = await cache_get(cache_key)
    if cached is not None:
        return [RecommendationResponse.model_validate(item) for item in cached]

    recommendations = await get_recommendations(
        db=db, user=current_user, meal_slot=meal_slot, limit=limit
    )
    await cache_set(
        cache_key,
        [item.model_dump(mode="json") for item in recommendations],
        TTL_RECS,
    )
    return recommendations
