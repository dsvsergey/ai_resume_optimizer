"""Resume rewriting — optimize resume content for a specific job."""

from app.ai_module.client import TOKEN_LIMITS, call_llm
from app.ai_module.router import UserPlan, require_model


REWRITE_RESUME_PROMPT = """
You are an expert resume writer. Rewrite the resume to maximize
match with the job description. Keep all facts accurate.
Emphasize relevant skills. Use strong action verbs.
Incorporate keywords naturally.

Original resume:
{original_resume}

Job requirements:
{job_requirements}

Missing skills to address: {missing_skills}

Return the complete rewritten resume as plain text.
"""


async def rewrite_resume(
    original_text: str,
    job_requirements: dict,
    missing_skills: list[str],
    plan: UserPlan,
) -> str:
    """
    Rewrite the original resume to better match a specific job.

    Args:
        original_text: The raw text of the original resume
        job_requirements: Dict with required_skills, keywords, etc.
        missing_skills: Skills the candidate should highlight/acquire
        plan: User's subscription plan

    Returns:
        Complete rewritten resume as plain text.
    """
    model = require_model("rewrite_resume", plan)

    prompt = (
        REWRITE_RESUME_PROMPT
        .replace("{original_resume}", original_text[:6000])
        .replace("{job_requirements}", str(job_requirements)[:2000])
        .replace("{missing_skills}", ", ".join(missing_skills))
    )

    return await call_llm(
        model,
        [{"role": "user", "content": prompt}],
        max_tokens=TOKEN_LIMITS["rewrite_resume"],
        temperature=0.5,
    )


def generate_preview(full_content: str, max_length: int = 200) -> str:
    """
    Generate a short preview of full content for FREE plan users.
    Returns first N characters with "..." appended.
    """
    if len(full_content) <= max_length:
        return full_content
    return full_content[:max_length] + "..."
