"""RAG question-answering endpoint."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.core.security import get_current_user
from app.models.user import User
from app.rag.qa import rag_ask

router = APIRouter(prefix="/rag", tags=["rag"])


class RagAskRequest(BaseModel):
    question: str
    resume_id: str | None = None
    job_id: str | None = None


class RagAskResponse(BaseModel):
    answer: str
    sources: list[str]


@router.post("/ask", response_model=RagAskResponse)
async def ask(
    body: RagAskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Answer a career-related question using the user's resume and job context.

    Use-cases:
    - "Which skills should I add for this role?"
    - "What changed in my optimized resume?"
    - "How should I prepare for this interview?"
    """
    return await rag_ask(
        question=body.question,
        user_id=str(current_user.id),
        resume_id=body.resume_id,
        job_id=body.job_id,
        db=db,
    )
