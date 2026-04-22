"""Export optimized resume as PDF or DOCX.

GET /results/{result_id}/export?format=pdf|docx
     Returns the optimized resume as a downloadable file.
     Requires PAID plan (HTTP 402 for FREE).
"""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import require_paid_plan
from app.core.database import get_db_session
from app.models.user import User
from app.repositories.result_repo import ResultRepository
from app.services.export_service import export_docx, export_pdf

router = APIRouter(prefix="/results", tags=["export"])


@router.get("/{result_id}/export")
async def export_result(
    result_id: str,
    fmt: str = Query("pdf", regex="^(pdf|docx)$", description="Export format"),
    current_user: User = Depends(require_paid_plan),
    db: AsyncSession = Depends(get_db_session),
):
    """
    Export an optimized resume as PDF or DOCX.
    Requires PAID plan — require_paid_plan dependency returns 402 for FREE users.
    """

    repo = ResultRepository(db)
    result = await repo.get(result_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Result not found",
        )

    if result.user_id != str(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this result",
        )

    if result.status.value != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Result is not ready yet",
        )

    content = result.full_content or result.preview_content
    if not content:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No content to export",
        )

    if fmt == "pdf":
        path = await export_pdf(content, f"resume_{result_id}")
        return FileResponse(
            path=str(path),
            media_type="application/pdf",
            filename=f"optimized_resume_{result_id}.pdf",
        )
    else:  # docx
        path = await export_docx(content, f"resume_{result_id}")
        return FileResponse(
            path=str(path),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=f"optimized_resume_{result_id}.docx",
        )
