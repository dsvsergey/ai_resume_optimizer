from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ResumeCreate(BaseModel):
    title: str


class ParsedResumeData(BaseModel):
    name: str | None = None
    skills: list[str] = Field(default_factory=list)
    experience: list[dict] = Field(default_factory=list)
    # Each experience dict: { title, company, duration, description }
    education: list[dict] = Field(default_factory=list)
    # Each education dict: { degree, institution, year }


class ResumeOut(BaseModel):
    id: UUID
    title: str
    file_url: str | None
    file_hash: str | None
    parsed_data: dict | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
