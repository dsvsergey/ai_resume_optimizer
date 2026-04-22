"""Usage tracking — thin wrapper around rate_limit helpers for billing context."""

from __future__ import annotations

import datetime

import redis.asyncio as aioredis

from app.core.rate_limit import DAILY_LIMIT_FREE, get_usage_count
from app.billing_module.plans import Plan, PLAN_CONFIG


async def get_billing_status(
    user_id: str,
    plan: str,
    redis: aioredis.Redis,
) -> dict:
    """
    Return usage information used by GET /billing/status.

    Returns:
        {
            "plan": "FREE" | "PAID",
            "daily_requests_used": int,
            "daily_requests_limit": 3 | null,
        }
    """
    current_plan = Plan(plan)
    config = PLAN_CONFIG[current_plan]

    used = await get_usage_count(user_id, redis)

    return {
        "plan": plan,
        "daily_requests_used": used,
        "daily_requests_limit": config["daily_requests"],
    }
