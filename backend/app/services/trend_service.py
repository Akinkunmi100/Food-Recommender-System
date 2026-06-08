"""
Trend analytics pipeline + community recipe submissions.

Trend pipeline:
  - Fetches social signals (Google Trends, Twitter/X mentions)
  - Updates dish trend_score and trend_status
  - Can be run as a cron job or manually

Community:
  - Recipe submission → moderation queue → approved addition to DB
"""

import os
from datetime import datetime
from typing import Dict, List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dish import Dish
from app.models.enums import TrendStatus
from app.models.community import CommunityRecipeSubmission


# ─── Trend Pipeline ─────────────────────────────────────

async def fetch_google_trends(keywords: List[str]) -> Dict[str, float]:
    """
    Fetch trend scores from Google Trends via pytrends or SerpAPI.

    Returns normalized 0-1 scores per keyword.
    """
    import httpx

    serp_key = os.getenv("SERPAPI_KEY", "")
    if not serp_key:
        return {}

    scores = {}
    async with httpx.AsyncClient(timeout=15.0) as client:
        for keyword in keywords:
            try:
                response = await client.get(
                    "https://serpapi.com/search.json",
                    params={
                        "engine": "google_trends",
                        "q": keyword,
                        "geo": "NG",
                        "date": "now 7-d",
                        "api_key": serp_key,
                    },
                )
                data = response.json()
                # Extract interest value
                timeline = data.get("interest_over_time", {}).get("timeline_data", [])
                if timeline:
                    values = [int(t.get("values", [{}])[0].get("extracted_value", 0)) for t in timeline]
                    scores[keyword] = max(values) / 100.0 if values else 0.5
                else:
                    scores[keyword] = 0.5
            except Exception:
                scores[keyword] = 0.5

    return scores


def classify_trend_status(score: float, previous_score: float) -> TrendStatus:
    """Classify trend status based on score and momentum."""
    if score >= 0.8:
        return TrendStatus.VIRAL
    elif score >= 0.6 and score > previous_score * 1.2:
        return TrendStatus.RISING
    elif 0.3 <= score < 0.6:
        return TrendStatus.CLASSIC
    elif score < 0.3 and previous_score >= 0.5:
        return TrendStatus.EVERGREEN
    else:
        return TrendStatus.CLASSIC


async def update_dish_trends(db: AsyncSession) -> Dict:
    """
    Run the full trend update pipeline.

    1. Fetch all dish names
    2. Query Google Trends
    3. Update trend_score and trend_status
    """
    result = await db.execute(select(Dish))
    dishes = result.scalars().all()

    if not dishes:
        return {"updated": 0}

    keywords = [d.name_english for d in dishes]
    trends = await fetch_google_trends(keywords)

    updated = 0
    for dish in dishes:
        if dish.name_english not in trends:
            continue
        new_score = trends[dish.name_english]
        old_score = dish.trend_score or 0.5
        new_status = classify_trend_status(new_score, old_score)

        dish.trend_score = round(new_score, 3)
        dish.trend_status = new_status
        updated += 1

    await db.flush()
    return {
        "updated": updated,
        "timestamp": datetime.utcnow().isoformat(),
        "viral": sum(1 for d in dishes if d.trend_status == TrendStatus.VIRAL),
        "rising": sum(1 for d in dishes if d.trend_status == TrendStatus.RISING),
    }


# ─── Community Recipe Submission ─────────────────────────

class RecipeSubmissionStatus:
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


async def submit_community_recipe(
    db: AsyncSession,
    submitter_id: UUID,
    recipe: Dict,
) -> Dict:
    """Submit a recipe for community review."""
    submission = CommunityRecipeSubmission(
        submitter_id=submitter_id,
        status=RecipeSubmissionStatus.PENDING,
        recipe=recipe,
    )
    db.add(submission)
    await db.flush()
    return {
        "submission_id": str(submission.id),
        "status": "pending",
        "message": "Thank you! Your recipe is under review.",
    }


async def get_pending_submissions(db: AsyncSession) -> List[Dict]:
    """Get all pending recipe submissions (admin only)."""
    result = await db.execute(
        select(CommunityRecipeSubmission)
        .where(CommunityRecipeSubmission.status == RecipeSubmissionStatus.PENDING)
        .order_by(CommunityRecipeSubmission.submitted_at)
    )
    return [
        {
            "id": str(submission.id),
            "submitter_id": str(submission.submitter_id),
            "status": submission.status,
            "submitted_at": submission.submitted_at.isoformat(),
            "recipe": submission.recipe,
            "review_notes": submission.review_notes,
        }
        for submission in result.scalars().all()
    ]


async def review_submission(
    submission_id: str,
    action: str,  # "approve" or "reject"
    notes: str = "",
    db: Optional[AsyncSession] = None,
    reviewer_id: Optional[UUID] = None,
) -> Dict:
    """Approve or reject a community recipe submission."""
    if db is None:
        return {"error": "Database session is required"}
    if action not in {"approve", "reject"}:
        return {"error": "Action must be approve or reject"}
    try:
        parsed_id = UUID(submission_id)
    except ValueError:
        return {"error": "Submission not found"}
    result = await db.execute(
        select(CommunityRecipeSubmission).where(CommunityRecipeSubmission.id == parsed_id)
    )
    submission = result.scalar_one_or_none()
    if not submission:
        return {"error": "Submission not found"}
    if submission.status != RecipeSubmissionStatus.PENDING:
        return {"error": "Submission has already been reviewed"}

    submission.status = (
        RecipeSubmissionStatus.APPROVED
        if action == "approve"
        else RecipeSubmissionStatus.REJECTED
    )
    submission.review_notes = notes
    submission.reviewer_id = reviewer_id
    submission.reviewed_at = datetime.utcnow()

    if action == "approve":
        recipe = submission.recipe
        instructions = [
            {"step": index, "text": text}
            for index, text in enumerate(recipe.get("instructions", []), start=1)
        ]
        db.add(Dish(
            name_english=recipe.get("name_english", ""),
            region=recipe.get("region", "yoruba"),
            meal_timings=recipe.get("meal_timings", ["lunch"]),
            cooking_methods=recipe.get("cooking_methods", []),
            base_category=recipe.get("base_category", "soup"),
            difficulty=recipe.get("difficulty", "medium"),
            description=recipe.get("description", ""),
            instructions=instructions,
            is_nutritionist_verified=False,
            is_verified=False,
        ))
        await db.flush()
        return {"status": "approved", "message": "Recipe approved and added!"}
    return {"status": "rejected", "message": "Recipe rejected."}
