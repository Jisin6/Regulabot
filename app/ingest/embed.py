"""Turn text into 384-dim vectors with a small local ONNX model (no PyTorch, no GPU)."""
from functools import lru_cache

import numpy as np
from fastembed import TextEmbedding

from app.config import settings


@lru_cache(maxsize=1)
def _model() -> TextEmbedding:
    # Loaded once and reused: model start-up is the slow part, not embedding.
    return TextEmbedding(settings.embed_model)


def embed_texts(texts: list[str], batch_size: int = 32) -> list[np.ndarray]:
    """Embed passages in small batches to keep RAM low on an 8 GB laptop."""
    vectors = list(_model().embed(texts, batch_size=batch_size))
    if vectors and len(vectors[0]) != settings.embed_dim:
        raise ValueError(
            f"Model returned {len(vectors[0])} dims but the DB column is vector({settings.embed_dim})"
        )
    return vectors
