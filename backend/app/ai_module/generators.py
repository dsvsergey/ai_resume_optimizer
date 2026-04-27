"""Content generators — cover letter and interview Q&A."""

import json

from app.ai_module.client import TOKEN_LIMITS, call_llm
from app.ai_module.router import UserPlan, require_model


COVER_LETTER_PROMPT = """
Write a professional cover letter for this position.
Tone: confident, specific, concise (3 paragraphs).

Candidate: {candidate_name}
Position: {job_title} at {company_name}
Key skills: {skills}
Job requirements: {requirements}
"""


INTERVIEW_QA_PROMPT = """
Generate 5 likely interview questions for this position with
model answers based on the candidate's background.
Return ONLY valid JSON array:
[{ "question": "...", "answer": "..." }]

Job requirements: {requirements}
Candidate background: {background}
"""


async def generate_cover_letter(
    candidate_name: str,
    job_title: str,
    company_name: str,
    skills: list[str],
    requirements: dict,
    plan: UserPlan,
) -> str:
    """
    Generate a personalized cover letter for a job application.

    Returns the cover letter as plain text.
    """
    model = require_model("cover_letter", plan)

    prompt = (
        COVER_LETTER_PROMPT
        .replace("{candidate_name}", candidate_name or "the candidate")
        .replace("{job_title}", job_title or "the position")
        .replace("{company_name}", company_name or "your company")
        .replace("{skills}", ", ".join(skills[:10]))
        .replace("{requirements}", str(requirements)[:1000])
    )

    return await call_llm(
        model,
        [{"role": "user", "content": prompt}],
        max_tokens=TOKEN_LIMITS["cover_letter"],
        temperature=0.7,
    )


async def generate_interview_qa(
    requirements: dict,
    candidate_background: str,
    plan: UserPlan,
) -> list[dict]:
    """
    Generate interview Q&A pairs based on job requirements and
    candidate background.

    Returns a list of dicts: [{"question": "...", "answer": "..."}]
    """
    model = require_model("interview_prep", plan)

    prompt = (
        INTERVIEW_QA_PROMPT
        .replace("{requirements}", str(requirements)[:1000])
        .replace("{background}", candidate_background[:2000])
    )

    raw = await call_llm(
        model,
        [{"role": "user", "content": prompt}],
        max_tokens=TOKEN_LIMITS["interview_prep"],
        response_format="json",
    )

    data = json.loads(raw)

    # Ensure we return a list of dicts with question+answer keys
    if isinstance(data, list):
        return [
            {"question": item.get("question", ""), "answer": item.get("answer", "")}
            for item in data[:5]  # limit to 5
        ]

    return []
