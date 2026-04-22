"""Job text processing service."""

import hashlib

from app.schemas.job import JobCreate


def compute_job_hash(job_text: str) -> str:
    """SHA-256 hash of job description text for deduplication."""
    normalized = job_text.strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


async def analyze_job_text(job_text: str) -> dict:
    """
    Basic job text analysis (MOCK).
    Step 4 will replace with LLM-based analysis.

    Returns:
        {
            "required_skills": [],
            "nice_to_have": [],
            "experience_level": "mid",
            "keywords": []
        }
    """
    # Very basic keyword extraction
    words = job_text.lower().split()
    unique_words = list(set(words))

    # Common seniority indicators
    text_lower = job_text.lower()
    if "senior" in text_lower or "lead" in text_lower or "principal" in text_lower:
        level = "senior"
    elif "junior" in text_lower or "entry" in text_lower or "graduate" in text_lower:
        level = "junior"
    else:
        level = "mid"

    return {
        "required_skills": [],
        "nice_to_have": [],
        "experience_level": level,
        "keywords": unique_words[:50],  # limit to first 50 unique words
    }
