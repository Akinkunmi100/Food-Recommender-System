"""API v1 router — aggregates all endpoint modules."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    dishes, ingredients, users, recommendations,
    meal_history, kitchen, whatsapp, variety,
    features, community, webhooks, productivity, equivalences, admin
)

api_router = APIRouter()

api_router.include_router(dishes.router, prefix="/dishes", tags=["Dishes"])
api_router.include_router(ingredients.router, prefix="/ingredients", tags=["Ingredients"])
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(recommendations.router, prefix="/recommendations", tags=["Recommendations"])
api_router.include_router(meal_history.router, prefix="/history", tags=["Meal History"])
api_router.include_router(kitchen.router, prefix="/kitchen", tags=["Kitchen"])
api_router.include_router(whatsapp.router, prefix="/whatsapp", tags=["WhatsApp"])
api_router.include_router(variety.router, prefix="/variety", tags=["Variety & Repetition"])
api_router.include_router(features.router, tags=["AI & Features"])
api_router.include_router(community.router, prefix="/community", tags=["Community & Trends"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["Payments & Webhooks"])
api_router.include_router(productivity.router, prefix="/productivity", tags=["Productivity"])
api_router.include_router(equivalences.router, prefix="/equivalences", tags=["Equivalences"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
