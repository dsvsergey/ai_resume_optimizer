"""FastAPI dependency factories for all Use Cases.

Each function wires up infrastructure adapters and returns a ready-to-use
Use Case instance. Routers import these via Depends().
"""

from fastapi import Depends, HTTPException, status as http_status
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.use_cases.create_job import CreateJobUseCase
from app.application.use_cases.get_result import GetResultUseCase
from app.application.use_cases.optimize_resume import OptimizeResumeUseCase
from app.application.use_cases.upgrade_plan import UpgradePlanUseCase
from app.application.use_cases.upload_resume import UploadResumeUseCase
from app.billing_module.plans import Plan
from app.core.cache import get_redis
from app.core.database import get_db_session
from app.core.security import get_current_user
from app.infrastructure.cache.redis_cache import RedisCacheService
from app.infrastructure.db.repositories.job_repo import SQLAlchemyJobRepo
from app.infrastructure.db.repositories.result_repo import SQLAlchemyResultRepo
from app.infrastructure.db.repositories.resume_repo import SQLAlchemyResumeRepo
from app.models.user import User
from app.services.session_service import create_session, update_session
from app.workers.ai_worker import enqueue_optimize_task


def get_upload_resume_use_case(
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis),
) -> UploadResumeUseCase:
    async def _create_session(user_id: str) -> str:
        return await create_session(user_id, redis)

    return UploadResumeUseCase(
        resume_repo=SQLAlchemyResumeRepo(db),
        cache=RedisCacheService(redis),
        session_creator=_create_session,
    )


def get_create_job_use_case(
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis),
) -> CreateJobUseCase:
    async def _update_session(session_id: str, data: dict) -> None:
        await update_session(session_id, data, redis)

    return CreateJobUseCase(
        job_repo=SQLAlchemyJobRepo(db),
        session_updater=_update_session,
    )


def get_optimize_resume_use_case(
    db: AsyncSession = Depends(get_db_session),
    redis: Redis = Depends(get_redis),
) -> OptimizeResumeUseCase:
    from app.core.rate_limit import check_rate_limit

    async def _rate_limit(user_id: str, plan: str) -> None:
        await check_rate_limit(user_id, plan, redis)

    async def _update_session(session_id: str, data: dict) -> None:
        await update_session(session_id, data, redis)

    return OptimizeResumeUseCase(
        resume_repo=SQLAlchemyResumeRepo(db),
        job_repo=SQLAlchemyJobRepo(db),
        result_repo=SQLAlchemyResultRepo(db),
        task_enqueuer=enqueue_optimize_task,
        session_updater=_update_session,
        rate_limiter=_rate_limit,
    )


def get_result_use_case(
    db: AsyncSession = Depends(get_db_session),
) -> GetResultUseCase:
    return GetResultUseCase(
        result_repo=SQLAlchemyResultRepo(db),
    )


def get_upgrade_plan_use_case(
    db: AsyncSession = Depends(get_db_session),
) -> UpgradePlanUseCase:
    from app.billing_module import stripe_client as _stripe

    class _StripeAdapter:
        async def create_checkout_session(
            self, user_id: str, email: str, return_url: str
        ) -> str:
            # UpgradePlanUseCase.execute() passes user_id/email; billing router
            # calls stripe_client directly with the full User ORM object.
            raise NotImplementedError(
                "Use billing router directly; UpgradePlanUseCase is reserved "
                "for non-HTTP callers that construct their own User object."
            )

    return UpgradePlanUseCase(stripe_client=_StripeAdapter())


async def require_paid_plan(
    current_user: User = Depends(get_current_user),
) -> User:
    """FastAPI dependency — raises HTTP 402 for FREE-plan users."""
    if current_user.plan != Plan.PAID:
        raise HTTPException(
            status_code=http_status.HTTP_402_PAYMENT_REQUIRED,
            detail={"upgrade_required": True, "feature": "paid_plan"},
        )
    return current_user
