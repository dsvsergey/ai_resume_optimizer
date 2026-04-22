"""SQLAlchemy implementation of IResumeRepository."""

from app.domain.entities.resume import ResumeEntity
from app.repositories.resume_repo import ResumeRepository as _BaseRepo


def _to_entity(orm_obj) -> ResumeEntity:
    return ResumeEntity(
        id=str(orm_obj.id),
        user_id=str(orm_obj.user_id),
        title=orm_obj.title,
        original_text=orm_obj.original_text,
        file_url=orm_obj.file_url,
        file_hash=orm_obj.file_hash,
        parsed_data=orm_obj.parsed_data,
        created_at=orm_obj.created_at,
        updated_at=orm_obj.updated_at,
    )


class SQLAlchemyResumeRepo:
    """Implements IResumeRepository using the existing SQLAlchemy BaseRepository."""

    def __init__(self, session):
        self._repo = _BaseRepo(session)

    async def get(self, id: str) -> ResumeEntity | None:
        obj = await self._repo.get(id)
        return _to_entity(obj) if obj else None

    async def get_by_hash(self, file_hash: str) -> ResumeEntity | None:
        obj = await self._repo.get_by_hash(file_hash)
        return _to_entity(obj) if obj else None

    async def create(self, data: dict) -> ResumeEntity:
        obj = await self._repo.create(data)
        return _to_entity(obj)

    async def update(self, id: str, data: dict) -> ResumeEntity | None:
        obj = await self._repo.update(id, data)
        return _to_entity(obj) if obj else None

    async def list_by_user(self, user_id: str) -> list[ResumeEntity]:
        objs = await self._repo.list_by_user(user_id)
        return [_to_entity(o) for o in objs]
