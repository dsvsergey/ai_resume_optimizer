"""ReviewerAgent — QA check on generated content; may enrich improvements."""

from __future__ import annotations

from pydantic import BaseModel

from app.agents.base import AgentContext, BaseAgent
from app.ai_module.client import call_llm_structured
from app.ai_module.router import UserPlan


REVIEW_PROMPT = """\
Review the optimized resume and provide a quality assessment.
Return ONLY valid JSON:
{{
  "quality_score": 0-100,
  "strengths": ["..."],
  "suggestions": ["..."],
  "approved": true
}}

Original resume:
{original}

Optimized resume:
{optimized}

Job requirements:
{requirements}
"""


class _ReviewResult(BaseModel):
    quality_score: int
    strengths: list[str]
    suggestions: list[str]
    approved: bool


class ReviewerAgent(BaseAgent):
    name = "reviewer"

    async def run(self, ctx: AgentContext) -> AgentContext:
        # Only runs for PAID plan with generated content
        if ctx.plan == UserPlan.FREE or not ctx.optimized_content:
            return ctx

        prompt = REVIEW_PROMPT.format(
            original=(ctx.resume.original_text or "")[:2000],
            optimized=ctx.optimized_content[:2000],
            requirements=str(ctx.job_requirements),
        )

        review = await call_llm_structured(
            model="openai/gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            schema=_ReviewResult,
            max_tokens=600,
        )

        ctx.review_feedback = review.model_dump()

        # Low quality: prepend suggestions to improvements list
        if not review.approved and review.quality_score < 60:
            ctx.improvements = review.suggestions + ctx.improvements

        return ctx
