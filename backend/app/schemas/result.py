from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class ResultOut(BaseModel):
    id: UUID
    status: str
    match_score: int | None
    missing_skills: list[str] | None
    improvements: list[str] | None
    preview_content: str | None
    full_content: str | None
    cover_letter: str | None
    interview_qa: list[dict] | None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class TaskStatusOut(BaseModel):
    task_id: str
    status: str  # pending | processing | completed | failed
    result_id: UUID | None = None
    error: str | None = None


class OptimizeRequest(BaseModel):
    resume_id: UUID
    job_id: UUID
    session_id: str
