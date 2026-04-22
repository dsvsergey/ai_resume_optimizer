"""WriterAgent — generates optimized resume, cover letter, and interview Q&A."""

from __future__ import annotations

from app.agents.base import AgentContext, BaseAgent
from app.ai_module.generators import generate_cover_letter, generate_interview_qa
from app.ai_module.optimizer import rewrite_resume
from app.ai_module.router import UserPlan


class WriterAgent(BaseAgent):
    name = "writer"

    async def run(self, ctx: AgentContext) -> AgentContext:
        if ctx.plan == UserPlan.FREE:
            # FREE plan: skip content generation
            return ctx

        parsed = ctx.parsed_resume or {}
        job_req = ctx.job_requirements or {}

        ctx.optimized_content = await rewrite_resume(
            ctx.resume.original_text or "",
            job_req,
            ctx.missing_skills,
            ctx.plan,
        )

        ctx.cover_letter = await generate_cover_letter(
            candidate_name=parsed.get("name") or "",
            job_title=job_req.get("experience_level") or "",
            company_name=ctx.job.company_name or "",
            skills=parsed.get("skills", []),
            requirements=job_req,
            plan=ctx.plan,
        )

        ctx.interview_qa = await generate_interview_qa(
            requirements=job_req,
            candidate_background=parsed.get("summary") or (ctx.resume.original_text or "")[:500],
            plan=ctx.plan,
        )

        return ctx
