from __future__ import annotations

from functools import lru_cache
from typing import Sequence

from sentence_transformers import SentenceTransformer

from .config import settings


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load and cache the 384-dim sentence-transformers embedding model."""
    return SentenceTransformer(settings.embedding_model)


def embed_texts(texts: Sequence[str]) -> list[list[float]]:
    """Compute normalized 384-dimensional embeddings for document chunks."""
    if not texts:
        return []
    model = get_embedding_model()
    vectors = model.encode(
        list(texts),
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return [vec.tolist() for vec in vectors]


def embed_query(text: str) -> list[float]:
    """Compute a normalized 384-dimensional embedding for a user query."""
    model = get_embedding_model()
    vector = model.encode(
        text,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    return vector.tolist()
