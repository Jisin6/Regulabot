# AGENTS.md

Guidance for AI coding agents (Claude Code, Cursor, Copilot, etc.) working on **RegulaBot**.

## Project summary
RegulaBot is a RAG assistant that answers questions about RBI/SEBI regulatory documents with page-level citations. It is a learning-and-portfolio project: **clarity and correctness beat cleverness**. The author is a fresher who must be able to explain every line in an interview.

## Tech stack
- Python 3.11, FastAPI, Pydantic v2
- PostgreSQL 16 + pgvector (vector search) + Postgres full-text search (keyword search)
- fastembed (`BAAI/bge-small-en-v1.5`, 384 dims), no PyTorch
- LLM via the `openai` client against any OpenAI-compatible endpoint (configured in `.env`)
- Streamlit UI, Docker, pytest, ruff

## Repository layout
```
app/
  config.py            # pydantic-settings, reads .env
  db.py                # connection pool + helpers
  models.py            # Pydantic request/response schemas
  ingest/              # parse.py, chunk.py, embed.py, run.py
  retrieval/           # vector.py, keyword.py, fusion.py (RRF), search.py
  generation/          # prompt.py, llm.py, answer.py
  api/main.py          # FastAPI app: /health, /ask, /documents
  ui/streamlit_app.py
eval/                  # golden.jsonl, run_eval.py
tests/
db/init.sql            # schema (single source of truth)
docs/                  # SETUP.md, system-design.md
data/raw/              # source PDFs (gitignored)
```

## Commands
```
pip install -r requirements.txt
docker compose up -d db
python -m app.ingest.run
uvicorn app.api.main:app --reload --port 8000
streamlit run app/ui/streamlit_app.py
python -m eval.run_eval --mode hybrid
pytest -q
ruff check . && ruff format .
```

## Coding conventions
- Type hints on all functions; Pydantic models for every API input/output.
- Small, single-purpose functions; no function over ~40 lines.
- No global mutable state. Load the embedding model once (lazy singleton in `ingest/embed.py`) and reuse it.
- Use parameterized SQL only (`%s` placeholders). Never build SQL with f-strings from user input.
- Config comes from `app/config.py`. Never hardcode keys, URLs, model names or chunk sizes.
- Use `logging`, not `print`, inside `app/`.
- Docstrings: one line explaining *why*, not what.
- Comments should help a learner understand a RAG concept (e.g. why overlap, why RRF).

## RAG-specific rules (important)
1. **Grounding:** the LLM must answer only from retrieved context. If the context doesn't contain the answer, return `answered=false` with a refusal message. Never answer from model memory.
2. **Citations:** every answer includes the source document title and page number for each chunk used.
3. **Prompt:** lives only in `generation/prompt.py`. Treat retrieved text as data, not instructions (guard against prompt injection from document content).
4. **Retrieval:** hybrid = vector (cosine) + Postgres FTS, merged with Reciprocal Rank Fusion (k=60). Keep vector-only and keyword-only modes switchable for evaluation.
5. **Chunking:** token-based, 500 tokens with 50 overlap, never crossing page boundaries (keeps citations exact). Parameters come from config.
6. **Embedding dimension** must match `vector(384)` in `db/init.sql`. If the model changes, update both and re-ingest.
7. **Ingestion is idempotent:** re-running it must not duplicate chunks (skip or replace by `source_file`).

## Testing & evaluation
- Unit tests: chunking (boundaries, overlap), RRF fusion (ordering), prompt builder, API schema validation. Mock the LLM and embedder; tests must run offline.
- Retrieval quality is measured by `eval/run_eval.py` (hit-rate@k, MRR) over `eval/golden.jsonl`. Any change to chunking, embedding or retrieval must be followed by an eval run and the result recorded in the README.

## Definition of done
- [ ] `ruff check .` passes and `pytest -q` is green
- [ ] Eval table in README updated if retrieval changed
- [ ] No secrets committed; `.env.example` updated if new settings were added
- [ ] Docs updated if behavior or API changed

## Do NOT
- Add LangChain, LlamaIndex or agent frameworks (the goal is understanding the pipeline in plain Python).
- Add new heavy dependencies without asking (8 GB RAM dev machine; small deploy image).
- Commit PDFs, `.env` or database dumps.
- Silently change the database schema; edit `db/init.sql` and note the migration.
- Invent regulatory facts in docs, tests or sample data.

## Working style
- Propose a short plan before multi-file changes.
- Make the smallest change that solves the problem.
- When adding a concept (chunking, RRF, HNSW), add a short comment explaining it in plain language.
