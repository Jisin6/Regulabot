"""Print what the parser and chunker produce for one PDF.

Usage: python -m app.ingest.preview data/raw/yourfile.pdf
"""
import logging
import sys
from pathlib import Path

from app.config import settings
from app.ingest.chunk import chunk_pages
from app.ingest.parse import parse_pdf

logging.basicConfig(level=logging.INFO)

path = Path(sys.argv[1])
pages = parse_pdf(path)
chunks = chunk_pages(pages, settings.chunk_tokens, settings.chunk_overlap)
print(f"{path.name}: {len(pages)} pages with text, {len(chunks)} chunks")
for c in chunks[:3]:
    print(f"\n--- page {c.page}, chunk {c.idx} ---\n{c.text[:400]}")
