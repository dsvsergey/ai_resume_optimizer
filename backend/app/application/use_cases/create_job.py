"""CreateJobUseCase — saves a job description and links it to a wizard session."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.ports.repositories import IJobRepository
from app.domain.services.deduplication import compute_job_hash


@dataclass
class CreateJobInput:
    user_id: str
    job_text: str
    company_name: str | None = None
    session_id: str | None = None


@dataclass
class CreateJobOutput:
    job_id: str
    job_text_hash: str


class CreateJobUseCase:
    """
    Hashes job text, persists the job record, updates the wizard session.
    Does NOT know about HTTP or SQLAlchemy.
    """

    def __init__(
        self,
        job_repo: IJobRepository,
        session_updater=None,  # async (session_id, data, ...) -> None
    ):
        self.job_repo = job_repo
        self.session_updater = session_updater

    async def execute(self, input: CreateJobInput) -> CreateJobOutput:
        job_hash = compute_job_hash(input.job_text)

        job = await self.job_repo.create({
            "user_id": input.user_id,
            "company_name": input.company_name,
            "job_text": input.job_text,
            "job_text_hash": job_hash,
        })

        if input.session_id and self.session_updater:
            await self.session_updater(
                input.session_id,
                {"step": "job", "job_id": str(job.id)},
            )

        return CreateJobOutput(job_id=str(job.id), job_text_hash=job_hash)
