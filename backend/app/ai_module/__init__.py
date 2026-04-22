"""AI module for resume optimization.

Routes LLM calls to multiple providers based on user plan and task type.
"""

from app.ai_module.router import UserPlan, get_model, require_model
from app.ai_module.client import call_llm, TOKEN_LIMITS
from app.ai_module.parsers import parse_resume_with_llm, parse_scanned_pdf
from app.ai_module.analyzer import analyze_job, perform_gap_analysis
from app.ai_module.optimizer import rewrite_resume, generate_preview
from app.ai_module.generators import generate_cover_letter, generate_interview_qa

__all__ = [
    "UserPlan",
    "get_model",
    "require_model",
    "call_llm",
    "TOKEN_LIMITS",
    "parse_resume_with_llm",
    "parse_scanned_pdf",
    "analyze_job",
    "perform_gap_analysis",
    "rewrite_resume",
    "generate_preview",
    "generate_cover_letter",
    "generate_interview_qa",
]
