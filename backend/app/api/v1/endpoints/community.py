"""Community recipes and trend analytics endpoints."""

from typing import List
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_admin, get_current_user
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
    admin: User = Depends(get_current_admin),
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
    meal_timings: List[str] = Field(default_factory=lambda: ["lunch"])
    cooking_methods: List[str] = Field(default_factory=list)
    base_category: str = "soup"
    difficulty: str = "medium"
    description: str = ""
    ingredients: List[str] = Field(default_factory=list)
    instructions: List[str] = Field(default_factory=list)


@router.post("/submit")
async def submit_recipe(
    recipe: RecipeSubmission,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit a community recipe for review."""
    return await submit_community_recipe(
        db,
        current_user.id,
        recipe.model_dump(),
    )


@router.get("/pending")
async def list_pending_recipes(
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """List pending community recipe submissions (admin)."""
    return await get_pending_submissions(db)


class ReviewRequest(BaseModel):
    action: str  # approve or reject
    notes: str = ""


@router.post("/review/{submission_id}")
async def review_recipe(
    submission_id: str,
    req: ReviewRequest,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """Approve or reject a community recipe submission (admin)."""
    result = await review_submission(
        submission_id, req.action, req.notes, db, reviewer_id=admin.id
    )
    if "error" in result:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=result["error"])
    await db.commit()
    return result
