"""Draft eval questions from random chunks using the LLM.

These are CANDIDATES. Review every one before using it: delete bad or ambiguous
questions, and add alternate acceptable pages (see docs in eval/README below).

Usage: python -m eval.make_candidates
"""
import json
import logging
from collections import Counter
from pathlib import Path

from app.db import get_conn
from app.generation.llm import complete

logging.disable(logging.CRITICAL)
PER_DOC = 3
TARGET = 30
OUT = Path("eval/candidates.jsonl")

PROMPT = """Below is a passage from an RBI regulatory document.
Write ONE question that a bank or fintech compliance officer might ask, which this passage answers.
Rules:
- Paraphrase; do not copy phrases from the passage.
- The question must make sense on its own: never say "this passage", "the document" or "above".
- Be specific to one requirement or rule.
- Output only the question."""


def main() -> None:
    with get_conn() as conn:
        conn.execute("SELECT setseed(0.42)")  # fixed seed -> reproducible sample
        rows = conn.execute(
            "SELECT d.title, c.page, c.content FROM chunks c JOIN documents d ON d.id = c.doc_id "
            "WHERE length(c.content) > 900 ORDER BY random() LIMIT 150"
        ).fetchall()

    per_doc: Counter[str] = Counter()
    picked = []
    for title, page, content in rows:
        if per_doc[title] >= PER_DOC:
            continue  # spread questions across documents
        per_doc[title] += 1
        picked.append((title, page, content))
        if len(picked) >= TARGET:
            break

    lines = []
    for title, page, content in picked:
        try:
            q = complete([
                {"role": "system", "content": PROMPT},
                {"role": "user", "content": content},
            ]).strip().strip('"')
        except Exception as exc:
            print("skipped one:", exc)
            continue
        print(f"- {q}   [{title} p.{page}]")
        lines.append(json.dumps({"question": q, "expected": [{"doc": title, "page": page}]},
                                ensure_ascii=False))
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {len(lines)} candidates to {OUT}")


if __name__ == "__main__":
    main()
