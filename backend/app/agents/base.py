"""Base classes for the multi-agent pipeline."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from app.ai_module.router import UserPlan
from app.domain.entities.resume import ResumeEntity
from app.domain.entities.job import JobEntity


@dataclass
class AgentContext:
    """Shared mutable state passed through the agent pipeline."""

    user_id: str
    plan: UserPlan
    resume: ResumeEntity
    job: JobEntity
    result_id: str

    # Populated by AnalyzerAgent
    parsed_resume: dict | None = None
    job_requirements: dict | None = None
    gap_analysis: dict | None = None
    match_score: int | None = None
    missing_skills: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)

    # Populated by WriterAgent
    optimized_content: str | None = None
    cover_letter: str | None = None
    interview_qa: list[dict] | None = None

    # Populated by ReviewerAgent
    review_feedback: dict | None = None


class BaseAgent(ABC):
    name: str = "base"

    @abstractmethod
    async def run(self, ctx: AgentContext) -> AgentContext:
        """Execute the agent's task and return the updated context."""
        ...

    async def __call__(self, ctx: AgentContext) -> AgentContext:
        return await self.run(ctx)
