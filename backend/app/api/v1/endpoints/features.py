"""API endpoints for LLM-powered features, meal planner, diaspora, feedback, and payment."""

from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.services.llm_food_services import (
    generate_recipe_instructions,
    parse_ingredients_from_text,
    generate_same_soul_suggestion,
    generate_equivalence_comparison,
    generate_medical_disclaimer,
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

router = APIRouter()


# ─── LLM Endpoints ──────────────────────────────────────

class RecipeRequest(BaseModel):
    dish_name: str
    region: str = "yoruba"
    ingredients: List[str] = []
    difficulty: str = "medium"
    servings: int = 4


class IngredientParseRequest(BaseModel):
    text: str
    language: str = "en"


@router.post("/ai/recipe")
async def ai_generate_recipe(
    req: RecipeRequest,
    current_user: User = Depends(get_current_user),
):
    """Generate AI cooking instructions for a dish."""
    return await generate_recipe_instructions(
        req.dish_name, req.region, req.ingredients, req.difficulty, req.servings
    )


@router.post("/ai/parse-ingredients")
async def ai_parse_ingredients(
    req: IngredientParseRequest,
    current_user: User = Depends(get_current_user),
):
    """Parse natural language into structured ingredient list."""
    return await parse_ingredients_from_text(req.text, req.language)


# ─── Meal Planner ────────────────────────────────────────

@router.get("/meal-plan")
async def get_meal_plan(
    days: int = Query(default=7, le=7, ge=1),
    current_user: User = Depends(get_current_user),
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
    feedback_type: str  # too_similar, surprise_me, bored, too_adventurous, perfect
    dish_id: Optional[str] = None


@router.post("/feedback")
async def submit_feedback(
    req: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Submit explicit feedback to adjust recommendations."""
    from uuid import UUID as PyUUID
    dish_uuid = PyUUID(req.dish_id) if req.dish_id else None
    result = await handle_explicit_feedback(
        db, current_user.id, req.feedback_type, dish_uuid
    )
    await db.commit()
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
    plan = SubscriptionPlan(req.plan)
    result = await create_subscription(
        email=current_user.email,
        plan=plan,
        country=req.country,
        callback_url=req.callback_url,
        user_id=str(current_user.id),
    )
    return result


@router.get("/subscribe/verify/paystack/{reference}")
async def verify_paystack(reference: str):
    """Verify a Paystack payment."""
    return await paystack_verify(reference)


@router.get("/subscribe/verify/stripe/{session_id}")
async def verify_stripe(session_id: str):
    """Verify a Stripe checkout session."""
    return await stripe_verify_session(session_id)
