"""Retrieval metrics. A hit counts when the expected (document, page) is in the results."""
from app.retrieval.types import Hit


def first_match_rank(hits: list[Hit], expected: list[dict]) -> int | None:
    """1-based rank of the first hit matching any expected {doc, page}, else None."""
    wanted = {(e["doc"], e["page"]) for e in expected}
    for rank, h in enumerate(hits, start=1):
        if (h.document, h.page) in wanted:
            return rank
    return None


def summarize(ranks: list[int | None], k: int) -> dict[str, float]:
    n = len(ranks)
    if n == 0:
        return {"n": 0, "hit_1": 0.0, "hit_k": 0.0, "mrr": 0.0}
    return {
        "n": n,
        "hit_1": sum(1 for r in ranks if r == 1) / n,
        "hit_k": sum(1 for r in ranks if r is not None and r <= k) / n,
        "mrr": sum(1 / r for r in ranks if r) / n,
    }
