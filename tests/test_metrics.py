from app.retrieval.types import Hit
from eval.metrics import first_match_rank, summarize


def hit(doc: str, page: int) -> Hit:
    return Hit(id=page, document=doc, page=page, content="", score=0.0)


def test_rank_is_one_based_and_none_when_missing():
    hits = [hit("a", 1), hit("b", 2), hit("c", 3)]
    assert first_match_rank(hits, [{"doc": "b", "page": 2}]) == 2
    assert first_match_rank(hits, [{"doc": "b", "page": 9}]) is None


def test_alternate_expected_pages_are_accepted():
    hits = [hit("a", 1), hit("nbfc", 41)]
    expected = [{"doc": "bank", "page": 42}, {"doc": "nbfc", "page": 41}]
    assert first_match_rank(hits, expected) == 2


def test_summarize_computes_hit_rates_and_mrr():
    s = summarize([1, 3, None, 2], k=2)
    assert s["hit_1"] == 0.25
    assert s["hit_k"] == 0.5
    assert abs(s["mrr"] - (1 + 1 / 3 + 0 + 1 / 2) / 4) < 1e-9
