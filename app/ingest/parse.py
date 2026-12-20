"""Extract clean text per page from a PDF, keeping page numbers for citations."""
import logging
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import pymupdf  # PyMuPDF

logger = logging.getLogger(__name__)

_DOT_LEADER = re.compile(r"\.{5,}")
_LONE_NUMBER = re.compile(r"\s*\d{1,3}\s*")


@dataclass
class Page:
    number: int  # 1-based, matches what a reader sees in the PDF viewer
    text: str


def is_toc_page(raw: str) -> bool:
    """Table-of-contents pages are mostly dot-leader lines ("Chapter I ..... 4").

    They match many queries by title but contain no answers, so we drop them.
    Using the share of lines (not a raw count) also catches short TOC tails.
    """
    lines = [ln for ln in raw.splitlines() if ln.strip()]
    leaders = sum(1 for ln in lines if _DOT_LEADER.search(ln))
    return leaders >= 3 and leaders / max(len(lines), 1) >= 0.4


def clean(text: str) -> str:
    text = re.sub(r"-\n(\w)", r"\1", text)   # re-join words hyphenated across lines
    lines = [ln for ln in text.splitlines() if not _LONE_NUMBER.fullmatch(ln)]  # stray page numbers
    text = "\n".join(lines)
    text = re.sub(r"[ \t]+", " ", text)      # collapse spaces/tabs
    text = re.sub(r"\n{3,}", "\n\n", text)   # collapse blank lines
    return text.strip()


def remove_repeated_lines(pages: list[Page], threshold: float = 0.5) -> list[Page]:
    """Drop short lines that repeat on most pages (headers, footers, page labels).

    Left in, they pollute every chunk and hurt retrieval.
    """
    if len(pages) < 4:
        return pages
    counts: Counter[str] = Counter()
    for p in pages:
        counts.update({ln.strip() for ln in p.text.splitlines() if ln.strip()})
    limit = threshold * len(pages)
    repeated = {ln for ln, c in counts.items() if c >= limit and len(ln) < 80}
    return [
        Page(p.number, "\n".join(ln for ln in p.text.splitlines() if ln.strip() not in repeated).strip())
        for p in pages
    ]


def parse_pdf(path: Path, min_chars: int = 20) -> list[Page]:
    pages: list[Page] = []
    with pymupdf.open(path) as doc:
        for i, page in enumerate(doc, start=1):
            raw = page.get_text("text")
            if is_toc_page(raw):
                logger.info("%s page %d looks like a table of contents, skipping", path.name, i)
                continue
            text = clean(raw)
            if len(text) < min_chars:
                logger.warning("%s page %d has almost no text (scanned?)", path.name, i)
                continue
            pages.append(Page(i, text))
    return remove_repeated_lines(pages)
