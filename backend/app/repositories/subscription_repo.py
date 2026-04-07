from app.models.subscription import Subscription
from app.repositories.base import BaseRepository


class SubscriptionRepository(BaseRepository[Subscription]):
    def __init__(self, session):
        super().__init__(Subscription, session)

    async def upsert(self, user_id: str, data: dict) -> Subscription:
        """
        Insert or update a subscription for a user.
        Since user_id is unique, this is effectively an upsert.
        """
        existing = await self.get_by("user_id", user_id)
        if existing is None:
            data["user_id"] = user_id
            return await self.create(data)
        else:
            for key, value in data.items():
                setattr(existing, key, value)
            self.session.add(existing)
            await self.session.flush()
            await self.session.refresh(existing)
            return existing

    async def get_by_user(self, user_id: str) -> Subscription | None:
        """Get subscription for a specific user."""
        return await self.get_by("user_id", user_id)
