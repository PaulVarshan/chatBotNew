"""End-to-end checks against the real LLM providers.

Skipped by default because they use API quota. Run with:
    $env:RUN_LIVE_TESTS=1; .\\.venv\\Scripts\\python.exe -m pytest -m live
"""
import os

import pytest

pytestmark = [
    pytest.mark.live,
    pytest.mark.skipif(not os.getenv("RUN_LIVE_TESTS"), reason="set RUN_LIVE_TESTS=1 to call the real LLM"),
]


def test_follow_up_question_uses_history(client):
    first = "How can I extend my visa?"
    answer = client.post("/api/chat", json={"message": first}).json()["response"]

    history = [{"role": "user", "content": first}, {"role": "assistant", "content": answer}]
    follow_up = client.post(
        "/api/chat", json={"message": "How much does it cost?", "history": history}
    ).json()

    assert "visa" in follow_up["response"].lower()
    assert follow_up["sources"]
