"""SQLAlchemy implementation of ISubscriptionRepository."""

from app.repositories.subscription_repo import SubscriptionRepository as _BaseRepo


class SQLAlchemySubscriptionRepo:
    """Implements ISubscriptionRepository using the existing SQLAlchemy BaseRepository."""

    def __init__(self, session):
        self._repo = _BaseRepo(session)

    async def get_by_user(self, user_id: str) -> dict | None:
        obj = await self._repo.get_by_user(user_id)
        if obj is None:
            return None
        return {
            "id": str(obj.id),
            "user_id": str(obj.user_id),
            "stripe_customer_id": getattr(obj, "stripe_customer_id", None),
            "stripe_subscription_id": getattr(obj, "stripe_subscription_id", None),
            "status": getattr(obj, "status", None),
        }

    async def create(self, data: dict) -> dict:
        obj = await self._repo.create(data)
        return {"id": str(obj.id), "user_id": str(obj.user_id)}

    async def update(self, id: str, data: dict) -> dict | None:
        obj = await self._repo.update(id, data)
        return {"id": str(obj.id)} if obj else None
