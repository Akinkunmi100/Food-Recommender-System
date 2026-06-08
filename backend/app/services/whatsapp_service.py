"""
WhatsApp chatbot service via Twilio.

Handles incoming WhatsApp messages and routes them through
a conversational flow for meal logging, recommendations,
and variety tracking.

Commands:
  "hi" / "hello"    → Welcome message
  "recommend"       → Get daily recommendation
  "log <dish>"      → Log a meal
  "variety"         → Check variety score
  "help"            → Show available commands
"""

import re
from typing import Optional, Tuple

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.dish import Dish
from app.models.meal_history import MealHistory
from app.models.enums import InteractionType
from app.services.recommendation_engine import get_recommendations
from app.services.variety_score_service import calculate_variety_score


WELCOME_MSG = (
    "🍲 *Welcome to NaijaFood AI!*\n\n"
    "I'm your personal Nigerian food assistant. Here's what I can do:\n\n"
    "📋 *recommend* — Get a meal suggestion\n"
    "🍽️ *log [dish name]* — Log what you ate\n"
    "📊 *variety* — Check your Variety Score\n"
    "❓ *help* — Show this menu\n\n"
    "What would you like to do?"
)

HELP_MSG = (
    "🍲 *NaijaFood AI Commands:*\n\n"
    "• Type *recommend* for a personalized meal suggestion\n"
    "• Type *log Jollof Rice* to log a meal\n"
    "• Type *variety* to see your diversity score\n"
    "• Type *what did I eat* to see your recent meals\n"
    "• Type *hello* to start over"
)


async def find_user_by_phone(db: AsyncSession, phone: str) -> Optional[User]:
    """Find user by phone number (WhatsApp format: whatsapp:+234...)."""
    clean = re.sub(r"[^0-9+]", "", phone)
    result = await db.execute(
        select(User).where(User.whatsapp_number == clean)
    )
    return result.scalar_one_or_none()


async def find_dish_by_name(db: AsyncSession, name: str) -> Optional[Dish]:
    """Fuzzy match a dish name."""
    # Exact match first
    result = await db.execute(
        select(Dish).where(func.lower(Dish.name_english) == name.lower())
    )
    dish = result.scalar_one_or_none()
    if dish:
        return dish

    # Partial match
    result = await db.execute(
        select(Dish).where(
            func.lower(Dish.name_english).contains(name.lower())
        ).limit(1)
    )
    return result.scalar_one_or_none()


async def handle_recommend(db: AsyncSession, user: User) -> str:
    """Generate a recommendation message."""
    try:
        recs = await get_recommendations(db, user, limit=3)
        if not recs:
            return "🤔 I don't have enough info yet. Complete your onboarding at naijafood.ai first!"

        lines = ["🍽️ *Today's suggestions for you:*\n"]
        for i, rec in enumerate(recs, 1):
            dish = rec.dish
            badge = f" {rec.trend_badge}" if rec.trend_badge else ""
            note = f"\n   _{rec.anti_repetition_note}_" if rec.anti_repetition_note else ""
            cal = f" | {dish.calories_per_serving} cal" if dish.calories_per_serving else ""
            lines.append(f"{i}. *{dish.name_english}*{badge}{cal}{note}")

        lines.append("\nType *log [dish name]* after eating!")
        return "\n".join(lines)
    except Exception:
        return "😅 Something went wrong. Try again in a moment!"


async def handle_log(db: AsyncSession, user: User, dish_name: str) -> str:
    """Log a meal interaction."""
    dish = await find_dish_by_name(db, dish_name)
    if not dish:
        return (
            f"🤔 I couldn't find *{dish_name}*. Try the full name "
            f"(e.g., 'log Jollof Rice' or 'log Egusi Soup')."
        )

    history = MealHistory(
        user_id=user.id,
        dish_id=dish.id,
        interaction_type=InteractionType.COOKED,
        source="whatsapp",
    )
    db.add(history)
    await db.flush()

    return (
        f"✅ Logged *{dish.name_english}*!\n"
        f"📊 {dish.calories_per_serving or '?'} cal | "
        f"{dish.protein_g or '?'}g protein\n\n"
        f"Type *variety* to see how diverse your eating has been."
    )


async def handle_variety(db: AsyncSession, user: User) -> str:
    """Return the user's variety score."""
    try:
        result = await calculate_variety_score(db, user.id)
        score = result["score"]
        rank = result.get("rank", "")
        breakdown = result.get("breakdown", {})

        rank_name = str(rank.value) if hasattr(rank, 'value') else str(rank)

        emoji = "🏆" if score >= 80 else "🌟" if score >= 60 else "📈" if score >= 40 else "🔄"

        msg = (
            f"{emoji} *Your Variety Score: {score}/100*\n"
            f"Rank: _{rank_name.replace('_', ' ').title()}_\n\n"
        )

        if breakdown:
            unique = breakdown.get("unique_dishes", 0)
            total = breakdown.get("total_interactions", 0)
            regions = breakdown.get("regions_covered", [])
            msg += (
                f"• {unique} unique dishes out of {total} meals\n"
                f"• {len(regions)} region(s) covered: {', '.join(r.title() for r in regions)}\n"
            )

        if score < 60:
            msg += "\n💡 *Tip:* Try a dish from a region you haven't explored yet!"

        return msg
    except Exception:
        return "📊 Your variety score will appear after you log a few meals!"


async def handle_recent(db: AsyncSession, user: User) -> str:
    """Show recent meal history."""
    result = await db.execute(
        select(MealHistory, Dish).join(
            Dish, MealHistory.dish_id == Dish.id
        ).where(
            MealHistory.user_id == user.id,
            MealHistory.interaction_type == InteractionType.COOKED,
        ).order_by(MealHistory.timestamp.desc()).limit(5)
    )
    rows = result.all()

    if not rows:
        return "📝 No meals logged yet. Type *log [dish name]* to start!"

    lines = ["📝 *Your recent meals:*\n"]
    for history, dish in rows:
        date = history.timestamp.strftime("%a %b %d")
        lines.append(f"• {dish.name_english} — {date}")

    return "\n".join(lines)


async def process_message(
    db: AsyncSession, phone: str, message: str
) -> str:
    """
    Main message router — processes incoming WhatsApp messages.

    Returns the response text to send back.
    """
    text = message.strip().lower()

    # Find user
    user = await find_user_by_phone(db, phone)
    if not user:
        return (
            "👋 Welcome! To use NaijaFood AI on WhatsApp, "
            "first create an account at *naijafood.ai* and "
            "add your WhatsApp number in settings."
        )

    # Route commands
    if text in ("hi", "hello", "hey", "start"):
        return WELCOME_MSG

    if text in ("help", "?", "menu"):
        return HELP_MSG

    if text in ("recommend", "suggestion", "suggest", "what should i eat"):
        return await handle_recommend(db, user)

    if text.startswith("log "):
        dish_name = message.strip()[4:].strip()
        return await handle_log(db, user, dish_name)

    if text in ("variety", "score", "variety score", "my score"):
        return await handle_variety(db, user)

    if text in ("recent", "history", "what did i eat"):
        return await handle_recent(db, user)

    # Default fallback
    return (
        "🤔 I didn't understand that. Try:\n"
        "• *recommend* — meal suggestions\n"
        "• *log [dish]* — log a meal\n"
        "• *variety* — your diversity score\n"
        "• *help* — see all commands"
    )
