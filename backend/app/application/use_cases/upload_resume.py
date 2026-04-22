"""UploadResumeUseCase — orchestrates resume upload flow.

Accepts pre-extracted text + metadata (file extraction / storage upload
are handled at the infrastructure/router boundary before calling this use case).
"""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.ports.cache import ICacheService
from app.domain.ports.repositories import IResumeRepository


@dataclass
class UploadResumeInput:
    user_id: str
    title: str
    original_text: str
    # None for plain-text entries
    file_hash: str | None = None
    file_url: str | None = None
    # Already LLM-parsed data (optional; worker will parse later if absent)
    parsed_data: dict | None = None


@dataclass
class UploadResumeOutput:
    resume_id: str
    session_id: str
    parsed_data: dict | None


class UploadResumeUseCase:
    """
    Saves a resume record and opens a wizard session.
    Does NOT know about HTTP, SQLAlchemy, or specific storage providers.
    """

    def __init__(
        self,
        resume_repo: IResumeRepository,
        cache: ICacheService,
        session_creator,  # async (user_id: str) -> session_id: str
    ):
        self.resume_repo = resume_repo
        self.cache = cache
        self.session_creator = session_creator

    async def execute(self, input: UploadResumeInput) -> UploadResumeOutput:
        # Deduplication: if same file hash already exists, reuse it
        if input.file_hash:
            existing = await self.resume_repo.get_by_hash(input.file_hash)
            if existing:
                session_id = await self.session_creator(input.user_id)
                return UploadResumeOutput(
                    resume_id=str(existing.id),
                    session_id=session_id,
                    parsed_data=existing.parsed_data,
                )

        resume = await self.resume_repo.create({
            "user_id": input.user_id,
            "title": input.title,
            "original_text": input.original_text,
            "file_url": input.file_url,
            "file_hash": input.file_hash,
            "parsed_data": input.parsed_data,
        })

        session_id = await self.session_creator(input.user_id)

        return UploadResumeOutput(
            resume_id=str(resume.id),
            session_id=session_id,
            parsed_data=resume.parsed_data,
        )
