"""Tests for OptimizeResumeUseCase — no real DB, no real Redis, no real ARQ."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.application.use_cases.optimize_resume import OptimizeResumeInput, OptimizeResumeUseCase
from app.domain.entities.job import JobEntity
from app.domain.entities.result import ResultEntity, ResultStatus
from app.domain.entities.resume import ResumeEntity

USER_ID = "user-111"
RESUME_ID = "resume-aaa"
JOB_ID = "job-bbb"
RESULT_ID = "result-ccc"
TASK_ID = "task-ddd"


def _input(**kwargs) -> OptimizeResumeInput:
    defaults = dict(
        user_id=USER_ID, resume_id=RESUME_ID, job_id=JOB_ID,
        session_id="sess-1", user_plan="FREE",
    )
    return OptimizeResumeInput(**{**defaults, **kwargs})


def _resume(**kwargs) -> ResumeEntity:
    defaults = dict(id=RESUME_ID, user_id=USER_ID, title="CV")
    return ResumeEntity(**{**defaults, **kwargs})


def _job(**kwargs) -> JobEntity:
    defaults = dict(id=JOB_ID, user_id=USER_ID, job_text="...", job_text_hash="h")
    return JobEntity(**{**defaults, **kwargs})


def _result(**kwargs) -> ResultEntity:
    defaults = dict(
        id=RESULT_ID, user_id=USER_ID, resume_id=RESUME_ID,
        job_id=JOB_ID, status=ResultStatus.PENDING, task_id=TASK_ID,
    )
    return ResultEntity(**{**defaults, **kwargs})


@pytest.fixture
def mock_repos():
    resume_repo = AsyncMock()
    resume_repo.get.return_value = _resume()

    job_repo = AsyncMock()
    job_repo.get.return_value = _job()

    result_repo = AsyncMock()
    result_repo.get_by_resume_and_job.return_value = None
    result_repo.create.return_value = _result()

    return resume_repo, job_repo, result_repo


@pytest.fixture
def enqueuer():
    return AsyncMock()


@pytest.fixture
def use_case(mock_repos, enqueuer):
    resume_repo, job_repo, result_repo = mock_repos
    return OptimizeResumeUseCase(
        resume_repo=resume_repo,
        job_repo=job_repo,
        result_repo=result_repo,
        task_enqueuer=enqueuer,
    )


@pytest.mark.asyncio
async def test_creates_pending_result_and_enqueues(use_case, mock_repos, enqueuer):
    """Happy path: creates a pending Result and enqueues the AI task."""
    _, _, result_repo = mock_repos

    out = await use_case.execute(_input())

    result_repo.create.assert_awaited_once()
    enqueuer.assert_awaited_once()
    assert out.result_id == RESULT_ID
    assert out.deduplicated is False


@pytest.mark.asyncio
async def test_deduplicates_completed_result(use_case, mock_repos, enqueuer):
    """If a completed result already exists, return it without creating a new one."""
    _, _, result_repo = mock_repos
    completed = _result(status=ResultStatus.COMPLETED, task_id="existing-task")
    result_repo.get_by_resume_and_job.return_value = completed

    out = await use_case.execute(_input())

    result_repo.create.assert_not_awaited()
    enqueuer.assert_not_awaited()
    assert out.deduplicated is True
    assert out.task_id == "existing-task"


@pytest.mark.asyncio
async def test_raises_on_wrong_resume_owner(mock_repos, enqueuer):
    """Accessing another user's resume raises PermissionError."""
    resume_repo, job_repo, result_repo = mock_repos
    resume_repo.get.return_value = _resume(user_id="other-user")

    use_case = OptimizeResumeUseCase(
        resume_repo=resume_repo,
        job_repo=job_repo,
        result_repo=result_repo,
        task_enqueuer=enqueuer,
    )

    with pytest.raises(PermissionError, match="Resume"):
        await use_case.execute(_input())


@pytest.mark.asyncio
async def test_raises_on_wrong_job_owner(mock_repos, enqueuer):
    """Accessing another user's job raises PermissionError."""
    resume_repo, job_repo, result_repo = mock_repos
    job_repo.get.return_value = _job(user_id="other-user")

    use_case = OptimizeResumeUseCase(
        resume_repo=resume_repo,
        job_repo=job_repo,
        result_repo=result_repo,
        task_enqueuer=enqueuer,
    )

    with pytest.raises(PermissionError, match="Job"):
        await use_case.execute(_input())
