"""Hash-based deduplication logic — pure domain, no infrastructure."""

import hashlib


def compute_resume_hash(content: bytes) -> str:
    """SHA-256 hash of raw file bytes."""
    return hashlib.sha256(content).hexdigest()


def compute_job_hash(job_text: str) -> str:
    """SHA-256 hash of normalized job description text."""
    normalized = job_text.strip().lower()
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def result_cache_key(resume_hash: str, job_hash: str) -> str:
    """Redis key for a cached optimization result."""
    return f"result:{resume_hash}:{job_hash}"
