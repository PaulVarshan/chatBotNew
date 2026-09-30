import sys
from pathlib import Path

import pytest

# Make the `app` package importable when pytest runs from any directory
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class FakeLLM:
    """Stands in for LLMService so tests never call the real APIs."""

    def __init__(self, reply="Fake answer.", fail=False):
        self.reply = reply
        self.fail = fail
        self.calls: list[list[dict]] = []

    def generate_response(self, messages):
        self.calls.append(messages)
        if self.fail:
            raise RuntimeError("LLM down")
        return self.reply

    def stream_response(self, messages):
        self.calls.append(messages)
        if self.fail:
            raise RuntimeError("LLM down")
        for word in self.reply.split(" "):
            yield word + " "


@pytest.fixture
def fake_llm(monkeypatch):
    from app.graph.nodes import get_rag_service

    rag_service = get_rag_service()
    llm = FakeLLM()
    monkeypatch.setattr(rag_service, "llm_service", llm)
    return llm


@pytest.fixture(autouse=True)
def no_rate_limits(monkeypatch):
    # The limiter is global; give every test a fresh, unlimited one.
    # test_rate_limit.py installs its own limits where needed.
    from app.api import rate_limit

    monkeypatch.setattr(rate_limit, "limiter", rate_limit.RateLimiter(0, 0, 0))


@pytest.fixture
def client():
    from fastapi.testclient import TestClient
    from app.main import app

    # Not used as a context manager, so the startup warmup thread doesn't run
    return TestClient(app)
