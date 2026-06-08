"""
Repetition Detection Algorithm.

Monitors meal patterns at multiple granularity levels and flags
repetitive eating behavior. Generates alerts and nudges.

Thresholds (per the design spec):
  - Dish-level: same dish >2x in 7 days
  - Ingredient-level: same base ingredient >4x in 7 days
  - Category-level: same category >5x in 7 days
  - Cooking method: same method >6x in 7 days
"""

from datetime import datetime, timedelta
from typing import Dict, List
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dish import Dish
from app.models.meal_history import MealHistory, RepetitionFlag
from app.models.enums import InteractionType, RepetitionFlagType


# ─── Thresholds ──────────────────────────────────────────

THRESHOLDS = {
    "dish": {"window_days": 7, "max_count": 2, "flag_type": RepetitionFlagType.DISH_REPEATED},
    "category": {"window_days": 7, "max_count": 5, "flag_type": RepetitionFlagType.CATEGORY_REPEATED},
    "method": {"window_days": 7, "max_count": 6, "flag_type": RepetitionFlagType.METHOD_REPEATED},
    "region": {"window_days": 7, "max_count": 8, "flag_type": RepetitionFlagType.REGION_REPEATED},
}


# ─── Detection Functions ────────────────────────────────

async def check_dish_repetition(user_id: str, history: List[Dict]) -> List[Dict]:
    """Detect repetition in an in-memory history for previews and unit tests."""
    del user_id  # Reserved for future user-specific threshold calibration.

    alerts = []
    dimensions = {
        "dish": ("dish_name", THRESHOLDS["dish"]["max_count"]),
        "category": ("category", THRESHOLDS["category"]["max_count"]),
        "method": ("method", THRESHOLDS["method"]["max_count"]),
    }

    for alert_type, (field, max_count) in dimensions.items():
        counts: Dict[str, int] = {}
        for entry in history:
            value = entry.get(field)
            if value:
                counts[value] = counts.get(value, 0) + 1

        for value, count in counts.items():
            if count > max_count:
                alerts.append({
                    "type": alert_type,
                    field: value,
                    "count": count,
                    "message": f"You've had {value} {count}x recently. Try something different!",
                })

    return alerts


async def detect_dish_repeats(
    db: AsyncSession, user_id: UUID, window_days: int = 7
) -> List[Dict]:
    """Detect dishes eaten more than threshold times in window."""
    since = datetime.utcnow() - timedelta(days=window_days)

    result = await db.execute(
        select(
            MealHistory.dish_id,
            func.count(MealHistory.id).label("count"),
        )
        .where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type == InteractionType.COOKED,
            MealHistory.timestamp >= since,
        )
        .group_by(MealHistory.dish_id)
        .having(func.count(MealHistory.id) > THRESHOLDS["dish"]["max_count"])
    )
    rows = result.all()

    repeats = []
    for dish_id, count in rows:
        dish_result = await db.execute(select(Dish).where(Dish.id == dish_id))
        dish = dish_result.scalar_one_or_none()
        if dish:
            repeats.append({
                "type": "dish",
                "dish_id": dish_id,
                "dish_name": dish.name_english,
                "count": count,
                "window_days": window_days,
                "message": f"You've had {dish.name_english} {count}x this week. "
                           f"Try something new like a different {dish.base_category.value}!",
            })
    return repeats


async def detect_category_repeats(
    db: AsyncSession, user_id: UUID, window_days: int = 7
) -> List[Dict]:
    """Detect over-reliance on a single dish category."""
    since = datetime.utcnow() - timedelta(days=window_days)

    result = await db.execute(
        select(
            MealHistory.dish_id,
            MealHistory.timestamp,
        ).where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type == InteractionType.COOKED,
            MealHistory.timestamp >= since,
        )
    )
    rows = result.all()

    # Count by category
    category_counts: Dict[str, int] = {}
    for dish_id, _ in rows:
        dish_result = await db.execute(select(Dish.base_category).where(Dish.id == dish_id))
        cat = dish_result.scalar()
        if cat:
            cat_val = cat.value if hasattr(cat, 'value') else str(cat)
            category_counts[cat_val] = category_counts.get(cat_val, 0) + 1

    repeats = []
    for cat, count in category_counts.items():
        if count > THRESHOLDS["category"]["max_count"]:
            repeats.append({
                "type": "category",
                "category": cat,
                "count": count,
                "message": f"You've had {count} {cat} dishes this week. "
                           f"Mix it up with a different category!",
            })
    return repeats


