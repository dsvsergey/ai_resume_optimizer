"""Resume parsing — structured extraction from raw text via LLM.

Also includes OCR for scanned PDFs via pytesseract.
"""

import json

from app.ai_module.client import TOKEN_LIMITS, call_llm
from app.ai_module.router import UserPlan, require_model
from app.schemas.resume import ParsedResumeData


PARSE_RESUME_PROMPT = """
Analyze the resume text and extract structured information.
Return ONLY valid JSON, no markdown, no explanation.

Schema:
{
  "name": "string or null",
  "email": "string or null",
  "skills": ["skill1", "skill2"],
  "experience": [
    { "title": "", "company": "", "duration": "", "description": "" }
  ],
  "education": [
    { "degree": "", "institution": "", "year": "" }
  ],
  "summary": "string or null"
}

Resume text:
{resume_text}
"""


async def parse_resume_with_llm(
    text: str,
    plan: UserPlan,
) -> ParsedResumeData:
    """
    Parse raw resume text into structured data using LLM.
    Uses the model from TASK_MODEL_MAP for the user's plan.
    """
    model = require_model("parse_resume", plan)
    prompt = PARSE_RESUME_PROMPT.replace("{resume_text}", text[:4000])

    raw = await call_llm(
        model,
        [{"role": "user", "content": prompt}],
        max_tokens=TOKEN_LIMITS["parse_resume"],
        response_format="json",
    )

    # Parse and validate
    data = json.loads(raw)
    return ParsedResumeData(
        name=data.get("name"),
        email=data.get("email"),
        skills=data.get("skills", []),
        experience=data.get("experience", []),
        education=data.get("education", []),
        summary=data.get("summary"),
    )


async def parse_scanned_pdf(content: bytes) -> str:
    """
    Extract text from a scanned PDF using OCR (pytesseract).

    Steps:
    1. Convert PDF pages to images (pdf2image)
    2. Run OCR on each page (pytesseract)
    3. Concatenate text from all pages

    Raises ImportError if dependencies are missing.
    """
    try:
        import io

        import pytesseract
        from pdf2image import convert_from_path
    except ImportError:
        raise ImportError(
            "OCR dependenciess not installed. "
            "Run: pip install pytesseract pdf2image "
            "AND install Tesseract OCR system package: "
            "brew install tesseract (macOS) or "
            "apt-get install tesseract-ocr (Linux)"
        )

    # Convert PDF to images
    images = convert_from_path(io.BytesIO(content))

    # OCR each page
    pages_text = []
    for i, image in enumerate(images):
        text = pytesseract.image_to_string(image)
        if text.strip():
            pages_text.append(f"--- Page {i + 1} ---\n{text}")

    return "\n\n".join(pages_text) if pages_text else ""
