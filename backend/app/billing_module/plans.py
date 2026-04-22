"""Plan definitions and feature gates."""

from enum import Enum


class Plan(str, Enum):
    FREE = "FREE"
    PAID = "PAID"


PLAN_CONFIG: dict[Plan, dict] = {
    Plan.FREE: {
        "name": "Free",
        "price": 0,
        "daily_requests": 3,
        "features": ["parse_resume", "extract_skills", "analyze_job"],
    },
    Plan.PAID: {
        "name": "Pro",
        "price": 19,          # USD/month
        "daily_requests": None,  # unlimited
        "features": "__all__",
    },
}
