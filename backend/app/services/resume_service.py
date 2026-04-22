"""Resume file parsing service.

Handles PDF/DOCX extraction and hash-based caching.
Real LLM parsing comes in Step 4; currently returns mock parsed_data.
"""

import hashlib

from fastapi import HTTPException, UploadFile
from redis.asyncio import Redis

from app.models.resume import Resume
from app.repositories.resume_repo import ResumeRepository


def extract_pdf_text(content: bytes) -> str:
    """Extract text from PDF using pdfplumber."""
    try:
        import io

        import pdfplumber
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="pdfplumber not installed. Run: pip install pdfplumber",
        )

    with pdfplumber.open(io.BytesIO(content)) as pdf:
        pages = []
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                pages.append(text)

    full_text = "\n\n".join(pages)

    if not full_text.strip():
        # Likely a scanned PDF — will need OCR (Step 4)
        return "[SCANNED_PDF]"

    return full_text


def extract_docx_text(content: bytes) -> str:
    """Extract text from DOCX using python-docx."""
    try:
        import io

        import docx
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="python-docx not installed. Run: pip install python-docx",
        )

    doc = docx.Document(io.BytesIO(content))
    paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
    return "\n\n".join(paragraphs)


async def parse_resume_file(file: UploadFile) -> tuple[str, str]:
    """
    Parse uploaded resume file.
    Returns (plain_text, file_hash).
    Raises 400 for unsupported formats.
    """
    content = await file.read()
    file_hash = hashlib.sha256(content).hexdigest()

    content_type = file.content_type or ""
    filename = file.filename or ""

    if content_type == "application/pdf" or filename.lower().endswith(".pdf"):
        text = extract_pdf_text(content)
    elif (
        content_type
        in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/msword",
        )
        or filename.lower().endswith(".docx")
    ):
        text = extract_docx_text(content)
    else:
        raise HTTPException(
            status_code=400,
            detail="Unsupported format. Use PDF or DOCX.",
        )

    return text, file_hash


async def get_or_create_parsed(
    text: str,
    file_hash: str,
    redis: Redis,
    repo: ResumeRepository,
) -> dict:
    """
    Check Redis cache by file_hash first.
    If cached — return immediately.
    If not — MOCK parsed_data (real LLM parsing in Step 4).
    """
    cache_key = f"resume_hash:{file_hash}"
    cached = await redis.get(cache_key)
    if cached:
        import json

        return json.loads(cached)

    # MOCK: return basic parsed data (Step 4 will call LLM)
    parsed_data = _mock_parse_resume(text)

    # Cache indefinitely (hashes are unique)
    import json

    await redis.set(cache_key, json.dumps(parsed_data))

    return parsed_data


def _mock_parse_resume(text: str) -> dict:
    """MOCK resume parser — produces basic structure from raw text."""
    lines = [line.strip() for line in text.split("\n") if line.strip()]

    # Extract basic info heuristically
    name = lines[0] if lines else None

    return {
        "name": name,
        "email": None,
        "skills": [],
        "experience": [],
        "education": [],
        "summary": text[:500] if len(text) > 500 else text,
    }
