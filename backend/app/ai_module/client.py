"""Unified LLM client — routes calls to OpenAI, Anthropic, or OpenRouter.

Provider is determined by the model string prefix:
  "openai/..."       → OpenAI API
  "anthropic/..."    → Anthropic API
  "openrouter/..."   → OpenRouter API (OpenAI-compatible endpoint)
"""

import json
from typing import Literal, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)

from app.core.config import settings

# Token limits per task type to control costs
TOKEN_LIMITS = {
    "parse_resume": 500,
    "extract_skills": 300,
    "analyze_job": 800,
    "gap_analysis": 600,
    "rewrite_resume": 3000,
    "cover_letter": 1500,
    "interview_prep": 2000,
}

# System instruction to force JSON output
JSON_SYSTEM_PROMPT = (
    "You must respond with ONLY valid JSON. "
    "No markdown, no explanations, no code blocks. "
    "Just the raw JSON object."
)


async def call_llm(
    model: str,
    messages: list[dict],
    max_tokens: int = 2000,
    temperature: float = 0.3,
    response_format: Literal["text", "json"] = "text",
) -> str:
    """
    Call an LLM provider and return the response text.

    Args:
        model: Model identifier (e.g., "openai/gpt-4o-mini")
        messages: List of {role, content} dicts
        max_tokens: Maximum tokens in response
        temperature: Sampling temperature
        response_format: "text" for free-form, "json" for structured output

    Returns:
        Response text (JSON string if response_format="json")

    Raises:
        HTTPError if the provider returns a non-2xx response
    """
    provider = _resolve_provider(model)

    if response_format == "json":
        messages = [
            {"role": "system", "content": JSON_SYSTEM_PROMPT},
            *messages,
        ]

    if provider == "openai":
        return await _call_openai(model, messages, max_tokens, temperature)
    elif provider == "anthropic":
        return await _call_anthropic(model, messages, max_tokens, temperature)
    elif provider == "openrouter":
        return await _call_openrouter(model, messages, max_tokens, temperature)
    else:
        raise ValueError(f"Unknown provider for model: {model}")


async def call_llm_structured(
    model: str,
    messages: list[dict],
    schema: type[T],
    max_tokens: int = 2000,
    max_retries: int = 3,
) -> T:
    """
    Call LLM and validate the response against a Pydantic schema.
    Retries up to max_retries times on JSONDecodeError or ValidationError,
    feeding the error back into the conversation so the model can self-correct.
    """
    retry_messages = list(messages)
    last_error: Exception | None = None

    for _ in range(max_retries):
        raw = await call_llm(
            model, retry_messages, max_tokens, response_format="json"
        )
        try:
            clean = (
                raw.strip()
                .removeprefix("```json")
                .removeprefix("```")
                .removesuffix("```")
                .strip()
            )
            data = json.loads(clean)
            return schema(**data)
        except (json.JSONDecodeError, ValidationError) as exc:
            last_error = exc
            retry_messages = retry_messages + [
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": (
                        f"Your response had an error: {exc}. "
                        "Fix it and return ONLY valid JSON matching the schema."
                    ),
                },
            ]

    raise ValueError(
        f"Failed to get valid structured output after {max_retries} attempts: {last_error}"
    )


def _resolve_provider(model: str) -> str:
    """Extract provider from model string prefix."""
    if model.startswith("openai/"):
        return "openai"
    elif model.startswith("anthropic/"):
        return "anthropic"
    elif model.startswith("openrouter/"):
        return "openrouter"
    else:
        raise ValueError(
            f"Cannot determine provider for model '{model}'. "
            "Must start with 'openai/', 'anthropic/', or 'openrouter/'."
        )


async def _call_openai(
    model_slug: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
) -> str:
    """Call OpenAI API v1."""
    model_name = model_slug.split("/", 1)[1]

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_name,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    return data["choices"][0]["message"]["content"].strip()


async def _call_anthropic(
    model_slug: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
) -> str:
    """Call Anthropic (Claude) API."""
    model_name = model_slug.split("/", 1)[1]

    # Convert messages to Anthropic format
    system_msg = ""
    user_messages = []
    for msg in messages:
        if msg["role"] == "system":
            system_msg = msg["content"]
        else:
            user_messages.append(msg)

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": settings.ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model_name,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "system": system_msg,
                "messages": user_messages,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    return data["content"][0]["text"].strip()


async def _call_openrouter(
    model_slug: str,
    messages: list[dict],
    max_tokens: int,
    temperature: float,
) -> str:
    """Call OpenRouter API (OpenAI-compatible endpoint)."""
    model_name = model_slug.split("/", 1)[1]

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                "HTTP-Referer": "https://resume-optimizer.app",
                "X-Title": "AI Resume Optimizer",
                "Content-Type": "application/json",
            },
            json={
                "model": model_name,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    return data["choices"][0]["message"]["content"].strip()
