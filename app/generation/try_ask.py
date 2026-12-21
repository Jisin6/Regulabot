"""Ask one question end to end.

Usage: python -m app.generation.try_ask "your question"
"""
import logging
import sys

from app.generation.answer import answer_question

logging.disable(logging.CRITICAL)
result = answer_question(" ".join(sys.argv[1:]))
print(f"\nanswered={result.answered}  retrieval={result.retrieval_ms}ms  llm={result.llm_ms}ms\n")
print(result.text)
for s in result.sources:
    print(f"\n  [{s.id}] {s.document} p.{s.page}: {s.snippet[:120].replace(chr(10), ' ')}")
