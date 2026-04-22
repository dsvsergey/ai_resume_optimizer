"""Semantic retrieval over a FAISS index."""

from __future__ import annotations

import faiss
import numpy as np


async def search(
    query: str,
    index: faiss.Index,
    chunks: list[str],
    top_k: int = 5,
) -> list[str]:
    """Return the top_k most relevant chunks for a query."""
    from app.rag.embeddings import get_embedding

    query_vec = np.array([await get_embedding(query)], dtype="float32")
    distances, indices = index.search(query_vec, top_k)
    return [chunks[i] for i in indices[0] if 0 <= i < len(chunks)]
