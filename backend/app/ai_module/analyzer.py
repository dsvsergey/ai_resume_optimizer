"""Job analysis and gap analysis via LLM."""

import json

from app.ai_module.client import TOKEN_LIMITS, call_llm
from app.ai_module.router import UserPlan, require_model


ANALYZE_JOB_PROMPT = """
Extract structured requirements from this job description.
Return ONLY valid JSON:
{
  "required_skills": ["skill1"],
  "nice_to_have": ["skill2"],
  "experience_level": "junior|mid|senior",
  "keywords": ["keyword1"]
}

Job description:
{job_text}
"""


GAP_ANALYSIS_PROMPT = """
Compare the candidate's skills with job requirements.
Return ONLY valid JSON:
{
  "match_score": 0-100,
  "matched_skills": ["skill1"],
  "missing_skills": ["skill2"],
  "improvements": ["suggestion1", "suggestion2"]
}

Candidate skills: {candidate_skills}
Required skills: {required_skills}
"""


async def analyze_job(
    job_text: str,
    plan: UserPlan,
) -> dict:
    """
    Extract structured requirements from job description text.

    Returns:
        {
            "required_skills": [...],
            "nice_to_have": [...],
            "experience_level": "junior|mid|senior",
            "keywords": [...]
        }
    """
    model = require_model("analyze_job", plan)
    prompt = ANALYZE_JOB_PROMPT.replace("{job_text}", job_text[:5000])

    raw = await call_llm(
        model,
        [{"role": "user", "content": prompt}],
        max_tokens=TOKEN_LIMITS["analyze_job"],
        response_format="json",
    )

    data = json.loads(raw)

    # Ensure required keys exist
    return {
        "required_skills": data.get("required_skills", []),
        "nice_to_have": data.get("nice_to_have", []),
        "experience_level": data.get("experience_level", "mid"),
        "keywords": data.get("keywords", []),
    }


async def perform_gap_analysis(
    candidate_skills: list[str],
    required_skills: list[str],
    plan: UserPlan,
) -> dict:
    """
    Compare candidate skills against job requirements.

    Returns:
        {
            "match_score": 0-100,
            "matched_skills": [...],
            "missing_skills": [...],
            "improvements": [...]
        }
    """
    model = require_model("gap_analysis", plan)
    prompt = (
        GAP_ANALYSIS_PROMPT
        .replace("{candidate_skills}", ", ".join(candidate_skills))
        .replace("{required_skills}", ", ".join(required_skills))
    )

    raw = await call_llm(
        model,
        [{"role": "user", "content": prompt}],
        max_tokens=TOKEN_LIMITS["gap_analysis"],
        response_format="json",
    )

    data = json.loads(raw)

    return {
        "match_score": min(100, max(0, data.get("match_score", 0))),
        "matched_skills": data.get("matched_skills", []),
        "missing_skills": data.get("missing_skills", []),
        "improvements": data.get("improvements", []),
    }
