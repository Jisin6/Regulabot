"""FastAPI app: /health, /ask, /documents."""
import logging
import time
from contextlib import asynccontextmanager

import openai
import psycopg
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse

from app.db import get_conn, open_pool, pool
from app.generation.answer import Answer, answer_question
from app.ingest.embed import embed_texts
from app.models import (
    AskRequest, AskResponse, DocumentOut, HealthResponse, SourceOut, Timings,
)

logger = logging.getLogger("regulabot.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    open_pool()
    embed_texts(["warm-up"])  # load the model now so the first real request is fast
    yield
    pool.close()


app = FastAPI(title="RegulaBot", version="0.1.0", lifespan=lifespan)


def log_query(question: str, result: Answer, total_ms: int) -> None:
    """Record each query for latency/refusal stats. Never fail the request over logging."""
    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO query_log (question, chunk_ids, answered, retrieval_ms, llm_ms, total_ms) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (question, result.chunk_ids, result.answered,
                 result.retrieval_ms, result.llm_ms, total_ms),
            )
    except Exception:
        logger.exception("could not write query_log")


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse("/docs")


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    try:
        with get_conn() as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return HealthResponse(status="ok", db=True)


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest) -> AskResponse:
    start = time.perf_counter()
    try:
        result = answer_question(req.question, req.mode, req.top_k)
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="Database unavailable")
    except openai.RateLimitError:
        raise HTTPException(status_code=429, detail="The language model is busy. Please try again in a few seconds.")
    except (openai.OpenAIError, RuntimeError) as exc:
        logger.error("LLM failure: %s", exc)
        raise HTTPException(status_code=502, detail="The language model is unavailable, try again shortly")

    total_ms = int((time.perf_counter() - start) * 1000)
    log_query(req.question, result, total_ms)
    return AskResponse(
        answer=result.text,
        answered=result.answered,
        sources=[SourceOut(**vars(s)) for s in result.sources],
        timings_ms=Timings(retrieval=result.retrieval_ms, llm=result.llm_ms, total=total_ms),
    )


@app.get("/documents", response_model=list[DocumentOut])
def documents() -> list[DocumentOut]:
    sql = (
        "SELECT d.id, d.title, d.issuer, d.year, count(c.id) "
        "FROM documents d LEFT JOIN chunks c ON c.doc_id = d.id "
        "GROUP BY d.id ORDER BY d.title"
    )
    try:
        with get_conn() as conn:
            rows = conn.execute(sql).fetchall()
    except psycopg.OperationalError:
        raise HTTPException(status_code=503, detail="Database unavailable")
    return [DocumentOut(id=r[0], title=r[1], issuer=r[2], year=r[3], chunks=r[4]) for r in rows]

