"""Split page text into overlapping token windows.

Overlap keeps a sentence cut at a boundary retrievable from either neighbour.
Chunks never cross pages, so every citation points to one exact page.
"""
from dataclasses import dataclass

import tiktoken

from app.ingest.parse import Page

_enc = tiktoken.get_encoding("cl100k_base")


@dataclass
class Chunk:
    page: int
    idx: int  # position within the page, restarts at 0 on each page
    text: str


def chunk_text(text: str, size: int, overlap: int) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    tokens = _enc.encode(text)
    step = size - overlap
    out: list[str] = []
    for start in range(0, len(tokens), step):
        out.append(_enc.decode(tokens[start:start + size]))
        if start + size >= len(tokens):
            break
    return out


def chunk_pages(pages: list[Page], size: int, overlap: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for p in pages:
        for i, t in enumerate(chunk_text(p.text, size, overlap)):
            chunks.append(Chunk(page=p.number, idx=i, text=t))
    return chunks
