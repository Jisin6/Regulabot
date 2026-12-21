"""Try a question in all three modes.

Usage: python -m app.retrieval.try_search "your question"
"""
import logging
import sys

from app.retrieval.search import search

logging.disable(logging.CRITICAL)
question = " ".join(sys.argv[1:])
for mode in ("vector", "keyword", "hybrid"):
    print(f"\n=== {mode} ===")
    for h in search(question, mode):
        snippet = h.content[:110].replace("\n", " ")
        print(f"[{h.score:.4f}] {h.document} p.{h.page}: {snippet}")
