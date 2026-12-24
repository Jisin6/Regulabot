"""Retrieve -> prompt -> LLM -> grounded answer with citations (or a refusal)."""
import logging
import re
import time
from dataclasses import dataclass, field

from app.generation.llm import complete
from app.generation.prompt import build_messages
from app.retrieval.search import Mode, search
from app.retrieval.types import Hit

logger = logging.getLogger("regulabot.answer")

REFUSAL = "I couldn't find this in the indexed RBI documents."
RETRY_NOTE = (
    "Your previous reply had no passage citations. Answer again using only the context, "
    "and cite each statement with its passage number like [1]. If the context does not "
    "contain the answer, reply with exactly: NOT_FOUND"
)
# The model likes typographic characters (full-width brackets, narrow spaces); normalise them
# so citations are recognised and the UI shows clean text.
_NORMALIZE = str.maketrans({
    "\u202f": " ", "\u00a0": " ", "\u2011": "-", "\u3010": "[", "\u3011": "]",
})
_CITATION = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
# The model sometimes adds line refs inside the marker, e.g. [1<dagger>L1-L3]; keep just [1]
_LINE_REFS = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\s*\u2020[^\]]*\]")


def _ask(messages: list[dict[str, str]]) -> str:
    text = complete(messages).translate(_NORMALIZE)
    return _LINE_REFS.sub(r"[\1]", text)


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


def _judge(text: str, n_hits: int) -> tuple[bool, list[int]]:
    """(model said NOT_FOUND, passage numbers it cited)."""
    if "NOT_FOUND" in text:
        return True, []
    return False, extract_citations(text, n_hits)


def answer_question(question: str, mode: Mode = "hybrid", top_k: int | None = None) -> Answer:
    t0 = time.perf_counter()
    hits = search(question, mode, top_k)
    retrieval_ms = int((time.perf_counter() - t0) * 1000)
    ids = [h.id for h in hits]

    if not hits:
        return Answer(REFUSAL, False, retrieval_ms=retrieval_ms)

    messages = build_messages(question, hits)
    t1 = time.perf_counter()
    text = _ask(messages)
    not_found, cited = _judge(text, len(hits))

    if not not_found and not cited:
        # The model answered but forgot to cite. One reminder usually fixes it.
        logger.warning("reply had no citations, retrying once: %r", text[:300])
        messages += [{"role": "assistant", "content": text}, {"role": "user", "content": RETRY_NOTE}]
        text = _ask(messages)
        not_found, cited = _judge(text, len(hits))
    llm_ms = int((time.perf_counter() - t1) * 1000)

    if not_found or not cited:
        reason = "model said NOT_FOUND" if not_found else "no citations after retry"
        logger.warning("refusing (%s). raw reply: %r", reason, text[:300])
        return Answer(REFUSAL, False, [], retrieval_ms, llm_ms, ids)

    return Answer(text, True, _sources(hits, cited), retrieval_ms, llm_ms, ids)
