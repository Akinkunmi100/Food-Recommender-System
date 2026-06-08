"""Redis caching service for recommendations, dishes, and LLM responses."""

import json
import logging
from typing import Any, Optional

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)

_redis_client: Optional[aioredis.Redis] = None


async def get_redis() -> Optional[aioredis.Redis]:
    """Get or create a Redis connection. Returns None if unavailable."""
    global _redis_client
    if _redis_client is None:
        try:
            _redis_client = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            await _redis_client.ping()
            logger.info("Redis connected successfully")
        except Exception as e:
            logger.warning("Redis unavailable — caching disabled: %s", e)
            _redis_client = None
    return _redis_client


async def cache_get(key: str) -> Optional[Any]:
    """Get a cached value. Returns None on miss or Redis failure."""
    try:
        r = await get_redis()
        if r is None:
            return None
        raw = await r.get(key)
        if raw is None:
            return None
        return json.loads(raw)
    except Exception as e:
        logger.debug("Cache get failed for key '%s': %s", key, e)
        return None


async def cache_set(key: str, value: Any, ttl_seconds: int = 300) -> bool:
    """Cache a value with a TTL. Returns True on success."""
    try:
        r = await get_redis()
        if r is None:
            return False
        await r.setex(key, ttl_seconds, json.dumps(value, default=str))
        return True
    except Exception as e:
        logger.debug("Cache set failed for key '%s': %s", key, e)
        return False


async def cache_delete(key: str) -> bool:
    """Delete a cached value. Returns True on success."""
    try:
        r = await get_redis()
        if r is None:
            return False
        await r.delete(key)
        return True
    except Exception as e:
        logger.debug("Cache delete failed for key '%s': %s", key, e)
        return False


async def cache_delete_pattern(pattern: str) -> int:
    """Delete all keys matching a pattern. Returns number of keys deleted."""
    try:
        r = await get_redis()
        if r is None:
            return 0
        deleted = 0
        batch = []
        async for key in r.scan_iter(match=pattern, count=100):
            batch.append(key)
            if len(batch) >= 100:
                deleted += await r.delete(*batch)
                batch = []
        if batch:
            deleted += await r.delete(*batch)
        return deleted
    except Exception as e:
        logger.debug("Cache delete pattern failed for '%s': %s", pattern, e)
        return 0


# ─── Cache Key Builders ─────────────────────────────────────

def recs_key(user_id: str, meal_slot: str = "any", limit: int = 5) -> str:
    return f"recs:{user_id}:{meal_slot}:{limit}"

def dish_key(dish_id: str) -> str:
    return f"dish:{dish_id}"

def variety_key(user_id: str) -> str:
    return f"variety:{user_id}"

def llm_recipe_key(dish_name: str, region: str) -> str:
    safe = dish_name.lower().replace(" ", "_")
    return f"llm:recipe:{region}:{safe}"

def dish_list_key(region: str = "all", category: str = "all") -> str:
    return f"dishes:{region}:{category}"


# ─── TTLs (seconds) ────────────────────────────────────────
TTL_RECS = 5 * 60           # 5 minutes  — recommendations
TTL_DISH = 30 * 60          # 30 minutes — dish details
TTL_LLM = 60 * 60           # 1 hour     — LLM-generated recipes
TTL_VARIETY = 10 * 60       # 10 minutes — variety scores
TTL_DISH_LIST = 15 * 60     # 15 minutes — dish listings
