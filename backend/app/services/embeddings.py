from __future__ import annotations

import hashlib
import math
from typing import List, Optional, Tuple

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """Compute cosine similarity between two equal-length float vectors."""
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return max(-1.0, min(1.0, dot / (norm_a * norm_b)))


def _hashed_bow_embedding(text: str, dim: int) -> List[float]:
    """Lightweight deterministic fallback embedding when no ML/API model is available."""
    vec = [0.0] * dim
    tokens = [tok.lower() for tok in text.split() if len(tok) > 1]
    for tok in tokens:
        digest = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:8], 16)
        idx = digest % dim
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec))
    if norm > 0:
        vec = [v / norm for v in vec]
    return vec


def generate_embedding(
    text: str,
    settings: Settings,
) -> Tuple[Optional[List[float]], Optional[str]]:
    """Generate a vector embedding for semantic candidate matching.

    Degrades gracefully: if EMBEDDING_PROVIDER is unavailable or fails,
    logs a warning and falls back to a deterministic hashed vector so the
    rest of the screening pipeline keeps working.
    """
    if settings.EMBEDDING_PROVIDER == "disabled" or not text.strip():
        return None, None

    if settings.EMBEDDING_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=settings.OPENAI_API_KEY, timeout=30)
            resp = client.embeddings.create(
                model=settings.OPENAI_EMBEDDING_MODEL,
                input=text[:8000],
                dimensions=settings.EMBEDDING_DIMENSIONS,
            )
            return resp.data[0].embedding, settings.OPENAI_EMBEDDING_MODEL
        except Exception as exc:
            logger.warning("openai_embedding_failed_falling_back", error=str(exc))

    if settings.EMBEDDING_PROVIDER == "local":
        try:
            from sentence_transformers import SentenceTransformer

            model = SentenceTransformer(settings.LOCAL_EMBEDDING_MODEL)
            emb = model.encode(text[:4000], normalize_embeddings=True)
            return emb.tolist(), settings.LOCAL_EMBEDDING_MODEL
        except Exception as exc:
            logger.warning(
                "local_sentence_transformer_unavailable_using_hash_fallback",
                error=str(exc),
            )

    return _hashed_bow_embedding(text, settings.EMBEDDING_DIMENSIONS), "hash-bow-fallback"
