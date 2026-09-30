from types import SimpleNamespace

import pytest

from app.services.llm_service import LLMService

MESSAGES = [{"role": "user", "content": "hi"}]


def completion(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def stream_chunks(*pieces):
    return [SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=p))]) for p in pieces]


class FakeClient:
    def __init__(self, result=None, error=None):
        self.result, self.error = result, error
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def make_service(gemini, openrouter):
    service = LLMService.__new__(LLMService)
    service.gemini_client, service.gemini_model = gemini, "gemini-test"
    service.gemini_options = {}
    service.openrouter_client, service.openrouter_model = openrouter, "other-test"
    return service


def test_uses_gemini_when_it_works():
    openrouter = FakeClient(completion("from openrouter"))
    service = make_service(FakeClient(completion("from gemini")), openrouter)

    assert service.generate_response(MESSAGES) == "from gemini"
    assert openrouter.calls == 0


def test_falls_back_to_openrouter_when_gemini_fails():
    service = make_service(
        FakeClient(error=RuntimeError("quota")),
        FakeClient(completion("<think>hmm</think>from openrouter")),
    )

    assert service.generate_response(MESSAGES) == "from openrouter"


def test_raises_when_both_fail():
    service = make_service(FakeClient(error=RuntimeError("a")), FakeClient(error=RuntimeError("b")))

    with pytest.raises(RuntimeError):
        service.generate_response(MESSAGES)


def test_stream_yields_gemini_pieces():
    service = make_service(FakeClient(stream_chunks("Hel", "lo", None)), None)

    assert list(service.stream_response(MESSAGES)) == ["Hel", "lo"]


def test_stream_falls_back_before_any_text():
    service = make_service(
        FakeClient(error=RuntimeError("quota")),
        FakeClient(completion("fallback answer")),
    )

    assert list(service.stream_response(MESSAGES)) == ["fallback answer"]
