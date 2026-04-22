"""AnalyzerAgent — parses resume and job, computes gap analysis."""

from __future__ import annotations

from app.agents.base import AgentContext, BaseAgent
from app.ai_module.analyzer import analyze_job, perform_gap_analysis
from app.ai_module.parsers import parse_resume_with_llm
from app.ai_module.router import UserPlan
from app.domain.services.matching import find_missing_skills, simple_keyword_match


class AnalyzerAgent(BaseAgent):
    name = "analyzer"

    async def run(self, ctx: AgentContext) -> AgentContext:
        # 1. Parse resume if not already done
        if ctx.resume.parsed_data:
            ctx.parsed_resume = ctx.resume.parsed_data
        else:
            parsed = await parse_resume_with_llm(
                ctx.resume.original_text or "", ctx.plan
            )
            ctx.parsed_resume = parsed.model_dump()

        # 2. Analyze job description
        ctx.job_requirements = await analyze_job(ctx.job.job_text, ctx.plan)

        candidate_skills: list[str] = ctx.parsed_resume.get("skills", [])
        required_skills: list[str] = ctx.job_requirements.get("required_skills", [])

        # 3. Gap analysis — branch by plan
        if ctx.plan == UserPlan.FREE:
            ctx.match_score = simple_keyword_match(candidate_skills, required_skills)
            ctx.missing_skills = find_missing_skills(candidate_skills, required_skills)
            ctx.improvements = ["Upgrade to Pro for detailed improvement suggestions"]
        else:
            gap = await perform_gap_analysis(candidate_skills, required_skills, ctx.plan)
            ctx.match_score = gap["match_score"]
            ctx.missing_skills = gap["missing_skills"]
            ctx.improvements = gap["improvements"]
            ctx.gap_analysis = gap

        return ctx
