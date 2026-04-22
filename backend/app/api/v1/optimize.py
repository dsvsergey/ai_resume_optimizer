"""Optimize resume endpoint — thin HTTP layer.

POST /optimize — delegates to OptimizeResumeUseCase.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_optimize_resume_use_case
from app.application.use_cases.optimize_resume import OptimizeResumeInput, OptimizeResumeUseCase
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.result import OptimizeRequest

router = APIRouter(prefix="/optimize", tags=["optimize"])


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def optimize_resume(
    body: OptimizeRequest,
    current_user: User = Depends(get_current_user),
    use_case: OptimizeResumeUseCase = Depends(get_optimize_resume_use_case),
):
    """Start resume optimization. Returns { task_id, result_id, cached }."""
    try:
        result = await use_case.execute(OptimizeResumeInput(
            user_id=str(current_user.id),
            resume_id=str(body.resume_id),
            job_id=str(body.job_id),
            session_id=body.session_id,
            user_plan=current_user.plan.value,
        ))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

    return {
        "task_id": result.task_id,
        "result_id": result.result_id,
        "cached": result.deduplicated,
    }
