"""Model routing — maps tasks + plan to specific LLM providers.

The table is the single source of truth for which model handles which task.
Do NOT modify without explicit agreement.
"""

from enum import Enum

from fastapi import HTTPException, status


class UserPlan(str, Enum):
    FREE = "FREE"
    PAID = "PAID"


# Exact routing table — do not change without approval
TASK_MODEL_MAP = {
    # cheap — available on all plans
    "parse_resume": {
        "FREE": "openrouter/mistralai/mistral-7b-instruct",
        "PAID": "openrouter/mistralai/mistral-7b-instruct",
    },
    "extract_skills": {
        "FREE": "openrouter/mistralai/mistral-7b-instruct",
        "PAID": "openrouter/mistralai/mistral-7b-instruct",
    },
    # medium
    "analyze_job": {
        "FREE": "openrouter/mistralai/mistral-7b-instruct",
        "PAID": "openai/gpt-4o-mini",
    },
    "gap_analysis": {
        "FREE": None,
        "PAID": "openai/gpt-4o-mini",
    },
    # premium — PAID only
    "rewrite_resume": {
        "FREE": None,
        "PAID": "anthropic/claude-sonnet-4-5",
    },
    "cover_letter": {
        "FREE": None,
        "PAID": "anthropic/claude-sonnet-4-5",
    },
    "interview_prep": {
        "FREE": None,
        "PAID": "openai/gpt-4o",
    },
}


def get_model(task: str, plan: UserPlan) -> str | None:
    """
    Return the model string for a given task + plan,
    or None if the task is unavailable on that plan.
    """
    return TASK_MODEL_MAP.get(task, {}).get(plan.value)


def require_model(task: str, plan: UserPlan) -> str:
    """
    Like get_model, but raises HTTP 402 if the task is
    not available on the user's plan.
    """
    model = get_model(task, plan)
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={
                "upgrade_required": True,
                "feature": task,
            },
        )
    return model
