"""ARQ worker — runs the multi-agent AI optimization pipeline.

Usage:
    python -m arq app.workers.ai_worker.WorkerSettings
"""

from __future__ import annotations

import json

from arq.connections import RedisSettings

from app.core.config import settings


async def enqueue_optimize_task(result_id: str, user_plan: str) -> None:
    """Enqueue an optimize_resume_task via ARQ. Used by OptimizeResumeUseCase."""
    from arq import create_pool

    try:
        pool = await create_pool(RedisSettings.from_dsn(settings.REDIS_URL))
        await pool.enqueue_job("optimize_resume_task", result_id, user_plan)
    except Exception:
        # In dev mode without a running worker the task stays pending.
        pass


async def optimize_resume_task(ctx: dict, result_id: str, user_plan: str) -> dict:
    """
    ARQ task entry point — wires deps and delegates to AgentOrchestrator.
    """
    from app.agents.base import AgentContext
    from app.agents.orchestrator import AgentOrchestrator
    from app.ai_module.optimizer import generate_preview
    from app.ai_module.router import UserPlan
    from app.domain.entities.result import ResultStatus
    from app.domain.services.deduplication import result_cache_key
    from app.infrastructure.cache.redis_cache import RedisCacheService
    from app.infrastructure.db.repositories.job_repo import SQLAlchemyJobRepo
    from app.infrastructure.db.repositories.result_repo import SQLAlchemyResultRepo
    from app.infrastructure.db.repositories.resume_repo import SQLAlchemyResumeRepo

    db = ctx["db"]
    redis = ctx.get("redis")
    cache = RedisCacheService(redis) if redis else _NullCache()

    result_repo = SQLAlchemyResultRepo(db)
    resume_repo = SQLAlchemyResumeRepo(db)
    job_repo = SQLAlchemyJobRepo(db)

    plan = UserPlan(user_plan)

    result = await result_repo.get(result_id)
    if result is None:
        raise ValueError(f"Result {result_id} not found")

    resume = await resume_repo.get(str(result.resume_id))
    job = await job_repo.get(str(result.job_id))

    if resume is None or job is None:
        raise ValueError(f"Resume or job not found for result {result_id}")

    await result_repo.update(result_id, {"status": "processing"})

    try:
        # Check deduplication cache
        if resume.file_hash and job.job_text_hash:
            cache_key = result_cache_key(resume.file_hash, job.job_text_hash)
            cached = await cache.get(cache_key)
            if cached:
                cached_data = json.loads(cached)
                await result_repo.update(result_id, {
                    "status": ResultStatus.COMPLETED.value,
                    **cached_data,
                })
                return cached_data

        # Run multi-agent pipeline
        agent_ctx = AgentContext(
            user_id=str(result.user_id),
            plan=plan,
            resume=resume,
            job=job,
            result_id=result_id,
        )
        orchestrator = AgentOrchestrator()
        agent_ctx = await orchestrator.run(agent_ctx)

        # Build final result
        preview = generate_preview(agent_ctx.optimized_content or (resume.original_text or ""))
        final_result = {
            "match_score": agent_ctx.match_score,
            "missing_skills": agent_ctx.missing_skills,
            "improvements": agent_ctx.improvements,
            "preview_content": preview,
            "full_content": agent_ctx.optimized_content,
            "cover_letter": agent_ctx.cover_letter,
            "interview_qa": agent_ctx.interview_qa,
        }

        await result_repo.update(result_id, {
            "status": ResultStatus.COMPLETED.value,
            **final_result,
        })

        # Cache for deduplication (7 days)
        if resume.file_hash and job.job_text_hash:
            await cache.set(
                result_cache_key(resume.file_hash, job.job_text_hash),
                json.dumps(final_result),
                ttl=7 * 86400,
            )

        return final_result

    except Exception as exc:
        await result_repo.update(result_id, {
            "status": ResultStatus.FAILED.value,
            "error_message": str(exc),
        })
        raise


class _NullCache:
    """No-op cache used when Redis is unavailable (e.g. isolated unit tests)."""

    async def get(self, key: str) -> str | None:
        return None

    async def set(self, key: str, value: str, ttl: int | None = None) -> None:
        pass

    async def delete(self, key: str) -> None:
        pass

    async def increment(self, key: str) -> int:
        return 0

    async def expire(self, key: str, ttl: int) -> None:
        pass


class WorkerSettings:
    """ARQ worker configuration."""

    functions = [optimize_resume_task]
    redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)

    @staticmethod
    async def on_startup(ctx: dict):
        from app.core.database import async_session_factory

        ctx["session_factory"] = async_session_factory

    @staticmethod
    async def on_shutdown(ctx: dict):
        pass

    @staticmethod
    async def on_job_start(ctx: dict):
        from app.core.cache import get_redis

        session_factory = ctx.get("session_factory")
        if session_factory:
            ctx["db"] = session_factory()

        ctx["redis"] = await get_redis()

    @staticmethod
    async def on_job_end(ctx: dict):
        db = ctx.get("db")
        if db:
            await db.close()
