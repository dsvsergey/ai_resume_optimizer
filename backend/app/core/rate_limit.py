"""Redis-based rate limiter for free plan users."""

import redis.asyncio as aioredis
from fastapi import HTTPException, status

from app.models.user import PlanEnum

DAILY_LIMIT_FREE = 3


async def check_rate_limit(
    user_id: str,
    user_plan: PlanEnum,
    redis: aioredis.Redis,
) -> None:
    """
    Check if user has exceeded their daily request limit.
    Free plan: 3 requests/day. Paid plan: unlimited.
    """
    if user_plan == PlanEnum.PAID:
        return

    import datetime

    today = datetime.date.today().isoformat()
    key = f"rate:{user_id}:{today}"

    count = await redis.incr(key)
    if count == 1:
        await redis.expire(key, 86400)  # 24 hours

    if count > DAILY_LIMIT_FREE:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "error": "Daily limit reached",
                "limit": DAILY_LIMIT_FREE,
                "upgrade_url": "/billing",
            },
        )


async def get_usage_count(
    user_id: str,
    redis: aioredis.Redis,
) -> int:
    """Get the current day's usage count for a user."""
    import datetime

    today = datetime.date.today().isoformat()
    key = f"rate:{user_id}:{today}"
    count = await redis.get(key)
    return int(count) if count else 0
