"""
Seed the database with Nigerian food data.

Usage:
    python -m scripts.seed_db

Loads: 75+ ingredients, 65+ dishes, 23 equivalence pairings.
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select, text
from app.core.database import engine, async_session_factory, Base
from app.models.dish import Dish
from app.models.ingredient import Ingredient, DishIngredient
from app.models.equivalence import EquivalenceMap
from app.models.enums import EquivalenceConfidence

from scripts.seed_ingredients import INGREDIENTS_DATA
from scripts.seed_dishes_part1 import DISHES_PART1
from scripts.seed_dishes_part2 import DISHES_PART2
from scripts.seed_equivalences import EQUIVALENCE_DATA
from scripts.seed_dish_ingredients import DISH_INGREDIENTS


async def create_tables():
    """Create all tables (use Alembic for production)."""
    async with engine.begin() as conn:
        # Enable pgvector extension
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.create_all)
    print("✅ Tables created")


async def seed_ingredients():
    """Insert all ingredients."""
    async with async_session_factory() as session:
        count = 0
        for data in INGREDIENTS_DATA:
            existing = await session.execute(
                select(Ingredient).where(Ingredient.canonical_name == data["canonical_name"])
            )
            if existing.scalar_one_or_none():
                continue

            ingredient = Ingredient(
                canonical_name=data["canonical_name"],
                synonyms=data.get("synonyms", []),
                yoruba_name=data.get("yoruba_name"),
                igbo_name=data.get("igbo_name"),
                hausa_name=data.get("hausa_name"),
                category=data["category"],
            )
            session.add(ingredient)
            count += 1

        await session.commit()
        print(f"✅ Seeded {count} ingredients")


async def seed_dishes():
    """Insert all dishes from both parts."""
    all_dishes = DISHES_PART1 + DISHES_PART2
    async with async_session_factory() as session:
        count = 0
        for data in all_dishes:
            existing = await session.execute(
                select(Dish).where(Dish.name_english == data["name_english"])
            )
            if existing.scalar_one_or_none():
                continue

            dish = Dish(
                name_english=data["name_english"],
                name_yoruba=data.get("name_yoruba"),
                name_igbo=data.get("name_igbo"),
                name_hausa=data.get("name_hausa"),
                region=data["region"],
                meal_timings=data["meal_timings"],
                cooking_methods=data["cooking_methods"],
                base_category=data["base_category"],
                difficulty=data.get("difficulty", "medium"),
                prep_time_minutes=data.get("prep_time_minutes"),
                cook_time_minutes=data.get("cook_time_minutes"),
                serving_size_grams=data.get("serving_size_grams"),
                calories_per_serving=data.get("calories_per_serving"),
                protein_g=data.get("protein_g"),
                carbs_g=data.get("carbs_g"),
                fat_g=data.get("fat_g"),
                fiber_g=data.get("fiber_g"),
                glycemic_index_estimate=data.get("glycemic_index_estimate"),
                sodium_mg=data.get("sodium_mg"),
                allergen_flags=data.get("allergen_flags", []),
                flavor_profile=data.get("flavor_profile"),
                novelty_score=data.get("novelty_score", 3),
                trend_status=data.get("trend_status", "classic"),
                trend_score=data.get("trend_score", 0.5),
            )
            session.add(dish)
            count += 1

        await session.commit()
        print(f"✅ Seeded {count} dishes")


async def seed_equivalences():
    """Insert equivalence pairings, looking up Nigerian dish IDs."""
    async with async_session_factory() as session:
        count = 0
        for data in EQUIVALENCE_DATA:
            # Look up the Nigerian dish
            result = await session.execute(
                select(Dish).where(Dish.name_english == data["nigerian_dish"])
            )
            dish = result.scalar_one_or_none()
            if not dish:
                print(f"  ⚠️  Dish not found: {data['nigerian_dish']}")
                continue

            # Check if pairing already exists
            existing = await session.execute(
                select(EquivalenceMap).where(
                    EquivalenceMap.nigerian_dish_id == dish.id,
                    EquivalenceMap.international_dish_name == data["international_dish_name"],
                )
            )
            if existing.scalar_one_or_none():
                continue

            confidence_map = {
                "strong": EquivalenceConfidence.STRONG,
                "moderate": EquivalenceConfidence.MODERATE,
                "loose": EquivalenceConfidence.LOOSE,
            }

            equiv = EquivalenceMap(
                nigerian_dish_id=dish.id,
                international_dish_name=data["international_dish_name"],
                international_cuisine=data["international_cuisine"],
                similarity_basis=data["similarity_basis"],
                nutritional_comparison=data.get("nutritional_comparison"),
                confidence=confidence_map.get(data.get("confidence", "moderate")),
            )
            session.add(equiv)
            count += 1

        await session.commit()
        print(f"✅ Seeded {count} equivalence pairings")


async def seed_dish_ingredients():
    """Create required dish-ingredient links used by kitchen matching."""
    async with async_session_factory() as session:
        dishes = {
            dish.name_english: dish
            for dish in (await session.execute(select(Dish))).scalars().all()
        }
        ingredients = {
            ingredient.canonical_name: ingredient
            for ingredient in (await session.execute(select(Ingredient))).scalars().all()
        }
        existing = {
            (link.dish_id, link.ingredient_id)
            for link in (await session.execute(select(DishIngredient))).scalars().all()
        }

        count = 0
        for dish_name, ingredient_names in DISH_INGREDIENTS.items():
            dish = dishes.get(dish_name)
            if not dish:
                print(f"  Dish not found for ingredient mapping: {dish_name}")
                continue

            for ingredient_name in ingredient_names:
                ingredient = ingredients.get(ingredient_name)
                if not ingredient:
                    print(f"  Ingredient not found: {ingredient_name}")
                    continue
                key = (dish.id, ingredient.id)
                if key in existing:
                    continue

                session.add(DishIngredient(
                    dish_id=dish.id,
                    ingredient_id=ingredient.id,
                    is_required=True,
                ))
                existing.add(key)
                count += 1

        await session.commit()
        print(f"Seeded {count} dish-ingredient links")


async def main():
    print("🍲 NaijaFood AI — Database Seeder")
    print("=" * 40)

    await create_tables()
    await seed_ingredients()
    await seed_dishes()
    await seed_dish_ingredients()
    await seed_equivalences()

    print("=" * 40)
    print("🎉 Seeding complete!")


if __name__ == "__main__":
    asyncio.run(main())
