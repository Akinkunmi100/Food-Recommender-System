"""
Ingredient embedding service — semantic search via sentence-transformers + pgvector.

Generates dense vector embeddings for ingredients and dishes,
enabling fuzzy matching (e.g., "scotch bonnet" ≈ "ata rodo" ≈ "habanero").
"""

import os
from typing import List, Dict
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dish import Dish
from app.models.ingredient import Ingredient


# Embedding dimension (matches all-MiniLM-L6-v2)
EMBEDDING_DIM = 384
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# Lazy-loaded model
_model = None


def _get_model():
    """Lazy-load embedding model (sentence-transformers or use API)."""
    global _model
    if _model is not None:
        return _model

    try:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL_NAME)
        return _model
    except ImportError:
        # Fallback: use HuggingFace API via httpx
        return None


def _generate_local_embeddings(texts: List[str]) -> List[List[float]]:
    """Generate embeddings using local model."""
    model = _get_model()
    if model is None:
        raise RuntimeError(
            "sentence-transformers not installed. "
            "Install it: pip install sentence-transformers"
        )
    embeddings = model.encode(texts, normalize_embeddings=True)
    return embeddings.tolist()


async def _generate_api_embeddings(texts: List[str]) -> List[List[float]]:
    """Fallback: generate embeddings via HuggingFace API."""
    import httpx

    hf_key = os.getenv("HUGGINGFACE_API_KEY", "")
    if not hf_key:
        raise RuntimeError("No HF_API_KEY set and sentence-transformers not installed")

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"https://api-inference.huggingface.co/pipeline/feature-extraction/{MODEL_NAME}",
            headers={"Authorization": f"Bearer {hf_key}"},
            json={"inputs": texts, "options": {"wait_for_model": True}},
        )
        response.raise_for_status()
        return response.json()


async def generate_embeddings(texts: List[str]) -> List[List[float]]:
    """Generate embeddings — local model preferred, API fallback."""
    model = _get_model()
    if model is not None:
        return _generate_local_embeddings(texts)
    return await _generate_api_embeddings(texts)


def build_ingredient_text(ingredient: Dict) -> str:
    """Build rich text representation for embedding."""
    parts = [ingredient.get("canonical_name", "")]
    for syn in ingredient.get("synonyms", []):
        parts.append(syn)
    for field in ["yoruba_name", "igbo_name", "hausa_name"]:
        if ingredient.get(field):
            parts.append(ingredient[field])
    if ingredient.get("category"):
        parts.append(str(ingredient["category"]))
    return " | ".join(filter(None, parts))


def build_dish_text(dish: Dict) -> str:
    """Build rich text representation for dish embedding."""
    parts = [dish.get("name_english", "")]
    for field in ["name_yoruba", "name_igbo", "name_hausa"]:
        if dish.get(field):
            parts.append(dish[field])
    if dish.get("description"):
        parts.append(dish["description"])
    if dish.get("region"):
        parts.append(str(dish["region"]))
    if dish.get("base_category"):
        parts.append(str(dish["base_category"]))
    return " | ".join(filter(None, parts))


async def embed_all_ingredients(db: AsyncSession) -> int:
    """Generate and store embeddings for all ingredients."""
    result = await db.execute(select(Ingredient))
    ingredients = result.scalars().all()

    if not ingredients:
        return 0

    texts = []
    for ing in ingredients:
        text_repr = build_ingredient_text({
            "canonical_name": ing.canonical_name,
            "synonyms": ing.synonyms or [],
            "yoruba_name": ing.yoruba_name,
            "igbo_name": ing.igbo_name,
            "hausa_name": ing.hausa_name,
            "category": ing.category.value if ing.category else "",
        })
        texts.append(text_repr)

    embeddings = await generate_embeddings(texts)

    for ing, emb in zip(ingredients, embeddings):
        ing.embedding = emb

    await db.flush()
    return len(ingredients)


async def embed_all_dishes(db: AsyncSession) -> int:
    """Generate and store embeddings for all dishes."""
    result = await db.execute(select(Dish))
    dishes = result.scalars().all()

    if not dishes:
        return 0

    texts = []
    for dish in dishes:
        text_repr = build_dish_text({
            "name_english": dish.name_english,
            "name_yoruba": getattr(dish, "name_yoruba", None),
            "name_igbo": getattr(dish, "name_igbo", None),
            "name_hausa": getattr(dish, "name_hausa", None),
            "description": dish.description,
            "region": dish.region.value if dish.region else "",
            "base_category": dish.base_category.value if dish.base_category else "",
        })
        texts.append(text_repr)

    embeddings = await generate_embeddings(texts)

    for dish, emb in zip(dishes, embeddings):
        dish.embedding = emb

    await db.flush()
    return len(dishes)


async def semantic_ingredient_search(
    db: AsyncSession,
    query: str,
    limit: int = 10,
) -> List[Dict]:
    """
    Semantic search for ingredients using vector similarity.

    Handles queries like "hot pepper", "ata rodo", "scotch bonnet"
    and finds the closest matches.
    """
    query_embedding = await generate_embeddings([query])
    embedding_str = str(query_embedding[0])

    result = await db.execute(
        text(
            """
            SELECT id, canonical_name, synonyms, category,
                   1 - (embedding <=> :embedding::vector) AS similarity
            FROM ingredients
            WHERE embedding IS NOT NULL
            ORDER BY embedding <=> :embedding::vector
            LIMIT :limit
            """
        ).bindparams(embedding=embedding_str, limit=limit)
    )

    return [
        {
            "id": str(row.id),
            "canonical_name": row.canonical_name,
            "synonyms": row.synonyms,
            "category": row.category,
            "similarity": round(float(row.similarity), 4),
        }
        for row in result.all()
    ]


async def find_similar_dishes(
    db: AsyncSession,
    dish_id: UUID,
    limit: int = 5,
) -> List[Dict]:
    """Find dishes semantically similar to a given dish (for 'Same Soul' suggestions)."""
    source = await db.execute(select(Dish).where(Dish.id == dish_id))
    dish = source.scalar_one_or_none()

    if not dish or dish.embedding is None:
        return []

    embedding_str = str(list(dish.embedding))

    result = await db.execute(
        text(
            """
            SELECT id, name_english, region, base_category,
                   1 - (embedding <=> :embedding::vector) AS similarity
            FROM dishes
            WHERE id != :dish_id AND embedding IS NOT NULL
            ORDER BY embedding <=> :embedding::vector
            LIMIT :limit
            """
        ).bindparams(embedding=embedding_str, dish_id=str(dish_id), limit=limit)
    )

    return [
        {
            "id": str(row.id),
            "name_english": row.name_english,
            "region": row.region,
            "base_category": row.base_category,
            "similarity": round(float(row.similarity), 4),
        }
        for row in result.all()
    ]
