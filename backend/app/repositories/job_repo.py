from typing import Sequence

from sqlalchemy import select

from app.models.job import Job
from app.repositories.base import BaseRepository


class JobRepository(BaseRepository[Job]):
    def __init__(self, session):
        super().__init__(Job, session)

    async def get_by_hash(self, job_text_hash: str) -> Job | None:
        """Find a job by its text hash (for deduplication / caching)."""
        stmt = select(Job).where(Job.job_text_hash == job_text_hash)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_user(
        self, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> Sequence[Job]:
        """List all jobs for a specific user."""
        return await self.list(user_id=user_id, limit=limit, offset=offset)
