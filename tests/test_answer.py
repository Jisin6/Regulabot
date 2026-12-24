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


def test_not_found_is_a_refusal_without_retry(monkeypatch):
    calls = []
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: calls.append(1) or "NOT_FOUND")
    result = mod.answer_question("q")
    assert not result.answered and result.sources == []
    assert len(calls) == 1


def test_uncited_answer_is_retried_and_accepted_when_the_retry_cites(monkeypatch):
    replies = iter(["It is probably ten years.", "Ten years [1]."])
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: next(replies))
    result = mod.answer_question("q")
    assert result.answered and [s.id for s in result.sources] == [1]


def test_answer_still_uncited_after_retry_is_refused(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: "It is probably every two years.")
    assert not mod.answer_question("q").answered


def test_no_hits_skips_the_llm(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: [])

    def boom(m):
        raise AssertionError("LLM must not be called without context")

    monkeypatch.setattr(mod, "complete", boom)
    assert not mod.answer_question("q").answered


def test_fullwidth_brackets_and_odd_spaces_are_normalised(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: "Ten\u202fyears\u2011ok \u30101\u3011.")
    result = mod.answer_question("q")
    assert result.answered
    assert "[1]" in result.text and "\u202f" not in result.text



def test_line_refs_inside_citation_markers_are_stripped(monkeypatch):
    monkeypatch.setattr(mod, "search", lambda *a, **k: hits())
    monkeypatch.setattr(mod, "complete", lambda m: "Ten years [1\u2020L1-L3][2\u2020L4-L5].")
    result = mod.answer_question("q")
    assert result.answered
    assert [s.id for s in result.sources] == [1, 2]
    assert "\u2020" not in result.text and "[1]" in result.text
