"""Retrieve -> prompt -> LLM -> grounded answer with citations (or a refusal)."""
import re
import time
from dataclasses import dataclass, field

from app.generation.llm import complete
from app.generation.prompt import build_messages
from app.retrieval.search import Mode, search
from app.retrieval.types import Hit

REFUSAL = "I couldn't find this in the indexed RBI documents."
_CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


@dataclass
class Source:
    id: int
    document: str
    page: int
    snippet: str


@dataclass
class Answer:
    text: str
    answered: bool
    sources: list[Source] = field(default_factory=list)
    retrieval_ms: int = 0
    llm_ms: int = 0
    chunk_ids: list[int] = field(default_factory=list)


def extract_citations(text: str, max_id: int) -> list[int]:
    """Passage numbers the model cited, in order of first use, ignoring invalid ones."""
    seen: list[int] = []
    for group in _CITATION.findall(text):
        for n in (int(x) for x in group.split(",")):
            if 1 <= n <= max_id and n not in seen:
                seen.append(n)
    return seen


def _sources(hits: list[Hit], cited: list[int]) -> list[Source]:
    return [
        Source(id=n, document=hits[n - 1].document, page=hits[n - 1].page,
               snippet=hits[n - 1].content[:300])
        for n in cited
    ]


def answer_question(question: str, mode: Mode = "hybrid", top_k: int | None = None) -> Answer:
    t0 = time.perf_counter()
    hits = search(question, mode, top_k)
    retrieval_ms = int((time.perf_counter() - t0) * 1000)
    ids = [h.id for h in hits]

    if not hits:
        return Answer(REFUSAL, False, retrieval_ms=retrieval_ms)

    t1 = time.perf_counter()
    text = complete(build_messages(question, hits))
    llm_ms = int((time.perf_counter() - t1) * 1000)

    if "NOT_FOUND" in text:
        return Answer(REFUSAL, False, [], retrieval_ms, llm_ms, ids)

    cited = extract_citations(text, len(hits))
    if not cited:
        # Rule: every answer must be traceable to a source. No citation = not grounded.
        return Answer(REFUSAL, False, [], retrieval_ms, llm_ms, ids)

    return Answer(text, True, _sources(hits, cited), retrieval_ms, llm_ms, ids)
