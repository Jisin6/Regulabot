from app.retrieval.fusion import rrf
from app.retrieval.types import Hit


def hit(i: int) -> Hit:
    return Hit(id=i, document="doc", page=i, content=f"chunk {i}", score=0.0)


def test_chunk_found_by_both_lists_beats_single_list_chunks():
    vector = [hit(1), hit(2), hit(3)]
    keyword = [hit(3), hit(2), hit(4)]
    top = rrf([vector, keyword], top_n=4)
    assert {h.id for h in top[:2]} == {2, 3}


def test_top_n_limit_and_no_duplicates():
    a = [hit(i) for i in range(1, 8)]
    b = [hit(i) for i in range(4, 11)]
    top = rrf([a, b], top_n=5)
    ids = [h.id for h in top]
    assert len(ids) == 5 and len(set(ids)) == 5


def test_empty_keyword_list_falls_back_to_vector_order():
    vector = [hit(1), hit(2), hit(3)]
    assert [h.id for h in rrf([vector, []], top_n=3)] == [1, 2, 3]
