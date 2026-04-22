"""File storage service — Supabase Storage with /tmp fallback for dev."""

import hashlib
import os
import uuid
from pathlib import Path

from fastapi import UploadFile

TMP_DIR = Path("/tmp/resume_uploads")
TMP_DIR.mkdir(parents=True, exist_ok=True)


def compute_file_hash(content: bytes) -> str:
    """SHA-256 hash of file content for deduplication."""
    return hashlib.sha256(content).hexdigest()


async def upload_file(file: UploadFile) -> str:
    """
    Upload a file and return a URL/path.
    Production: Supabase Storage (or S3).
    Dev fallback: save to /tmp/resumeuploads/ and return local path.
    """
    content = await file.read()
    file_hash = compute_file_hash(content)
    ext = _get_extension(file.filename or "")
    filename = f"{uuid.uuid4().hex}{ext}"

    # TODO: Production — use Supabase Storage or S3
    # Example with Supabase:
    #   from supabase import create_client
    #   supabase = create_client(url, key)
    #   supabase.storage.from_('resumes').upload(filename, content)
    #   return f"{settings.SUPABASE_URL}/storage/v1/object/resumes/{filename}"

    # Dev fallback: save to /tmp
    path = TMP_DIR / filename
    path.write_bytes(content)
    return f"file://{path}"


def get_local_file_path(url: str) -> Path | None:
    """Get local file path from a file:// URL. Returns None if not local."""
    if url.startswith("file://"):
        return Path(url[7:])
    return None


def download_file(url: str) -> bytes | None:
    """Download file content from a URL. Supports file:// URLs for dev."""
    path = get_local_file_path(url)
    if path and path.exists():
        return path.read_bytes()

    # TODO: Production — download from Supabase/S3
    #   import httpx
    #   async with httpx.AsyncClient() as client:
    #       resp = await client.get(url)
    #       return resp.content
    return None


def _get_extension(filename: str) -> str:
    """Get file extension with dot, or default to .bin."""
    _, ext = os.path.splitext(filename)
    return ext if ext else ".bin"
