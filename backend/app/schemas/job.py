from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    company_name: str | None = None
    job_text: str = Field(min_length=50)


class JobOut(BaseModel):
    id: UUID
    company_name: str | None
    requirements: dict | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
