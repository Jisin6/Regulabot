"""Score retrieval modes on the golden set (and optionally the refusal behaviour).

Usage: python -m eval.run_eval [--k 5] [--refusals]
"""
import argparse
import json
import logging
from pathlib import Path

from app.generation.answer import answer_question
from app.retrieval.search import search
from eval.metrics import first_match_rank, summarize

GOLDEN = Path("eval/golden.jsonl")
OUT_OF_SCOPE = Path("eval/out_of_scope.jsonl")
RESULTS = Path("eval/results.md")


def load(path: Path) -> list[dict]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8-sig").splitlines() if ln.strip()]


def main() -> None:
    logging.disable(logging.CRITICAL)
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=5)
    ap.add_argument("--refusals", action="store_true", help="also test out-of-scope questions (uses the LLM)")
    args = ap.parse_args()

    golden = load(GOLDEN)
    out = [
        f"## Retrieval evaluation ({len(golden)} questions)\n",
        f"| Mode | Hit@1 | Hit@{args.k} | MRR |",
        "|---|---|---|---|",
    ]
    hybrid_misses: list[str] = []
    for mode in ("vector", "keyword", "hybrid"):
        ranks = []
        for item in golden:
            hits = search(item["question"], mode, args.k)
            rank = first_match_rank(hits, item["expected"])
            ranks.append(rank)
            if mode == "hybrid" and rank is None:
                hybrid_misses.append(item["question"])
        s = summarize(ranks, args.k)
        out.append(f"| {mode} | {s['hit_1']:.0%} | {s['hit_k']:.0%} | {s['mrr']:.3f} |")

    if hybrid_misses:
        out.append("\nHybrid misses (inspect these):")
        out += [f"- {q}" for q in hybrid_misses]

    if args.refusals:
        oos = load(OUT_OF_SCOPE)
        refused = sum(1 for item in oos if not answer_question(item["question"]).answered)
        out.append(f"\nRefusal on out-of-scope questions: {refused}/{len(oos)}")

    text = "\n".join(out)
    print(text)
    RESULTS.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

