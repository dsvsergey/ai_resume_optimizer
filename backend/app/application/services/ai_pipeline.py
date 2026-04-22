"""AIOptimizationPipeline — application service that runs the full AI pipeline.

Called by the ARQ worker. Depends only on domain Ports and entities,
never on SQLAlchemy, Redis, or specific LLM provider SDKs directly.
"""

from __future__ import annotations

import json

from app.domain.entities.result import ResultStatus
from app.domain.ports.cache import ICacheService
from app.domain.ports.repositories import IJobRepository, IResultRepository, IResumeRepository
from app.domain.services.deduplication import result_cache_key
from app.domain.services.matching import find_missing_skills, simple_keyword_match


class AIOptimizationPipeline:
    """
    Encapsulates the resume optimization AI pipeline.
    The ARQ worker is reduced to: build deps → call pipeline.run().
    """

    def __init__(
        self,
        resume_repo: IResumeRepository,
        job_repo: IJobRepository,
        result_repo: IResultRepository,
        cache: ICacheService,
    ):
        self.resume_repo = resume_repo
        self.job_repo = job_repo
        self.result_repo = result_repo
        self.cache = cache

    async def run(self, result_id: str, user_plan: str) -> dict:
        from app.ai_module.analyzer import analyze_job, perform_gap_analysis
        from app.ai_module.generators import generate_cover_letter, generate_interview_qa
        from app.ai_module.optimizer import generate_preview, rewrite_resume
        from app.ai_module.parsers import parse_resume_with_llm
        from app.ai_module.router import UserPlan

        plan = UserPlan(user_plan)

        result = await self.result_repo.get(result_id)
        if result is None:
            raise ValueError(f"Result {result_id} not found")

        resume = await self.resume_repo.get(str(result.resume_id))
        job = await self.job_repo.get(str(result.job_id))

        if resume is None or job is None:
            raise ValueError(f"Resume or job not found for result {result_id}")

        # Update status → processing
        await self.result_repo.update(result_id, {"status": "processing"})

        try:
            # 1. Parse resume with LLM (use cached parsed_data if available)
            if resume.parsed_data:
                parsed = _dict_to_parsed(resume.parsed_data)
            else:
                parsed = await parse_resume_with_llm(resume.original_text or "", plan)
                await self.resume_repo.update(
                    str(resume.id), {"parsed_data": parsed.model_dump()}
                )

            # 2. Analyze job description
            job_req = await analyze_job(job.job_text, plan)
            await self.job_repo.update(str(job.id), {"requirements": job_req})

            # 3. Branch by plan
            if plan == UserPlan.FREE:
                match_score = simple_keyword_match(
                    parsed.skills, job_req.get("required_skills", [])
                )
                missing = find_missing_skills(
                    parsed.skills, job_req.get("required_skills", [])
                )
                improvements = ["Upgrade to Pro for detailed improvement suggestions"]
                full_content = cover_letter = interview_qa = None
            else:
                gap = await perform_gap_analysis(
                    parsed.skills,
                    job_req.get("required_skills", []),
                    plan,
                )
                match_score = gap["match_score"]
                missing = gap["missing_skills"]
                improvements = gap["improvements"]

                full_content = await rewrite_resume(
                    resume.original_text or "",
                    job_req,
                    missing,
                    plan,
                )
                cover_letter = await generate_cover_letter(
                    candidate_name=parsed.name or "",
                    job_title=job_req.get("experience_level", ""),
                    company_name=job.company_name or "",
                    skills=parsed.skills,
                    requirements=job_req,
                    plan=plan,
                )
                interview_qa = await generate_interview_qa(
                    requirements=job_req,
                    candidate_background=parsed.summary or (resume.original_text or "")[:500],
                    plan=plan,
                )

            # 4. Generate preview
            preview = generate_preview(full_content or (resume.original_text or ""))

            # 5. Save result
            update_data: dict = {
                "status": ResultStatus.COMPLETED.value,
                "match_score": match_score,
                "missing_skills": missing,
                "improvements": improvements,
                "preview_content": preview,
                "full_content": full_content,
                "cover_letter": cover_letter,
                "interview_qa": interview_qa,
            }
            await self.result_repo.update(result_id, update_data)

            # 6. Cache for deduplication (7 days)
            if resume.file_hash and job.job_text_hash:
                key = result_cache_key(resume.file_hash, job.job_text_hash)
                await self.cache.set(key, json.dumps(update_data), ttl=7 * 86400)

            return update_data

        except Exception as e:
            await self.result_repo.update(result_id, {
                "status": ResultStatus.FAILED.value,
                "error_message": str(e),
            })
            raise


def _dict_to_parsed(data: dict):
    from app.schemas.resume import ParsedResumeData

    return ParsedResumeData(
        name=data.get("name"),
        email=data.get("email"),
        skills=data.get("skills", []),
        experience=data.get("experience", []),
        education=data.get("education", []),
        summary=data.get("summary"),
    )
