from typing import Any, Generic, Sequence, TypeVar

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """Generic async CRUD repository."""

    def __init__(self, model: type[ModelT], session: AsyncSession):
        self.model = model
        self.session = session

    async def get(self, id: str) -> ModelT | None:
        """Get a single record by ID."""
        return await self.session.get(self.model, id)

    async def get_by(self, field: str, value: Any) -> ModelT | None:
        """Get a single record by an arbitrary field."""
        stmt = select(self.model).where(getattr(self.model, field) == value)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, data: dict) -> ModelT:
        """Create a new record from a dict."""
        instance = self.model(**data)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def update(self, id: str, data: dict) -> ModelT | None:
        """Update an existing record by ID. Returns updated instance or None."""
        instance = await self.get(id)
        if instance is None:
            return None
        for key, value in data.items():
            setattr(instance, key, value)
        self.session.add(instance)
        await self.session.flush()
        await self.session.refresh(instance)
        return instance

    async def delete(self, id: str) -> bool:
        """Delete a record by ID. Returns True if deleted."""
        instance = await self.get(id)
        if instance is None:
            return False
        await self.session.delete(instance)
        await self.session.flush()
        return True

    async def list(
        self,
        user_id: str | None = None,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[ModelT]:
        """List records, optionally filtered by user_id, with pagination."""
        stmt = select(self.model).limit(limit).offset(offset)
        if user_id is not None:
            stmt = stmt.where(self.model.user_id == user_id)
        stmt = stmt.order_by(self.model.created_at.desc())  # type: ignore[attr-defined]
        result = await self.session.execute(stmt)
        return result.scalars().all()
