"""One entry point for all three retrieval modes (switchable for evaluation)."""
from typing import Literal

from app.config import settings
from app.retrieval.fusion import rrf
from app.retrieval.keyword import keyword_search
from app.retrieval.types import Hit
from app.retrieval.vector import vector_search

Mode = Literal["vector", "keyword", "hybrid"]


def search(query: str, mode: Mode = "hybrid", top_k: int | None = None) -> list[Hit]:
    top_k = top_k or settings.top_k_context
    n = settings.top_k_retrieve
    if mode == "vector":
        return vector_search(query, n)[:top_k]
    if mode == "keyword":
        return keyword_search(query, n)[:top_k]
    if mode == "hybrid":
        return rrf([vector_search(query, n), keyword_search(query, n)], top_n=top_k)
    raise ValueError(f"unknown mode: {mode}")
