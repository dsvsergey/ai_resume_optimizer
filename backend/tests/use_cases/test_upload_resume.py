"""Tests for UploadResumeUseCase — no real DB, no real Redis."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.application.use_cases.upload_resume import UploadResumeInput, UploadResumeUseCase
from app.domain.entities.resume import ResumeEntity

USER_ID = "user-111"
RESUME_ID = "resume-aaa"
FILE_HASH = "abc123"
SESSION_ID = "session-xyz"


def _make_resume_entity(**kwargs) -> ResumeEntity:
    defaults = dict(
        id=RESUME_ID, user_id=USER_ID, title="My CV",
        file_hash=FILE_HASH, original_text="cv text",
    )
    return ResumeEntity(**{**defaults, **kwargs})


@pytest.fixture
def session_creator():
    creator = AsyncMock(return_value=SESSION_ID)
    return creator


@pytest.fixture
def resume_repo():
    repo = AsyncMock()
    repo.get_by_hash.return_value = None  # no existing resume by default
    repo.create.return_value = _make_resume_entity()
    return repo


@pytest.fixture
def cache():
    return AsyncMock()


@pytest.fixture
def use_case(resume_repo, cache, session_creator):
    return UploadResumeUseCase(
        resume_repo=resume_repo,
        cache=cache,
        session_creator=session_creator,
    )


@pytest.mark.asyncio
async def test_new_file_is_stored(use_case, resume_repo, session_creator):
    """A new file should create a resume record and return its ID."""
    out = await use_case.execute(UploadResumeInput(
        user_id=USER_ID,
        title="My CV",
        original_text="cv text",
        file_hash=FILE_HASH,
        file_url="file:///tmp/cv.pdf",
    ))

    resume_repo.create.assert_awaited_once()
    session_creator.assert_awaited_once_with(USER_ID)
    assert out.resume_id == RESUME_ID
    assert out.session_id == SESSION_ID


@pytest.mark.asyncio
async def test_duplicate_hash_returns_existing_resume(use_case, resume_repo, session_creator):
    """Uploading a file with an existing hash should return the existing resume_id."""
    existing = _make_resume_entity(id="existing-resume-id")
    resume_repo.get_by_hash.return_value = existing

    out = await use_case.execute(UploadResumeInput(
        user_id=USER_ID,
        title="My CV",
        original_text="cv text",
        file_hash=FILE_HASH,
    ))

    resume_repo.create.assert_not_awaited()  # should NOT create a new record
    assert out.resume_id == "existing-resume-id"


@pytest.mark.asyncio
async def test_text_entry_has_no_hash_dedup(use_case, resume_repo, session_creator):
    """Plain-text entry (no file_hash) skips hash deduplication."""
    out = await use_case.execute(UploadResumeInput(
        user_id=USER_ID,
        title="Manual entry",
        original_text="I am a developer",
        file_hash=None,  # no hash → no dedup check
    ))

    resume_repo.get_by_hash.assert_not_awaited()
    resume_repo.create.assert_awaited_once()
    assert out.resume_id == RESUME_ID
