"""AI-powered application log analysis."""

from typing import Literal

from pydantic import BaseModel

from app.ai_module.client import call_llm_structured


class LogAnalysis(BaseModel):
    summary: str
    issues: list[str]
    recommendations: list[str]
    severity: Literal["low", "medium", "high"]


LOG_ANALYSIS_PROMPT = """\
Analyze these application logs and identify issues, errors, and patterns.
Return ONLY valid JSON:
{{
  "summary": "brief overall assessment",
  "issues": ["specific issue 1", "specific issue 2"],
  "recommendations": ["fix 1", "fix 2"],
  "severity": "low|medium|high"
}}

Logs:
{logs}
"""


async def analyze_logs(logs: str, context: str | None = None) -> LogAnalysis:
    """Analyze application logs and return a structured report."""
    content = LOG_ANALYSIS_PROMPT.format(logs=logs[:6000])
    if context:
        content += f"\n\nAdditional context: {context}"

    return await call_llm_structured(
        model="openai/gpt-4o-mini",
        messages=[{"role": "user", "content": content}],
        schema=LogAnalysis,
        max_tokens=1000,
    )
