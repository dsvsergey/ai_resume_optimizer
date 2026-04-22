from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class PlanEnum(str, Enum):
    FREE = "FREE"
    PAID = "PAID"


@dataclass
class UserEntity:
    id: str
    email: str
    plan: PlanEnum
    name: str | None = None
    avatar_url: str | None = None
    google_id: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
