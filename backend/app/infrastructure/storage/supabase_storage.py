"""SupabaseStorageService — implements IStorageService.

Wraps the existing upload_file / download_file helpers from core/storage.py.
Production Supabase integration is a TODO in core/storage.py —
this adapter isolates that detail from the rest of the codebase.
"""

from app.core.storage import download_file as _download_file
from app.core.storage import upload_file as _upload_file_from_upload


class SupabaseStorageService:
    """
    Implements IStorageService.
    upload() accepts raw bytes + filename and delegates to core/storage helpers.
    """

    async def upload(self, content: bytes, filename: str) -> str:
        """Upload raw bytes. Returns the file URL/path."""
        from io import BytesIO

        from fastapi import UploadFile

        # Wrap bytes in a minimal UploadFile so core helper can process it
        stream = BytesIO(content)
        fake_file = UploadFile(filename=filename, file=stream)
        return await _upload_file_from_upload(fake_file)

    async def download(self, url: str) -> bytes:
        result = _download_file(url)
        if result is None:
            raise FileNotFoundError(f"Could not download file from {url}")
        return result

    async def delete(self, url: str) -> None:
        # TODO: implement Supabase/S3 deletion when storage is production-ready
        pass
