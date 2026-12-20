"""Ingest every PDF in data/raw: parse -> chunk -> embed -> store.

Idempotent: a PDF already in `documents` is skipped, so re-running is safe.
Use --force to delete and re-ingest (needed after changing chunk size or model).

Usage: python -m app.ingest.run [--force]
"""
import argparse
import logging
import re
import time
from pathlib import Path

from app.config import settings
from app.db import get_conn
from app.ingest.chunk import chunk_pages
from app.ingest.embed import embed_texts
from app.ingest.parse import parse_pdf

logger = logging.getLogger(__name__)
RAW_DIR = Path("data/raw")


def guess_metadata(path: Path) -> tuple[str, str | None, int | None]:
    """Title/issuer/year from the file name, e.g. rbi_kyc_master_direction_2016.pdf."""
    stem = path.stem
    title = stem.replace("_", " ").strip()
    issuer = stem.split("_")[0].upper() if stem.lower().startswith(("rbi", "sebi")) else None
    years = re.findall(r"(?:19|20)\d{2}", stem)
    return title, issuer, int(years[-1]) if years else None


def ingest_pdf(path: Path, force: bool) -> str:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM documents WHERE source_file = %s", (path.name,)
        ).fetchone()
        if row and not force:
            return "skipped"
        if row:
            conn.execute("DELETE FROM documents WHERE id = %s", (row[0],))  # chunks cascade

        pages = parse_pdf(path)
        chunks = chunk_pages(pages, settings.chunk_tokens, settings.chunk_overlap)
        if not chunks:
            logger.warning("%s: no text extracted, skipping (scanned PDF?)", path.name)
            return "empty"

        vectors = embed_texts([c.text for c in chunks])

        title, issuer, year = guess_metadata(path)
        doc_id = conn.execute(
            "INSERT INTO documents (title, source_file, issuer, year) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (title, path.name, issuer, year),
        ).fetchone()[0]

        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO chunks (doc_id, page, chunk_idx, content, embedding) "
                "VALUES (%s, %s, %s, %s, %s)",
                [(doc_id, c.page, c.idx, c.text, v) for c, v in zip(chunks, vectors)],
            )
        logger.info("%s: %d pages, %d chunks", path.name, len(pages), len(chunks))
        return "ingested"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="re-ingest existing documents")
    args = parser.parse_args()

    pdfs = sorted(RAW_DIR.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"No PDFs found in {RAW_DIR.resolve()}")

    start = time.time()
    results: dict[str, int] = {}
    for pdf in pdfs:
        status = ingest_pdf(pdf, args.force)
        results[status] = results.get(status, 0) + 1
    logger.info("Done in %.0fs: %s", time.time() - start, results)


if __name__ == "__main__":
    main()
