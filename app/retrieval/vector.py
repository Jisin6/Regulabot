"""Semantic search: embed the question, find the nearest chunk vectors (cosine)."""
from app.db import get_conn
from app.ingest.embed import embed_texts
from app.retrieval.types import Hit

_SQL = """
SELECT c.id, d.title, c.page, c.content, 1 - (c.embedding <=> %s) AS score
FROM chunks c JOIN documents d ON d.id = c.doc_id
ORDER BY c.embedding <=> %s
LIMIT %s
"""


def vector_search(query: str, k: int) -> list[Hit]:
    qvec = embed_texts([query])[0]
    with get_conn() as conn:
        rows = conn.execute(_SQL, (qvec, qvec, k)).fetchall()
    return [Hit(*r) for r in rows]
