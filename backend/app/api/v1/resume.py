"""Resume endpoints — thin HTTP layer.

POST /resumes/upload  — delegates to UploadResumeUseCase
GET  /resumes         — lists resumes (direct repo call; no use case needed for simple reads)
GET  /resumes/{id}    — get resume by ID
"""

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_upload_resume_use_case
from app.application.use_cases.upload_resume import UploadResumeInput, UploadResumeUseCase
from app.core.database import get_db_session
from app.core.security import get_current_user
from app.models.user import User
from app.repositories.resume_repo import ResumeRepository
from app.schemas.resume import ResumeOut
from app.services.resume_service import parse_resume_file
from app.core.storage import upload_file

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/upload", status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile | None = File(None),
    text: str | None = Form(None),
    title: str | None = Form(None),
    current_user: User = Depends(get_current_user),
    use_case: UploadResumeUseCase = Depends(get_upload_resume_use_case),
):
    """Upload a resume (file or text). Returns resume_id + session_id."""
    if file is not None:
        file_text, file_hash = await parse_resume_file(file)
        await file.seek(0)
        file_url = await upload_file(file)

        result = await use_case.execute(UploadResumeInput(
            user_id=str(current_user.id),
            title=title or file.filename or "Uploaded resume",
            original_text=file_text,
            file_hash=file_hash,
            file_url=file_url,
        ))
    elif text is not None:
        result = await use_case.execute(UploadResumeInput(
            user_id=str(current_user.id),
            title=title or "Manual entry",
            original_text=text,
            parsed_data={"name": None, "skills": [], "experience": [],
                         "education": [], "summary": text[:500]},
        ))
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either a file upload or resume text.",
        )

    return {
        "resume_id": result.resume_id,
        "session_id": result.session_id,
        "parsed_data": result.parsed_data,
    }


@router.get("", response_model=list[ResumeOut])
async def list_resumes(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """List all resumes for the authenticated user."""
    repo = ResumeRepository(db)
    return await repo.list_by_user(str(current_user.id))


@router.get("/{resume_id}", response_model=ResumeOut)
async def get_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """Get a single resume by ID."""
    repo = ResumeRepository(db)
    resume = await repo.get(resume_id)

    if resume is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found")

    if str(resume.user_id) != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this resume",
        )

    return resume
