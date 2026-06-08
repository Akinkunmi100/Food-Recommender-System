"""API endpoints for LLM-powered features, meal planner, diaspora, feedback, and payment."""

from typing import List, Literal, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.deps import get_current_premium_user, get_current_user
from app.models.user import User
from app.models.dish import Dish
from app.services.llm_food_services import (
    generate_recipe_instructions,
    parse_ingredients_from_text,
    generate_meal_plan_summary,
)
from app.services.meal_planner import generate_meal_plan
from app.services.diaspora_service import get_all_substitutions, get_stores_by_country
from app.services.feedback_service import handle_explicit_feedback, auto_calibrate_novelty
from app.services.payment_service import (
    create_subscription, get_plan_features,
    paystack_verify, stripe_verify_session,
    SubscriptionPlan,
)
from app.services.cache_service import cache_delete_pattern
from app.core.config import settings
from app.core.rate_limit import limiter

router = APIRouter()


# ─── LLM Endpoints ──────────────────────────────────────

class RecipeRequest(BaseModel):
    dish_name: str = Field(min_length=2, max_length=255)
    region: str = Field(default="yoruba", max_length=50)
    ingredients: List[str] = Field(default_factory=list, max_length=100)
    difficulty: str = Field(default="medium", pattern="^(easy|medium|advanced)$")
    servings: int = Field(default=4, ge=1, le=50)


class IngredientParseRequest(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    language: str = Field(default="en", pattern="^(en|pcm)$")


@router.post("/ai/recipe")
@limiter.limit(settings.RATE_LIMIT_AI)
async def ai_generate_recipe(
    request: Request,
    req: RecipeRequest,
    current_user: User = Depends(get_current_premium_user),
):
    """Generate AI cooking instructions for a dish."""
    return await generate_recipe_instructions(
        req.dish_name, req.region, req.ingredients, req.difficulty, req.servings
    )


@router.post("/ai/parse-ingredients")
@limiter.limit(settings.RATE_LIMIT_AI)
async def ai_parse_ingredients(
    request: Request,
    req: IngredientParseRequest,
    current_user: User = Depends(get_current_premium_user),
):
    """Parse natural language into structured ingredient list."""
    return await parse_ingredients_from_text(req.text, req.language)


# ─── Meal Planner ────────────────────────────────────────

@router.get("/meal-plan")
async def get_meal_plan(
    days: int = Query(default=7, le=7, ge=1),
    current_user: User = Depends(get_current_premium_user),
    db: AsyncSession = Depends(get_db),
):
    """Generate a weekly meal plan with auto-diversity enforcement."""
    plan = await generate_meal_plan(db, current_user, days=days)

    # Generate LLM summary if plan has meals
    if plan["plan"]:
        try:
            summary = await generate_meal_plan_summary(
                plan["plan"],
                plan["variety_metrics"].get("unique_dishes", 0),
                current_user.health_goal.value if current_user.health_goal else "explore",
            )
            plan["ai_summary"] = summary
        except Exception:
            plan["ai_summary"] = None

    return plan


# ─── Diaspora ────────────────────────────────────────────

class SubstitutionRequest(BaseModel):
    ingredients: List[str]
    country: str = "UK"


@router.post("/diaspora/substitutions")
async def get_substitutions(req: SubstitutionRequest):
    """Get ingredient substitutions for diaspora cooks."""
    return get_all_substitutions(req.ingredients, req.country)


@router.get("/diaspora/stores/{country}")
async def get_african_stores(country: str):
    """Get African grocery stores by country."""
    return {"country": country, "stores": get_stores_by_country(country.upper())}


# ─── Feedback ────────────────────────────────────────────

class FeedbackRequest(BaseModel):
    feedback_type: Literal[
        "too_similar", "surprise_me", "bored", "too_adventurous", "perfect"
    ]
    dish_id: Optional[UUID] = None


@router.post("/feedback")
async def submit_feedback(
    req: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit explicit feedback to adjust recommendations."""
    if req.dish_id and not await db.scalar(select(Dish.id).where(Dish.id == req.dish_id)):
        raise HTTPException(status_code=404, detail="Dish not found")
    result = await handle_explicit_feedback(
        db, current_user.id, req.feedback_type, req.dish_id
    )
    await db.commit()
    await cache_delete_pattern(f"recs:{current_user.id}:*")
    return result


@router.post("/feedback/calibrate")
async def calibrate_novelty(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Auto-calibrate novelty gradient based on acceptance rate."""
    result = await auto_calibrate_novelty(db, current_user.id)
    await db.commit()
    return result


# ─── Payment ────────────────────────────────────────────

class SubscribeRequest(BaseModel):
    plan: str  # premium or diaspora
    country: str = "NG"
    callback_url: str = ""


@router.get("/plans")
async def list_plans():
    """Get all subscription plan details."""
    return {
        plan.value: get_plan_features(plan)
        for plan in SubscriptionPlan
    }


@router.post("/subscribe")
async def subscribe(
    req: SubscribeRequest,
    current_user: User = Depends(get_current_user),
):
    """Create a subscription checkout session."""
    try:
        plan = SubscriptionPlan(req.plan)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Unknown subscription plan") from exc
    result = await create_subscription(
        email=current_user.email,
        plan=plan,
        country=req.country,
        callback_url=req.callback_url,
        user_id=str(current_user.id),
    )
    return result


@router.get("/subscribe/verify/paystack/{reference}")
async def verify_paystack(reference: str, current_user: User = Depends(get_current_user)):
    """Verify a Paystack payment."""
    return await paystack_verify(reference)


@router.get("/subscribe/verify/stripe/{session_id}")
async def verify_stripe(session_id: str, current_user: User = Depends(get_current_user)):
    """Verify a Stripe checkout session."""
    return await stripe_verify_session(session_id)
