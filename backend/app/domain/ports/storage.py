"""Storage service interface (Port)."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class IStorageService(Protocol):
    async def upload(self, content: bytes, filename: str) -> str: ...
    async def download(self, url: str) -> bytes: ...
    async def delete(self, url: str) -> None: ...
