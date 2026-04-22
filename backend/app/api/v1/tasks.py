"""Task status polling endpoint — thin HTTP layer.

Delegates to GetResultUseCase.
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_result_use_case
from app.application.use_cases.get_result import GetResultInput, GetResultUseCase
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.result import TaskStatusOut

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}/status", response_model=TaskStatusOut)
async def get_task_status(
    task_id: str,
    current_user: User = Depends(get_current_user),
    use_case: GetResultUseCase = Depends(get_result_use_case),
):
    """Poll the status of an AI optimization task."""
    try:
        out = await use_case.get_status(GetResultInput(
            task_id=task_id,
            user_id=str(current_user.id),
            user_plan=current_user.plan.value,
        ))
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))

    return TaskStatusOut(
        task_id=out.task_id,
        status=out.status,
        result_id=out.result_id,
        error=out.error,
    )


@router.get("/{task_id}/result", response_model=dict)
async def get_task_result(
    task_id: str,
    current_user: User = Depends(get_current_user),
    use_case: GetResultUseCase = Depends(get_result_use_case),
):
    """Get the full result of a completed task (plan-gated)."""
    try:
        result = await use_case.get_full_result(GetResultInput(
            task_id=task_id,
            user_id=str(current_user.id),
            user_plan=current_user.plan.value,
        ))
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    response: dict = {
        "result_id": result.id,
        "match_score": result.match_score,
        "missing_skills": result.missing_skills or [],
        "improvements": result.improvements or [],
        "preview_content": result.preview_content,
        "full_content": result.full_content,
        "cover_letter": result.cover_letter,
        "interview_qa": result.interview_qa or [],
    }
    if current_user.plan.value == "FREE":
        response["upgrade_required"] = True

    return response
