"""Populate pgvector embeddings after seed data has been loaded."""

import asyncio

from app.core.database import async_session_factory
from app.services.embedding_service import embed_all_dishes, embed_all_ingredients


async def main() -> None:
    async with async_session_factory() as session:
        ingredient_count = await embed_all_ingredients(session)
        dish_count = await embed_all_dishes(session)
        await session.commit()
    print(f"Embedded {ingredient_count} ingredients and {dish_count} dishes")


if __name__ == "__main__":
    asyncio.run(main())
