"""AI-powered log analysis endpoint."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.ai_module.log_analyzer import LogAnalysis, analyze_logs
from app.core.security import get_current_user

router = APIRouter(prefix="/logs", tags=["tools"])


class LogAnalyzeRequest(BaseModel):
    logs: str
    context: str | None = None


@router.post("/analyze", response_model=LogAnalysis)
async def analyze(
    body: LogAnalyzeRequest,
    current_user=Depends(get_current_user),
):
    """Analyze application logs and return a structured issue report."""
    return await analyze_logs(body.logs, body.context)
