"""Shared result type for all retrieval modes."""
from dataclasses import dataclass


@dataclass
class Hit:
    id: int
    document: str
    page: int
    content: str
    score: float
