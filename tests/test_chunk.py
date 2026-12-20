import pytest

from app.ingest.chunk import _enc, chunk_pages, chunk_text
from app.ingest.parse import Page


def test_empty_text_gives_no_chunks():
    assert chunk_text("", 100, 10) == []


def test_short_text_is_one_chunk():
    assert len(chunk_text("alpha beta gamma", 100, 10)) == 1


def test_chunks_respect_size_limit():
    chunks = chunk_text("alpha " * 1000, 100, 20)
    assert len(chunks) > 1
    assert all(len(_enc.encode(c)) <= 100 for c in chunks)


def test_consecutive_chunks_overlap():
    chunks = chunk_text("alpha " * 1000, 100, 20)
    first_tail = _enc.encode(chunks[0])[-20:]
    second_head = _enc.encode(chunks[1])[:20]
    assert first_tail == second_head


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_text("alpha", 10, 10)


def test_chunks_never_cross_pages():
    pages = [Page(3, "alpha " * 300), Page(4, "beta " * 300)]
    chunks = chunk_pages(pages, 100, 10)
    for c in chunks:
        assert ("alpha" in c.text) == (c.page == 3)
        assert ("beta" in c.text) == (c.page == 4)
    assert min(c.idx for c in chunks if c.page == 4) == 0
