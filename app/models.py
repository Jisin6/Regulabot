"""Request/response schemas: the API contract, validated by Pydantic."""
from typing import Literal

from pydantic import BaseModel, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    mode: Literal["vector", "keyword", "hybrid"] = "hybrid"
    top_k: int = Field(default=5, ge=1, le=10)


class SourceOut(BaseModel):
    id: int
    document: str
    page: int
    snippet: str


class Timings(BaseModel):
    retrieval: int
    llm: int
    total: int


class AskResponse(BaseModel):
    answer: str
    answered: bool
    sources: list[SourceOut]
    timings_ms: Timings


class DocumentOut(BaseModel):
    id: int
    title: str
    issuer: str | None
    year: int | None
    chunks: int


class HealthResponse(BaseModel):
    status: str
    db: bool
