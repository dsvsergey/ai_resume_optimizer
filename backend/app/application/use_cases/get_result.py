"""GetResultUseCase — fetches a task result with plan-based content gating."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.entities.result import ResultEntity, ResultStatus
from app.domain.ports.repositories import IResultRepository


@dataclass
class GetResultInput:
    task_id: str
    user_id: str
    user_plan: str


@dataclass
class GetTaskStatusOutput:
    task_id: str
    status: str
    result_id: str | None
    error: str | None


class GetResultUseCase:
    """
    Returns task status and (if completed) the full or preview result
    depending on the user's plan.
    """

    def __init__(self, result_repo: IResultRepository):
        self.result_repo = result_repo

    async def get_status(self, input: GetResultInput) -> GetTaskStatusOutput:
        result = await self.result_repo.get_by_task_id(input.task_id)

        if not result:
            raise LookupError("Task not found")

        if str(result.user_id) != input.user_id:
            raise PermissionError("Access denied")

        status_val = result.status.value if hasattr(result.status, "value") else result.status
        result_id = str(result.id) if status_val == ResultStatus.COMPLETED.value else None

        return GetTaskStatusOutput(
            task_id=input.task_id,
            status=status_val,
            result_id=result_id,
            error=result.error_message,
        )

    async def get_full_result(self, input: GetResultInput) -> ResultEntity:
        result = await self.result_repo.get_by_task_id(input.task_id)

        if not result:
            raise LookupError("Task not found")

        if str(result.user_id) != input.user_id:
            raise PermissionError("Access denied")

        status_val = result.status.value if hasattr(result.status, "value") else result.status
        if status_val != ResultStatus.COMPLETED.value:
            raise ValueError(f"Task is not completed. Status: {status_val}")

        if input.user_plan == "FREE":
            return result.to_preview()

        return result
