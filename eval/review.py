"""Review candidate questions one by one and save the keepers as the golden set.

Usage: python -m eval.review
Keys: Enter or y = keep, n = drop, q = stop and save what you kept so far.
"""
import json
from pathlib import Path

from app.db import get_conn

CANDIDATES = Path("eval/candidates.jsonl")
GOLDEN = Path("eval/golden.jsonl")
SIMILARITY = 0.90  # chunks this similar to the source count as equally correct answers
BAD_WORDS = ("passage", "above", "the text")

PAGE_SQL = """
SELECT c.content FROM chunks c JOIN documents d ON d.id = c.doc_id
WHERE d.title = %s AND c.page = %s ORDER BY c.chunk_idx
"""

# Near-duplicate pages in OTHER places (e.g. the same rule in the bank and NBFC KYC documents)
ALT_SQL = """
SELECT DISTINCT d2.title, c2.page
FROM chunks c1
JOIN documents d1 ON d1.id = c1.doc_id AND d1.title = %s AND c1.page = %s
JOIN chunks c2 ON c2.id <> c1.id
JOIN documents d2 ON d2.id = c2.doc_id
WHERE 1 - (c1.embedding <=> c2.embedding) >= %s
  AND NOT (d2.title = %s AND c2.page = %s)
"""


def main() -> None:
    items = [json.loads(ln) for ln in CANDIDATES.read_text(encoding="utf-8").splitlines() if ln.strip()]
    kept: list[dict] = []
    with get_conn() as conn:
        for i, item in enumerate(items, start=1):
            q = item["question"]
            exp = item["expected"][0]
            if any(w in q.lower() for w in BAD_WORDS):
                print(f"[{i}/{len(items)}] auto-skipped (unclear wording): {q}")
                continue

            rows = conn.execute(PAGE_SQL, (exp["doc"], exp["page"])).fetchall()
            text = "\n".join(r[0] for r in rows)
            print("=" * 80)
            print(f"[{i}/{len(items)}] QUESTION: {q}")
            print(f"SOURCE: {exp['doc']} p.{exp['page']}\n")
            print(text[:1100])

            choice = input("\nKeep? [Enter/y = keep, n = drop, q = quit] ").strip().lower()
            if choice == "q":
                break
            if choice == "n":
                continue

            alts = conn.execute(ALT_SQL, (exp["doc"], exp["page"], SIMILARITY, exp["doc"], exp["page"])).fetchall()
            if alts:
                print("  also accepting: " + ", ".join(f"{t} p.{p}" for t, p in alts))
            expected = [exp] + [{"doc": t, "page": p} for t, p in alts]
            kept.append({"question": q, "expected": expected})

    GOLDEN.write_text("\n".join(json.dumps(k, ensure_ascii=False) for k in kept) + "\n", encoding="utf-8")
    print(f"\nSaved {len(kept)} questions to {GOLDEN}")


if __name__ == "__main__":
    main()
