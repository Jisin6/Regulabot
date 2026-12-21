"""Thin wrapper around any OpenAI-compatible chat endpoint (Groq, Gemini, ...)."""
import logging
from functools import lru_cache

from openai import OpenAI

from app.config import settings

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    # timeout: don't hang the API on a slow provider; max_retries: one automatic
    # retry with backoff on 429/5xx errors.
    return OpenAI(
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        timeout=30.0,
        max_retries=1,
    )


def complete(messages: list[dict[str, str]]) -> str:
    extra = {}
    if "gpt-oss" in settings.llm_model:
        extra["reasoning_effort"] = "low"  # short grounded answers don't need long reasoning
    resp = _client().chat.completions.create(
        model=settings.llm_model,
        messages=messages,
        temperature=0.1,
        max_tokens=1500,
        extra_body=extra or None,
    )
    text = (resp.choices[0].message.content or "").strip()
    if not text:
        raise RuntimeError("LLM returned an empty answer")
    return text
