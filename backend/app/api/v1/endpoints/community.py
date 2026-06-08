"""Community recipes and trend analytics endpoints."""

from typing import List, Dict
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.trend_service import (
    update_dish_trends,
    submit_community_recipe,
    get_pending_submissions,
    review_submission,
)

router = APIRouter()


# ─── Trend Pipeline ─────────────────────────────────────

@router.post("/trends/update")
async def run_trend_update(
    db: AsyncSession = Depends(get_db),
):
    """Run the trend update pipeline (admin/cron endpoint)."""
    result = await update_dish_trends(db)
    await db.commit()
    return result


# ─── Community Recipes ───────────────────────────────────

class RecipeSubmission(BaseModel):
    name_english: str
    region: str = "yoruba"
    meal_timings: List[str] = ["lunch"]
    cooking_methods: List[str] = []
    base_category: str = "soup"
    difficulty: str = "medium"
    description: str = ""
    ingredients: List[str] = []
    instructions: List[str] = []


@router.post("/community/submit")
async def submit_recipe(
    recipe: RecipeSubmission,
    current_user: User = Depends(get_current_user),
):
    """Submit a community recipe for review."""
    return await submit_community_recipe(
        current_user.id,
        recipe.model_dump(),
    )


@router.get("/community/pending")
async def list_pending_recipes():
    """List pending community recipe submissions (admin)."""
    return await get_pending_submissions()


class ReviewRequest(BaseModel):
    action: str  # approve or reject
    notes: str = ""


@router.post("/community/review/{submission_id}")
async def review_recipe(
    submission_id: str,
    req: ReviewRequest,
    db: AsyncSession = Depends(get_db),
):
    """Approve or reject a community recipe submission (admin)."""
    result = await review_submission(submission_id, req.action, req.notes, db)
    await db.commit()
    return result
