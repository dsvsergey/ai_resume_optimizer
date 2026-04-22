"""Job endpoints — thin HTTP layer.

POST /jobs          — delegates to CreateJobUseCase
GET  /jobs/{job_id} — get job by ID
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_create_job_use_case
from app.application.use_cases.create_job import CreateJobInput, CreateJobUseCase
from app.core.database import get_db_session
from app.core.security import get_current_user
from app.models.user import User
from app.repositories.job_repo import JobRepository
from app.schemas.job import JobCreate, JobOut

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_job(
    body: JobCreate,
    session_id: str | None = None,
    current_user: User = Depends(get_current_user),
    use_case: CreateJobUseCase = Depends(get_create_job_use_case),
):
    """Save a job description. Optionally links to a wizard session."""
    result = await use_case.execute(CreateJobInput(
        user_id=str(current_user.id),
        job_text=body.job_text,
        company_name=body.company_name,
        session_id=session_id,
    ))
    return {"job_id": result.job_id, "job_text_hash": result.job_text_hash}


@router.get("/{job_id}", response_model=JobOut)
async def get_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get a single job by ID."""
    repo = JobRepository(db)
    job = await repo.get(job_id)

    if job is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found")

    if str(job.user_id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this job",
        )

    return job
