"""DTOs for resume-related use case inputs/outputs.

These are simple dataclasses — not Pydantic models.
HTTP serialization stays in the api/ layer.
"""

from dataclasses import dataclass


@dataclass
class ResumeFileDTO:
    """Represents an uploaded resume file before storage."""
    content: bytes
    filename: str
    content_type: str
