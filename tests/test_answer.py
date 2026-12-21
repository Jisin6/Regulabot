from app.generation import answer as mod
from app.generation.answer import extract_citations
from app.retrieval.types import Hit


def hits(n: int = 3) -> list[Hit]:
    return [Hit(id=100 + i, document=f"doc{i}", page=i, content=f"text {i}", score=0.5)
            for i in range(1, n + 1)]


def test_extract_citations_handles_groups_duplicates_and_invalid_numbers():
    assert extract_citations("A [1]. B [2, 3]. C [1]. D [9].", max_id=3) == [1, 2, 3]


def test_cited_answer_returns_only_cited_sources(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: "Re-KYC is periodic [2].")
    result = mod.answer_question("q")
    assert result.answered
    assert [s.id for s in result.sources] == [2]
    assert result.sources[0].page == 2


def test_not_found_is_a_refusal(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: "NOT_FOUND")
    result = mod.answer_question("q")
    assert not result.answered and result.sources == []


def test_answer_without_citation_is_not_trusted(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: "It is probably every two years.")
    assert not mod.answer_question("q").answered


def test_no_hits_skips_the_llm(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: [])

    def boom(m):
        raise AssertionError("LLM must not be called without context")

    monkeypatch.setattr(mod, "complete", boom)
    assert not mod.answer_question("q").answered
