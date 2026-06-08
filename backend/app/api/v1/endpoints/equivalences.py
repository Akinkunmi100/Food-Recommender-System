"""Public Nigerian-to-international dish equivalence explorer."""

from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.dish import Dish
from app.models.equivalence import EquivalenceMap
from app.schemas.schemas import EquivalenceExplorerResponse

router = APIRouter()


@router.get("/", response_model=list[EquivalenceExplorerResponse])
async def list_equivalences(
    cuisine: str | None = Query(default=None, max_length=100),
    dish_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    query = (
        select(EquivalenceMap, Dish.name_english)
        .join(Dish, Dish.id == EquivalenceMap.nigerian_dish_id)
        .order_by(Dish.name_english, EquivalenceMap.international_dish_name)
        .limit(limit)
    )
    if cuisine:
        query = query.where(EquivalenceMap.international_cuisine.ilike(cuisine))
    if dish_id:
        query = query.where(EquivalenceMap.nigerian_dish_id == dish_id)

    rows = (await db.execute(query)).all()
    return [
        EquivalenceExplorerResponse(
            **{
                key: value
                for key, value in equivalence.__dict__.items()
                if not key.startswith("_")
            },
            nigerian_dish_name=dish_name,
        )
        for equivalence, dish_name in rows
    ]
