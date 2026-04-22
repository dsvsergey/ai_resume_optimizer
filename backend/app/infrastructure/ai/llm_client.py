"""LLMClientAdapter — implements ILLMClient, hides provider details.

Domain/application code never imports this file directly.
It receives an ILLMClient via dependency injection.
"""

from typing import Literal

from app.ai_module.client import call_llm


class LLMClientAdapter:
    """
    Wraps the existing call_llm function and implements ILLMClient.
    Provider routing (openai/ anthropic/ openrouter/ prefix) stays here —
    this detail never leaks into domain or application layers.
    """

    async def complete(
        self,
        model: str,
        messages: list[dict],
        max_tokens: int = 2000,
        temperature: float = 0.3,
        response_format: Literal["text", "json"] = "text",
    ) -> str:
        return await call_llm(
            model=model,
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
            response_format=response_format,
        )
