"""OptimizeResumeUseCase — orchestrates async AI optimization start.

Knows only about Ports — not about SQLAlchemy, Redis, or ARQ internals.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from app.domain.entities.result import ResultStatus
from app.domain.ports.repositories import IJobRepository, IResultRepository, IResumeRepository


@dataclass
class OptimizeResumeInput:
    user_id: str
    resume_id: str
    job_id: str
    session_id: str
    user_plan: str


@dataclass
class OptimizeResumeOutput:
    task_id: str
    result_id: str
    deduplicated: bool = False


class OptimizeResumeUseCase:
    """
    1. Verify ownership of resume + job.
    2. Deduplicate: return existing completed result if present.
    3. Create Result record with status=pending.
    4. Enqueue async AI task.
    5. Update wizard session.
    """

    def __init__(
        self,
        resume_repo: IResumeRepository,
        job_repo: IJobRepository,
        result_repo: IResultRepository,
        task_enqueuer,     # async (result_id: str, plan: str) -> None
        session_updater=None,  # async (session_id, data) -> None
        rate_limiter=None,     # async (user_id: str, plan: str) -> None
    ):
        self.resume_repo = resume_repo
        self.job_repo = job_repo
        self.result_repo = result_repo
        self.task_enqueuer = task_enqueuer
        self.session_updater = session_updater
        self.rate_limiter = rate_limiter

    async def execute(self, input: OptimizeResumeInput) -> OptimizeResumeOutput:
        if self.rate_limiter:
            await self.rate_limiter(input.user_id, input.user_plan)

        # Verify ownership
        resume = await self.resume_repo.get(input.resume_id)
        if not resume or str(resume.user_id) != input.user_id:
            raise PermissionError("Resume not found or access denied")

        job = await self.job_repo.get(input.job_id)
        if not job or str(job.user_id) != input.user_id:
            raise PermissionError("Job not found or access denied")

        # Deduplication: reuse any existing completed result
        existing = await self.result_repo.get_by_resume_and_job(
            input.resume_id, input.job_id
        )
        if existing and existing.status == ResultStatus.COMPLETED:
            return OptimizeResumeOutput(
                task_id=existing.task_id or str(existing.id),
                result_id=str(existing.id),
                deduplicated=True,
            )

        # Create pending result
        task_id = str(uuid.uuid4())
        result = await self.result_repo.create({
            "user_id": input.user_id,
            "resume_id": input.resume_id,
            "job_id": input.job_id,
            "task_id": task_id,
            "status": "pending",
        })

        # Update wizard session
        if input.session_id and self.session_updater:
            await self.session_updater(
                input.session_id,
                {"step": "optimize", "result_id": str(result.id)},
            )

        # Enqueue AI worker task
        await self.task_enqueuer(str(result.id), input.user_plan)

        return OptimizeResumeOutput(task_id=task_id, result_id=str(result.id))
