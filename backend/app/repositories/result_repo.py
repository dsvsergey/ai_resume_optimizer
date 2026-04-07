from sqlalchemy import select

from app.models.result import Result, ResultStatus
from app.repositories.base import BaseRepository


class ResultRepository(BaseRepository[Result]):
    def __init__(self, session):
        super().__init__(Result, session)

    async def get_by_task_id(self, task_id: str) -> Result | None:
        """Find a result by its ARQ task_id."""
        stmt = select(Result).where(Result.task_id == task_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_resume_and_job(
        self, resume_id: str, job_id: str
    ) -> Result | None:
        """
        Find a completed result for a given resume+job pair (deduplication).
        Only returns results with status=completed.
        """
        stmt = (
            select(Result)
            .where(
                Result.resume_id == resume_id,
                Result.job_id == job_id,
                Result.status == ResultStatus.COMPLETED,
            )
            .order_by(Result.created_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_user(
        self, user_id: str, *, limit: int = 50, offset: int = 0
    ):
        """List all results for a specific user."""
        return await self.list(user_id=user_id, limit=limit, offset=offset)
