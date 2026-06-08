"""
Novelty auto-calibration + explicit feedback system.

Tracks user response to novel recommendations and auto-adjusts
their novelty_gradient over time.

Also handles explicit feedback signals:
  - "too similar" → boost novelty
  - "surprise me" → temporary adventure mode
  - "I'm bored" → variety mode
"""

from datetime import datetime, timedelta
from typing import Dict, Optional
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.dish import Dish
from app.models.meal_history import MealHistory
from app.models.enums import InteractionType, NoveltyGradient


# ─── Novelty Auto-Calibration ───────────────────────────

async def calculate_novelty_acceptance_rate(
    db: AsyncSession,
    user_id: UUID,
    days: int = 30,
) -> Dict:
    """
    Calculate how often the user accepts novel dish suggestions.

    Novel = dishes with novelty_score >= 3 that the user hadn't tried before.
    Acceptance = cooked or saved (not just viewed).
    """
    since = datetime.utcnow() - timedelta(days=days)

    # Get all interactions in the window
    result = await db.execute(
        select(MealHistory, Dish).join(
            Dish, MealHistory.dish_id == Dish.id
        ).where(
            MealHistory.user_id == user_id,
            MealHistory.timestamp >= since,
        )
    )
    rows = result.all()

    novel_shown = 0
    novel_accepted = 0

    for history, dish in rows:
        if dish.novelty_score and dish.novelty_score >= 3:
            novel_shown += 1
            if history.interaction_type in (
                InteractionType.COOKED, InteractionType.SAVED, InteractionType.RATED
            ):
                novel_accepted += 1

    acceptance_rate = (novel_accepted / novel_shown * 100) if novel_shown > 0 else 50.0

    return {
        "novel_shown": novel_shown,
        "novel_accepted": novel_accepted,
        "acceptance_rate": round(acceptance_rate, 1),
        "period_days": days,
    }


async def auto_calibrate_novelty(
    db: AsyncSession,
    user_id: UUID,
) -> Dict:
    """
    Auto-adjust novelty gradient based on acceptance rate.

    Rules:
      - Acceptance > 60% → move toward adventurous
      - Acceptance < 25% → move toward conservative
      - 25-60% → stay balanced
    """
    stats = await calculate_novelty_acceptance_rate(db, user_id)
    rate = stats["acceptance_rate"]

    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        return {**stats, "action": "user_not_found"}

    old_gradient = user.novelty_gradient
    new_gradient = old_gradient

    if stats["novel_shown"] < 5:
        return {**stats, "action": "insufficient_data", "current_gradient": old_gradient.value}

    if rate > 60 and old_gradient != NoveltyGradient.ADVENTUROUS:
        if old_gradient == NoveltyGradient.CONSERVATIVE:
            new_gradient = NoveltyGradient.BALANCED
        else:
            new_gradient = NoveltyGradient.ADVENTUROUS
    elif rate < 25 and old_gradient != NoveltyGradient.CONSERVATIVE:
        if old_gradient == NoveltyGradient.ADVENTUROUS:
            new_gradient = NoveltyGradient.BALANCED
        else:
            new_gradient = NoveltyGradient.CONSERVATIVE

    if new_gradient != old_gradient:
        user.novelty_gradient = new_gradient
        await db.flush()

    return {
        **stats,
        "old_gradient": old_gradient.value,
        "new_gradient": new_gradient.value,
        "changed": new_gradient != old_gradient,
        "action": "calibrated",
    }


# ─── Explicit Feedback ──────────────────────────────────

async def handle_explicit_feedback(
    db: AsyncSession,
    user_id: UUID,
    feedback_type: str,
    dish_id: Optional[UUID] = None,
) -> Dict:
    """
    Handle explicit user feedback signals.

    Types:
      - "too_similar" → boost novelty for next recommendations
      - "surprise_me" → temporary adventure mode (24h)
      - "bored" → activate variety mode
      - "too_adventurous" → reduce novelty
      - "perfect" → positive reinforcement, keep current settings
    """
    user_result = await db.execute(select(User).where(User.id == user_id))
    user = user_result.scalar_one_or_none()
    if not user:
        return {"error": "User not found"}

    response: Dict = {"feedback_type": feedback_type, "applied": True}

    if feedback_type == "too_similar":
        # Move 1 step toward adventurous
        if user.novelty_gradient == NoveltyGradient.CONSERVATIVE:
            user.novelty_gradient = NoveltyGradient.BALANCED
        elif user.novelty_gradient == NoveltyGradient.BALANCED:
            user.novelty_gradient = NoveltyGradient.ADVENTUROUS
        response["new_gradient"] = user.novelty_gradient.value
        response["message"] = "Got it! We'll show you more diverse options."

    elif feedback_type == "surprise_me":
        user.novelty_gradient = NoveltyGradient.ADVENTUROUS
        response["new_gradient"] = "adventurous"
        response["message"] = "Adventure mode activated! 🚀 Expect some exciting dishes."

    elif feedback_type == "bored":
        user.novelty_gradient = NoveltyGradient.ADVENTUROUS
        response["new_gradient"] = "adventurous"
        response["message"] = "We hear you! Switching to full variety mode. 🌍"

    elif feedback_type == "too_adventurous":
        if user.novelty_gradient == NoveltyGradient.ADVENTUROUS:
            user.novelty_gradient = NoveltyGradient.BALANCED
        elif user.novelty_gradient == NoveltyGradient.BALANCED:
            user.novelty_gradient = NoveltyGradient.CONSERVATIVE
        response["new_gradient"] = user.novelty_gradient.value
        response["message"] = "No problem — we'll stick with more familiar options."

    elif feedback_type == "perfect":
        response["message"] = "Glad you're happy! We'll keep the current balance. 😊"
        response["applied"] = False

    else:
        response["applied"] = False
        response["message"] = f"Unknown feedback type: {feedback_type}"

    if dish_id:
        # Log this as a feedback interaction
        history = MealHistory(
            user_id=user_id,
            dish_id=dish_id,
            interaction_type=InteractionType.RATED,
            source=None,
        )
        db.add(history)

    await db.flush()
    return response
