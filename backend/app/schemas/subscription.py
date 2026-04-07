from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class SubscriptionOut(BaseModel):
    status: str
    current_period_end: datetime | None

    model_config = ConfigDict(from_attributes=True)
