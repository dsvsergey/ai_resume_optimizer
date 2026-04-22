"""Async Redis client for caching and session management."""

import json
from typing import Any

import redis.asyncio as aioredis

from app.core.config import settings

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis:
    """Get or create the async Redis connection."""
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.REDIS_URL,
            encoding="utf-8",
            decode_responses=True,
        )
    return _redis


async def cache_set(
    redis: aioredis.Redis,
    key: str,
    value: Any,
    ttl: int | None = None,
) -> None:
    """Store a value in Redis. Serializes dicts/lists to JSON."""
    if isinstance(value, (dict, list)):
        value = json.dumps(value)
    if ttl:
        await redis.setex(key, ttl, value)
    else:
        await redis.set(key, value)


async def cache_get(
    redis: aioredis.Redis,
    key: str,
) -> str | None:
    """Get a value from Redis. Deserializes JSON if possible."""
    raw = await redis.get(key)
    if raw is None:
        return None
    try:
        return json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return str(raw)


async def cache_delete(redis: aioredis.Redis, key: str) -> None:
    """Delete a key from Redis."""
    await redis.delete(key)
