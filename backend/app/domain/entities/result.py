from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum


class ResultStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ResultEntity:
    id: str
    user_id: str
    resume_id: str
    job_id: str
    status: ResultStatus
    task_id: str | None = None
    match_score: int | None = None
    missing_skills: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    preview_content: str | None = None
    full_content: str | None = None
    cover_letter: str | None = None
    interview_qa: list[dict] = field(default_factory=list)
    error_message: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)

    def is_accessible_for_plan(self, plan: str) -> bool:
        """Domain logic: what is accessible per plan."""
        if plan == "PAID":
            return True
        # FREE plan: only preview (no full rewrite/cover letter/interview QA)
        return self.full_content is None

    def to_preview(self) -> "ResultEntity":
        """Return a copy stripped of paid-plan content."""
        return replace(
            self,
            full_content=None,
            cover_letter=None,
            interview_qa=[],
        )
