"""Administrator operational metrics."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.community import CommunityRecipeSubmission
from app.models.dish import Dish
from app.models.meal_history import MealHistory
from app.models.user import User

router = APIRouter()


@router.get("/stats")
async def get_admin_stats(
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    counts = {}
    for key, query in {
        "users": select(func.count(User.id)),
        "active_premium_users": select(func.count(User.id)).where(
            User.is_premium.is_(True),
            User.subscription_status == "active",
        ),
        "dishes": select(func.count(Dish.id)),
        "verified_dishes": select(func.count(Dish.id)).where(Dish.is_verified.is_(True)),
        "meal_interactions": select(func.count(MealHistory.id)),
        "pending_community_submissions": select(
            func.count(CommunityRecipeSubmission.id)
        ).where(CommunityRecipeSubmission.status == "pending"),
    }.items():
        counts[key] = await db.scalar(query) or 0
    return counts
