import httpx
import openai
from fastapi.testclient import TestClient

from app.api import main
from app.generation.answer import Answer, Source

client = TestClient(main.app)  # no `with`: skips lifespan, so tests need no DB or model


def fake_answer(*args, **kwargs) -> Answer:
    return Answer("Ten years [1].", True, [Source(1, "doc", 7, "text")], 12, 800, [5])


def test_ask_returns_answer_sources_and_timings(monkeypatch):
    monkeypatch.setattr(main, "answer_question", fake_answer)
    monkeypatch.setattr(main, "log_query", lambda *a, **k: None)
    body = client.post("/ask", json={"question": "What is re-KYC periodicity?"}).json()
    assert body["answered"] is True
    assert body["sources"][0]["page"] == 7
    assert set(body["timings_ms"]) == {"retrieval", "llm", "total"}


def test_too_short_question_is_rejected():
    assert client.post("/ask", json={"question": "hi"}).status_code == 422


def test_unknown_mode_is_rejected():
    r = client.post("/ask", json={"question": "valid question", "mode": "magic"})
    assert r.status_code == 422


def test_llm_failure_becomes_502(monkeypatch):
    def boom(*a, **k):
        raise openai.APIConnectionError(request=httpx.Request("POST", "https://example.com"))

    monkeypatch.setattr(main, "answer_question", boom)
    r = client.post("/ask", json={"question": "valid question"})
    assert r.status_code == 502



def test_rate_limit_becomes_429(monkeypatch):
    def boom(*a, **k):
        raise openai.RateLimitError(
            "rate limited",
            response=httpx.Response(429, request=httpx.Request("POST", "https://example.com")),
            body=None,
        )

    monkeypatch.setattr(main, "answer_question", boom)
    assert client.post("/ask", json={"question": "valid question"}).status_code == 429
