"""Tests for ResultEntity domain logic — pure Python, zero dependencies."""

import pytest

from app.domain.entities.result import ResultEntity, ResultStatus


def _result(**kwargs) -> ResultEntity:
    defaults = dict(
        id="r1", user_id="u1", resume_id="res1", job_id="j1",
        status=ResultStatus.COMPLETED,
        preview_content="first 300 chars...",
        full_content="FULL REWRITTEN RESUME",
        cover_letter="Dear Hiring Manager...",
        interview_qa=[{"q": "Why us?", "a": "Because..."}],
        missing_skills=["Docker", "Kubernetes"],
        improvements=["Add metrics to bullet points"],
    )
    return ResultEntity(**{**defaults, **kwargs})


def test_to_preview_clears_paid_content():
    result = _result()
    preview = result.to_preview()

    assert preview.full_content is None
    assert preview.cover_letter is None
    assert preview.interview_qa == []


def test_to_preview_preserves_free_content():
    result = _result()
    preview = result.to_preview()

    assert preview.preview_content == "first 300 chars..."
    assert preview.match_score == result.match_score
    assert preview.missing_skills == result.missing_skills


def test_to_preview_does_not_mutate_original():
    result = _result()
    preview = result.to_preview()

    assert result.full_content == "FULL REWRITTEN RESUME"
    assert preview is not result


def test_is_accessible_paid_plan():
    result = _result()
    assert result.is_accessible_for_plan("PAID") is True


def test_is_accessible_free_plan_no_full_content():
    result = _result(full_content=None)
    assert result.is_accessible_for_plan("FREE") is True


def test_is_accessible_free_plan_with_full_content():
    result = _result(full_content="rewritten resume")
    assert result.is_accessible_for_plan("FREE") is False
