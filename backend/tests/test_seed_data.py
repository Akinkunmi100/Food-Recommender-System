"""Regression tests for data needed by kitchen matching."""

from scripts.seed_dish_ingredients import DISH_INGREDIENTS
from scripts.seed_dishes_part1 import DISHES_PART1
from scripts.seed_dishes_part2 import DISHES_PART2
from scripts.seed_ingredients import INGREDIENTS_DATA


def test_dish_ingredient_mappings_reference_seeded_data():
    dish_names = {
        dish["name_english"]
        for dish in DISHES_PART1 + DISHES_PART2
    }
    ingredient_names = {
        ingredient["canonical_name"]
        for ingredient in INGREDIENTS_DATA
    }

    assert set(DISH_INGREDIENTS).issubset(dish_names)
    assert {
        ingredient
        for ingredients in DISH_INGREDIENTS.values()
        for ingredient in ingredients
    }.issubset(ingredient_names)


def test_kitchen_matching_has_broad_seed_coverage():
    seeded_dish_count = len(DISHES_PART1) + len(DISHES_PART2)

    assert len(DISH_INGREDIENTS) >= seeded_dish_count // 2
