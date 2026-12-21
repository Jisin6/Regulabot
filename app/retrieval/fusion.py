"""Reciprocal Rank Fusion: merge ranked lists without comparing their raw scores.

Vector scores (cosine) and keyword scores (ts_rank) are on different scales, so
we only use each chunk's RANK in each list: score = sum(1 / (k + rank)).
A chunk found by both searches beats one found by only one.
"""
from dataclasses import replace

from app.retrieval.types import Hit


def rrf(rankings: list[list[Hit]], k: int = 60, top_n: int = 5) -> list[Hit]:
    scores: dict[int, float] = {}
    first_seen: dict[int, Hit] = {}
    for ranking in rankings:
        for rank, hit in enumerate(ranking, start=1):
            scores[hit.id] = scores.get(hit.id, 0.0) + 1.0 / (k + rank)
            first_seen.setdefault(hit.id, hit)
    best = sorted(scores, key=scores.get, reverse=True)[:top_n]
    return [replace(first_seen[i], score=scores[i]) for i in best]
