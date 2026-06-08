"""Unit tests for the recommendation engine scoring logic."""

import pytest
from app.services.variety_score_service import calculate_variety_score
from app.services.repetition_detection import check_dish_repetition


@pytest.mark.asyncio
async def test_variety_score_empty_history():
    """New users should get a baseline variety score."""
    score = await calculate_variety_score(user_id="test-user", history=[])
    assert 0 <= score <= 100


@pytest.mark.asyncio
async def test_variety_score_with_diverse_history():
    """A user who eats different dishes should score higher than one who repeats."""
    diverse_history = [
        {"dish_name": f"Dish {i}", "region": f"region_{i % 6}", "category": f"cat_{i % 5}"}
        for i in range(20)
    ]
    score_diverse = await calculate_variety_score(user_id="diverse-user", history=diverse_history)

    repeating_history = [
        {"dish_name": "Jollof Rice", "region": "yoruba", "category": "rice_dish"}
        for _ in range(20)
    ]
    score_repeat = await calculate_variety_score(user_id="repeat-user", history=repeating_history)

    assert score_diverse > score_repeat


@pytest.mark.asyncio
async def test_repetition_detection_no_flags():
    """Normal varied eating should not trigger repetition flags."""
    history = [
        {"dish_name": "Egusi Soup", "category": "soup", "method": "boiling"},
        {"dish_name": "Jollof Rice", "category": "rice_dish", "method": "one-pot"},
        {"dish_name": "Suya", "category": "protein", "method": "grilling"},
    ]
    flags = await check_dish_repetition(user_id="test-user", history=history)
    assert len(flags) == 0


@pytest.mark.asyncio
async def test_repetition_detection_dish_flag():
    """Same dish eaten 3+ times per week should trigger a flag."""
    history = [
        {"dish_name": "Jollof Rice", "category": "rice_dish", "method": "one-pot"},
        {"dish_name": "Jollof Rice", "category": "rice_dish", "method": "one-pot"},
        {"dish_name": "Jollof Rice", "category": "rice_dish", "method": "one-pot"},
    ]
    flags = await check_dish_repetition(user_id="test-user", history=history)
    dish_flags = [f for f in flags if f.get("type") == "dish"]
    assert len(dish_flags) > 0
