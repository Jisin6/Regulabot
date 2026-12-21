"""Keyword search with Postgres full-text search.

Good at exact terms vectors can blur (clause numbers, "CKYCR", "Aadhaar").
Terms are OR-ed: a question has many words, and requiring all of them would
return nothing. ts_rank_cd scores chunks matching more terms higher.
"""
import re

from app.db import get_conn
from app.retrieval.types import Hit

_SQL = """
SELECT c.id, d.title, c.page, c.content, ts_rank_cd(c.tsv, q) AS score
FROM chunks c
JOIN documents d ON d.id = c.doc_id,
     to_tsquery('english', %s) AS q
WHERE c.tsv @@ q
ORDER BY score DESC
LIMIT %s
"""


def keyword_search(query: str, k: int) -> list[Hit]:
    terms = re.findall(r"[A-Za-z0-9]+", query.lower())
    if not terms:
        return []
    tsquery = " | ".join(terms)  # only letters/digits survive, so this is injection-safe
    with get_conn() as conn:
        rows = conn.execute(_SQL, (tsquery, k)).fetchall()
    return [Hit(*r) for r in rows]