async def detect_method_repeats(
    db: AsyncSession, user_id: UUID, window_days: int = 7
) -> List[Dict]:
    """Detect over-reliance on a single cooking method."""
    since = datetime.utcnow() - timedelta(days=window_days)

    result = await db.execute(
        select(MealHistory.dish_id).where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type == InteractionType.COOKED,
            MealHistory.timestamp >= since,
        )
    )
    dish_ids = [row[0] for row in result.all()]

    method_counts: Dict[str, int] = {}
    for did in dish_ids:
        dish_result = await db.execute(select(Dish.cooking_methods).where(Dish.id == did))
        methods = dish_result.scalar()
        if methods:
            for m in methods:
                method_counts[m] = method_counts.get(m, 0) + 1

    repeats = []
    for method, count in method_counts.items():
        if count > THRESHOLDS["method"]["max_count"]:
            repeats.append({
                "type": "method",
                "method": method,
                "count": count,
                "message": f"You've had {count} {method} dishes this week. "
                           f"Try a grilled or steamed option instead!",
            })
    return repeats


# ─── Combined Detection ─────────────────────────────────

async def run_full_detection(
    db: AsyncSession, user_id: UUID, persist: bool = True
) -> List[Dict]:
    """Run all repetition detectors and persist active flags."""
    all_alerts = []

    dish_repeats = await detect_dish_repeats(db, user_id)
    category_repeats = await detect_category_repeats(db, user_id)
    method_repeats = await detect_method_repeats(db, user_id)

    all_alerts.extend(dish_repeats)
    all_alerts.extend(category_repeats)
    all_alerts.extend(method_repeats)

    if not persist:
        return all_alerts

    # Persist new flags (clear resolved ones first)
    old_flags = await db.execute(
        select(RepetitionFlag).where(
            RepetitionFlag.user_id == user_id,
            RepetitionFlag.resolved_at.is_(None),
        )
    )
    from datetime import timezone
    for flag in old_flags.scalars().all():
        flag.resolved_at = datetime.now(timezone.utc)

    for alert in all_alerts:
        flag_type = THRESHOLDS.get(alert["type"], {}).get(
            "flag_type", RepetitionFlagType.DISH_REPEATED
        )
        new_flag = RepetitionFlag(
            user_id=user_id,
            flag_type=flag_type,
            details=alert,
        )
        db.add(new_flag)

    await db.flush()
    return all_alerts


# ─── Weekly Report ───────────────────────────────────────

async def generate_weekly_report(
    db: AsyncSession, user_id: UUID
) -> Dict:
    """Generate a weekly variety report for the user."""
    alerts = await run_full_detection(db, user_id, persist=False)

    since = datetime.utcnow() - timedelta(days=7)
    result = await db.execute(
        select(func.count(func.distinct(MealHistory.dish_id))).where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type == InteractionType.COOKED,
            MealHistory.timestamp >= since,
        )
    )
    unique_dishes = result.scalar() or 0

    total_result = await db.execute(
        select(func.count(MealHistory.id)).where(
            MealHistory.user_id == user_id,
            MealHistory.interaction_type == InteractionType.COOKED,
            MealHistory.timestamp >= since,
        )
    )
    total_meals = total_result.scalar() or 0

    diversity_ratio = (unique_dishes / total_meals * 100) if total_meals > 0 else 0

    return {
        "week_ending": datetime.utcnow().isoformat(),
        "total_meals_logged": total_meals,
        "unique_dishes_tried": unique_dishes,
        "diversity_ratio": round(diversity_ratio, 1),
        "alerts": alerts,
        "summary": _generate_summary(unique_dishes, total_meals, alerts),
    }


def _generate_summary(unique: int, total: int, alerts: List) -> str:
    """Generate a human-friendly weekly summary."""
    if total == 0:
        return "No meals logged this week. Start logging to track your variety!"

    if not alerts and unique >= 5:
        return f"🎉 Great week! You tried {unique} different dishes with no repetition alerts."

    if alerts:
        alert_count = len(alerts)
        return (
            f"📊 You logged {total} meals with {unique} unique dishes. "
            f"We found {alert_count} repetition alert(s) — check your suggestions!"
        )

    return f"You logged {total} meals with {unique} unique dishes. Keep exploring!"
