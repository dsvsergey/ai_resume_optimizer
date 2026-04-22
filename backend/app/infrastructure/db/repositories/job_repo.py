"""SQLAlchemy implementation of IJobRepository."""

from app.domain.entities.job import JobEntity
from app.repositories.job_repo import JobRepository as _BaseRepo


def _to_entity(orm_obj) -> JobEntity:
    return JobEntity(
        id=str(orm_obj.id),
        user_id=str(orm_obj.user_id),
        job_text=orm_obj.job_text,
        job_text_hash=orm_obj.job_text_hash,
        company_name=orm_obj.company_name,
        requirements=orm_obj.requirements,
        created_at=orm_obj.created_at,
    )


class SQLAlchemyJobRepo:
    """Implements IJobRepository using the existing SQLAlchemy BaseRepository."""

    def __init__(self, session):
        self._repo = _BaseRepo(session)

    async def get(self, id: str) -> JobEntity | None:
        obj = await self._repo.get(id)
        return _to_entity(obj) if obj else None

    async def get_by_hash(self, job_text_hash: str) -> JobEntity | None:
        obj = await self._repo.get_by_hash(job_text_hash)
        return _to_entity(obj) if obj else None

    async def create(self, data: dict) -> JobEntity:
        obj = await self._repo.create(data)
        return _to_entity(obj)

    async def update(self, id: str, data: dict) -> JobEntity | None:
        obj = await self._repo.update(id, data)
        return _to_entity(obj) if obj else None
