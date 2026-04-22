"""LLM client and router interfaces (Ports)."""

from typing import Literal, Protocol, runtime_checkable


@runtime_checkable
class ILLMClient(Protocol):
    async def complete(
        self,
        model: str,
        messages: list[dict],
        max_tokens: int = 2000,
        temperature: float = 0.3,
        response_format: Literal["text", "json"] = "text",
    ) -> str: ...


@runtime_checkable
class ILLMRouter(Protocol):
    def get_model(self, task: str, plan: str) -> str | None: ...
    def require_model(self, task: str, plan: str) -> str: ...
