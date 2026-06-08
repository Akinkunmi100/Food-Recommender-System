"""Ingredient endpoints — CRUD and search."""

from typing import List, Optional
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_

from app.core.database import get_db
from app.core.deps import get_current_admin
from app.models.ingredient import Ingredient
from app.models.user import User
from app.schemas.schemas import IngredientResponse, IngredientCreate

router = APIRouter()


@router.get("/", response_model=List[IngredientResponse])
async def list_ingredients(
    search: Optional[str] = None,
    category: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    """List ingredients with search across canonical name and synonyms."""
    query = select(Ingredient)

    if search:
        search_lower = search.lower()
        query = query.where(
            or_(
                func.lower(Ingredient.canonical_name).contains(search_lower),
                Ingredient.synonyms.any(search_lower),
            )
        )
    if category:
        query = query.where(Ingredient.category == category)

    query = query.order_by(Ingredient.canonical_name).offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/{ingredient_id}", response_model=IngredientResponse)
async def get_ingredient(ingredient_id: UUID, db: AsyncSession = Depends(get_db)):
    """Get a single ingredient by ID."""
    result = await db.execute(select(Ingredient).where(Ingredient.id == ingredient_id))
    ingredient = result.scalar_one_or_none()
    if not ingredient:
        raise HTTPException(status_code=404, detail="Ingredient not found")
    return ingredient


@router.post("/", response_model=IngredientResponse, status_code=201)
async def create_ingredient(
    ingredient_in: IngredientCreate,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a new ingredient entry."""
    ingredient = Ingredient(**ingredient_in.model_dump())
    db.add(ingredient)
    await db.flush()
    await db.refresh(ingredient)
    return ingredient
