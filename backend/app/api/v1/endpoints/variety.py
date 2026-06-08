"""Repetition alerts and weekly report endpoints."""

from typing import List, Dict
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_premium_user
from app.models.user import User
from app.services.repetition_detection import run_full_detection, generate_weekly_report
from app.services.variety_score_service import update_user_variety_score

router = APIRouter()


@router.get("/alerts")
async def get_repetition_alerts(
    current_user: User = Depends(get_current_premium_user),
    db: AsyncSession = Depends(get_db),
) -> List[Dict]:
    """Get active repetition alerts for the user."""
    return await run_full_detection(db, current_user.id, persist=False)


@router.get("/weekly-report")
async def get_weekly_report(
    current_user: User = Depends(get_current_premium_user),
    db: AsyncSession = Depends(get_db),
) -> Dict:
    """Generate the user's weekly variety report."""
    report = await generate_weekly_report(db, current_user.id)

    return report


@router.post("/refresh")
async def refresh_variety_analysis(
    current_user: User = Depends(get_current_premium_user),
    db: AsyncSession = Depends(get_db),
) -> Dict:
    """Persist fresh repetition flags and the latest variety score."""
    alerts = await run_full_detection(db, current_user.id, persist=True)
    score = await update_user_variety_score(db, current_user.id)
    return {"alerts": alerts, "current_score": score.current_score}
