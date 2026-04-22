"""SQLAlchemy implementation of IUserRepository."""

from app.domain.entities.user import PlanEnum, UserEntity
from app.models.user import User
from app.repositories.base import BaseRepository


def _to_entity(orm_obj) -> UserEntity:
    plan = orm_obj.plan
    if hasattr(plan, "value"):
        plan = PlanEnum(plan.value)
    else:
        plan = PlanEnum(plan)

    return UserEntity(
        id=str(orm_obj.id),
        email=orm_obj.email,
        plan=plan,
        name=orm_obj.name,
        avatar_url=orm_obj.avatar_url,
        google_id=orm_obj.google_id,
        created_at=orm_obj.created_at,
        updated_at=orm_obj.updated_at,
    )


class SQLAlchemyUserRepo:
    """Implements IUserRepository using the existing SQLAlchemy BaseRepository."""

    def __init__(self, session):
        self._repo = BaseRepository(User, session)

    async def get(self, id: str) -> UserEntity | None:
        obj = await self._repo.get(id)
        return _to_entity(obj) if obj else None

    async def get_by_email(self, email: str) -> UserEntity | None:
        obj = await self._repo.get_by("email", email)
        return _to_entity(obj) if obj else None

    async def get_by_google_id(self, google_id: str) -> UserEntity | None:
        obj = await self._repo.get_by("google_id", google_id)
        return _to_entity(obj) if obj else None

    async def create(self, data: dict) -> UserEntity:
        obj = await self._repo.create(data)
        return _to_entity(obj)

    async def update(self, id: str, data: dict) -> UserEntity | None:
        obj = await self._repo.update(id, data)
        return _to_entity(obj) if obj else None
