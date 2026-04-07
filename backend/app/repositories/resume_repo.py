from typing import Sequence

from sqlalchemy import select

from app.models.resume import Resume
from app.repositories.base import BaseRepository


class ResumeRepository(BaseRepository[Resume]):
    def __init__(self, session):
        super().__init__(Resume, session)

    async def get_by_hash(self, file_hash: str) -> Resume | None:
        """Find a resume by its file hash (for deduplication / caching)."""
        stmt = select(Resume).where(Resume.file_hash == file_hash)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_user(
        self, user_id: str, *, limit: int = 50, offset: int = 0
    ) -> Sequence[Resume]:
        """List all resumes for a specific user."""
        return await self.list(user_id=user_id, limit=limit, offset=offset)
