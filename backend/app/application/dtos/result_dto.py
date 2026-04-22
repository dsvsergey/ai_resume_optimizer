"""DTOs for result-related use case outputs."""

from dataclasses import dataclass, field


@dataclass
class ResultDTO:
    result_id: str
    match_score: int | None
    missing_skills: list[str]
    improvements: list[str]
    preview_content: str | None
    # None for FREE plan or incomplete tasks
    full_content: str | None = None
    cover_letter: str | None = None
    interview_qa: list[dict] = field(default_factory=list)
    upgrade_required: bool = False
