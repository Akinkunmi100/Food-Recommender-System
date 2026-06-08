"""
Collaborative filtering service — Layer 5 of the recommendation pipeline.

Uses item-based collaborative filtering:
  1. Build a user-dish interaction matrix
  2. Compute dish-dish similarity from co-interaction patterns
  3. Recommend dishes that similar users have enjoyed

Falls back gracefully when insufficient data exists (cold start).
"""

import math
from collections import defaultdict
from typing import Dict, List, Set, Tuple
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meal_history import MealHistory
from app.models.dish import Dish
from app.models.enums import InteractionType


async def build_interaction_matrix(
    db: AsyncSession,
) -> Dict[UUID, Dict[UUID, float]]:
    """
    Build user→dish interaction matrix with weighted scores.

    Weights: cooked=3, rated=2, saved=1.5, viewed=0.5, skipped=-1
    """
    weight_map = {
        InteractionType.COOKED: 3.0,
        InteractionType.RATED: 2.0,
        InteractionType.SAVED: 1.5,
        InteractionType.VIEWED: 0.5,
        InteractionType.SKIPPED: -1.0,
    }

    result = await db.execute(
        select(
            MealHistory.user_id,
            MealHistory.dish_id,
            MealHistory.interaction_type,
            MealHistory.rating,
        )
    )
    rows = result.all()

    matrix: Dict[UUID, Dict[UUID, float]] = defaultdict(lambda: defaultdict(float))

    for user_id, dish_id, interaction_type, rating in rows:
        base = weight_map.get(interaction_type, 0.5)
        # Boost/penalize by rating if available
        if rating is not None:
            base *= (rating / 3.0)  # normalize 1-5 → 0.33-1.67
        matrix[user_id][dish_id] += base

    return dict(matrix)


def cosine_similarity(vec_a: Dict[UUID, float], vec_b: Dict[UUID, float]) -> float:
    """Compute cosine similarity between two sparse user vectors."""
    common_keys = set(vec_a.keys()) & set(vec_b.keys())
    if not common_keys:
        return 0.0

    dot = sum(vec_a[k] * vec_b[k] for k in common_keys)
    norm_a = math.sqrt(sum(v ** 2 for v in vec_a.values()))
    norm_b = math.sqrt(sum(v ** 2 for v in vec_b.values()))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)


def find_similar_users(
    matrix: Dict[UUID, Dict[UUID, float]],
    target_user: UUID,
    top_k: int = 10,
) -> List[Tuple[UUID, float]]:
    """Find the top-K most similar users by cosine similarity."""
    if target_user not in matrix:
        return []

    target_vec = matrix[target_user]
    similarities = []

    for user_id, user_vec in matrix.items():
        if user_id == target_user:
            continue
        sim = cosine_similarity(target_vec, user_vec)
        if sim > 0.1:  # threshold: ignore very weak correlations
            similarities.append((user_id, sim))

    similarities.sort(key=lambda x: x[1], reverse=True)
    return similarities[:top_k]


def get_collaborative_recommendations(
    matrix: Dict[UUID, Dict[UUID, float]],
    target_user: UUID,
    already_tried: Set[UUID],
    top_k: int = 10,
) -> List[Tuple[UUID, float]]:
    """
    Generate dish recommendations from similar users' preferences.

    Returns (dish_id, predicted_score) pairs for dishes the user hasn't tried.
    """
    similar_users = find_similar_users(matrix, target_user)

    if not similar_users:
        return []

    # Weighted aggregation of similar users' dish scores
    dish_scores: Dict[UUID, float] = defaultdict(float)
    dish_weights: Dict[UUID, float] = defaultdict(float)

    for user_id, similarity in similar_users:
        for dish_id, score in matrix[user_id].items():
            if dish_id in already_tried:
                continue
            dish_scores[dish_id] += similarity * score
            dish_weights[dish_id] += similarity

    # Normalize by total weight
    recommendations = []
    for dish_id in dish_scores:
        if dish_weights[dish_id] > 0:
            normalized = dish_scores[dish_id] / dish_weights[dish_id]
            recommendations.append((dish_id, normalized))

    recommendations.sort(key=lambda x: x[1], reverse=True)
    return recommendations[:top_k]


async def get_cf_scores(
    db: AsyncSession,
    user_id: UUID,
    candidate_dish_ids: List[UUID],
    already_tried: Set[UUID],
) -> Dict[UUID, float]:
    """
    Get collaborative filtering scores for a list of candidate dishes.

    Returns a dict of dish_id → CF score (0.0-1.0 normalized).
    Used by the main recommendation pipeline as Layer 5.
    """
    matrix = await build_interaction_matrix(db)

    if user_id not in matrix or len(matrix) < 3:
        # Cold start: not enough data for CF
        return {}

    cf_recs = get_collaborative_recommendations(
        matrix, user_id, already_tried, top_k=50
    )

    if not cf_recs:
        return {}

    # Normalize scores to 0-1 range
    max_score = max(score for _, score in cf_recs) if cf_recs else 1.0
    min_score = min(score for _, score in cf_recs) if cf_recs else 0.0
    score_range = max_score - min_score if max_score != min_score else 1.0

    cf_scores = {}
    for dish_id, score in cf_recs:
        if dish_id in {d for d in candidate_dish_ids}:
            cf_scores[dish_id] = (score - min_score) / score_range

    return cf_scores
