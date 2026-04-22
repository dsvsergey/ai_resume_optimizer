"""RedisCacheService — implements ICacheService using redis.asyncio."""

import redis.asyncio as aioredis


class RedisCacheService:
    """
    Wraps the raw Redis client and implements ICacheService.
    Application/domain code depends only on ICacheService — never on Redis directly.
    """

    def __init__(self, redis: aioredis.Redis):
        self._redis = redis

    async def get(self, key: str) -> str | None:
        return await self._redis.get(key)

    async def set(self, key: str, value: str, ttl: int | None = None) -> None:
        if ttl:
            await self._redis.setex(key, ttl, value)
        else:
            await self._redis.set(key, value)

    async def delete(self, key: str) -> None:
        await self._redis.delete(key)

    async def increment(self, key: str) -> int:
        return await self._redis.incr(key)

    async def expire(self, key: str, ttl: int) -> None:
        await self._redis.expire(key, ttl)
