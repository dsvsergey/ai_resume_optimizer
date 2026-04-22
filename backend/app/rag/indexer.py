"""FAISS index build, save, and load."""

from __future__ import annotations

import json
from pathlib import Path

import faiss
import numpy as np

from app.core.config import settings


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping word-count chunks."""
    words = text.split()
    chunks: list[str] = []
    step = chunk_size - overlap
    for i in range(0, len(words), step):
        chunk = " ".join(words[i : i + chunk_size])
        if chunk:
            chunks.append(chunk)
    return chunks


async def build_index(chunks: list[str]) -> tuple[faiss.Index, list[str]]:
    """Embed chunks and build a flat L2 FAISS index."""
    from app.rag.embeddings import get_embeddings

    embeddings = await get_embeddings(chunks)
    vectors = np.array(embeddings, dtype="float32")
    dim = vectors.shape[1]
    index = faiss.IndexFlatL2(dim)
    index.add(vectors)
    return index, chunks


def save_index(index: faiss.Index, chunks: list[str], user_id: str) -> None:
    """Persist an index + chunk list for a user to disk."""
    path = Path(settings.FAISS_INDEX_DIR) / user_id
    path.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(path / "index.faiss"))
    (path / "chunks.json").write_text(json.dumps(chunks))


def load_index(user_id: str) -> tuple[faiss.Index, list[str]] | None:
    """Load a previously saved index for a user. Returns None if not found."""
    path = Path(settings.FAISS_INDEX_DIR) / user_id
    if not (path / "index.faiss").exists():
        return None
    index = faiss.read_index(str(path / "index.faiss"))
    chunks = json.loads((path / "chunks.json").read_text())
    return index, chunks
