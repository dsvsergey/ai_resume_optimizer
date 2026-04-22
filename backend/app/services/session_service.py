"""Redis-based wizard session management.

Maintains state between upload → job → optimize → export steps.
TTL: 24 hours.
"""

import json
import uuid
from typing import Literal

import redis.asyncio as aioredis
from pydantic import BaseModel

SESSION_TTL = 86400  # 24 hours


class WizardState(BaseModel):
    user_id: str
    step: Literal["upload", "job", "optimize", "export"] = "upload"
    resume_id: str | None = None
    job_id: str | None = None
    result_id: str | None = None


def _session_key(session_id: str) -> str:
    return f"session:{session_id}"


async def create_session(user_id: str, redis: aioredis.Redis) -> str:
    """Create a new wizard session and return its ID."""
    session_id = str(uuid.uuid4())
    state = WizardState(user_id=user_id, step="upload")
    await redis.setex(
        _session_key(session_id),
        SESSION_TTL,
        state.model_dump_json(),
    )
    return session_id


async def get_session(
    session_id: str,
    redis: aioredis.Redis,
) -> WizardState | None:
    """Get wizard state by session ID."""
    raw = await redis.get(_session_key(session_id))
    if raw is None:
        return None
    return WizardState(**json.loads(raw))


async def update_session(
    session_id: str,
    data: dict,
    redis: aioredis.Redis,
) -> WizardState | None:
    """Update fields in an existing session."""
    state = await get_session(session_id, redis)
    if state is None:
        return None
    for key, value in data.items():
        if hasattr(state, key):
            setattr(state, key, value)
    await redis.setex(
        _session_key(session_id),
        SESSION_TTL,
        state.model_dump_json(),
    )
    return state


async def delete_session(
    session_id: str,
    redis: aioredis.Redis,
) -> None:
    """Delete a wizard session."""
    await redis.delete(_session_key(session_id))
