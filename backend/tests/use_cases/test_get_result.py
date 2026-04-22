"""Tests for GetResultUseCase."""

import pytest
from unittest.mock import AsyncMock

from app.application.use_cases.get_result import GetResultInput, GetResultUseCase
from app.domain.entities.result import ResultEntity, ResultStatus

USER_ID = "user-111"
OTHER_USER = "user-999"
TASK_ID = "task-aaa"
RESULT_ID = "result-bbb"


def _result(**kwargs) -> ResultEntity:
    defaults = dict(
        id=RESULT_ID,
        user_id=USER_ID,
        resume_id="r1",
        job_id="j1",
        status=ResultStatus.COMPLETED,
        task_id=TASK_ID,
        preview_content="preview...",
        full_content="FULL REWRITTEN RESUME",
        cover_letter="Dear Hiring Manager...",
        interview_qa=[{"q": "Tell me about yourself", "a": "..."}],
    )
    return ResultEntity(**{**defaults, **kwargs})


@pytest.fixture
def result_repo():
    repo = AsyncMock()
    repo.get_by_task_id.return_value = _result()
    return repo


@pytest.fixture
def use_case(result_repo):
    return GetResultUseCase(result_repo=result_repo)


def _input(**kwargs) -> GetResultInput:
    defaults = dict(task_id=TASK_ID, user_id=USER_ID, user_plan="PAID")
    return GetResultInput(**{**defaults, **kwargs})


# --- get_status tests ---

@pytest.mark.asyncio
async def test_get_status_returns_completed(use_case):
    out = await use_case.get_status(_input())
    assert out.status == "completed"
    assert out.result_id == RESULT_ID


@pytest.mark.asyncio
async def test_get_status_not_found(use_case, result_repo):
    result_repo.get_by_task_id.return_value = None
    with pytest.raises(LookupError):
        await use_case.get_status(_input())


@pytest.mark.asyncio
async def test_get_status_wrong_owner(use_case):
    with pytest.raises(PermissionError):
        await use_case.get_status(_input(user_id=OTHER_USER))


# --- get_full_result tests ---

@pytest.mark.asyncio
async def test_paid_plan_returns_full_content(use_case):
    result = await use_case.get_full_result(_input(user_plan="PAID"))
    assert result.full_content == "FULL REWRITTEN RESUME"
    assert result.cover_letter is not None
    assert result.interview_qa != []


@pytest.mark.asyncio
async def test_free_plan_returns_preview_only(use_case):
    result = await use_case.get_full_result(_input(user_plan="FREE"))
    assert result.full_content is None
    assert result.cover_letter is None
    assert result.interview_qa == []
    assert result.preview_content == "preview..."  # preview still present


@pytest.mark.asyncio
async def test_raises_if_not_completed(use_case, result_repo):
    result_repo.get_by_task_id.return_value = _result(status=ResultStatus.PROCESSING)
    with pytest.raises(ValueError, match="not completed"):
        await use_case.get_full_result(_input())


@pytest.mark.asyncio
async def test_raises_on_wrong_owner(use_case):
    with pytest.raises(PermissionError):
        await use_case.get_full_result(_input(user_id=OTHER_USER))
