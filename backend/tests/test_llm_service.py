from types import SimpleNamespace

import pytest

from app.services.llm_service import LLMService, parse_gemini_models, parse_openrouter_models

MESSAGES = [{"role": "user", "content": "hi"}]


def completion(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def stream_chunks(*pieces):
    return [SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=p))]) for p in pieces]


class ApiError(Exception):
    def __init__(self, status_code, message=""):
        super().__init__(f"Error code: {status_code} - {message}")
        self.status_code = status_code


class FakeClient:
    """Returns/raises per model name; records every call."""

    def __init__(self, results):
        self.results = results  # model -> result, or exception to raise
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        result = self.results[kwargs["model"]]
        if isinstance(result, Exception):
            raise result
        return result


def make_service(
    gemini=None,
    openrouter=None,
    models="g1,g2",
    openrouter_models="other-test",
    groq=None,
    groq_models="groq1,groq2",
    clock=None,
):
    service = LLMService.__new__(LLMService)
    # gemini/groq/openrouter: one fake client, a list of them (one per key), or None
    service.gemini_clients = gemini if isinstance(gemini, list) else ([gemini] if gemini else [])
    service.gemini_models = parse_gemini_models(models, "minimal")
    service._cooldown_until = {}
    service._cooldown_lock = __import__("threading").Lock()
    service._clock = clock or (lambda: 1000.0)
    service.groq_clients = groq if isinstance(groq, list) else ([groq] if groq else [])
    service.groq_models = parse_gemini_models(groq_models, None)
    service.openrouter_clients = openrouter if isinstance(openrouter, list) else ([openrouter] if openrouter else [])
    service.openrouter_models = parse_openrouter_models(openrouter_models)
    return service


DAILY_429 = ApiError(429, "quotaId: 'GenerateRequestsPerDayPerProjectPerModel-FreeTier' Please retry in 48.7s.")
MINUTE_429 = ApiError(429, "quotaId: 'GenerateRequestsPerMinutePerProjectPerModel-FreeTier' Please retry in 12.5s.")


def test_parse_gemini_models():
    assert parse_gemini_models("a, b:low ,c:none,", "minimal") == [
        ("a", {"reasoning_effort": "minimal"}),
        ("b", {"reasoning_effort": "low"}),
        ("c", {}),
    ]
    assert parse_gemini_models("a", "") == [("a", {})]


def test_uses_first_gemini_model_when_it_works():
    gemini = FakeClient({"g1": completion("from g1"), "g2": completion("from g2")})
    openrouter = FakeClient({"other-test": completion("from openrouter")})
    service = make_service(gemini, openrouter)

    assert service.generate_response(MESSAGES) == "from g1"
    assert [c["model"] for c in gemini.calls] == ["g1"]
    assert gemini.calls[0]["reasoning_effort"] == "minimal"
    assert openrouter.calls == []


def test_quota_error_moves_to_next_model_and_skips_it_later():
    gemini = FakeClient({"g1": DAILY_429, "g2": completion("from g2")})
    service = make_service(gemini)

    assert service.generate_response(MESSAGES) == "from g2"
    assert service.generate_response(MESSAGES) == "from g2"
    # g1 was only tried once: it's in cooldown for the second request
    assert [c["model"] for c in gemini.calls] == ["g1", "g2", "g2"]


def test_per_minute_limit_cooldown_uses_retry_hint():
    now = [1000.0]
    gemini = FakeClient({"g1": MINUTE_429, "g2": completion("from g2")})
    service = make_service(gemini, clock=lambda: now[0])

    service.generate_response(MESSAGES)
    assert service._cooldown_until[(0, "g1")] == pytest.approx(1012.5)

    now[0] = 1013.0
    gemini.results["g1"] = completion("g1 is back")
    assert service.generate_response(MESSAGES) == "g1 is back"


def test_daily_quota_cooldown_is_an_hour():
    service = make_service(FakeClient({"g1": DAILY_429, "g2": completion("ok")}))
    service.generate_response(MESSAGES)

    assert service._cooldown_until[(0, "g1")] == pytest.approx(1000.0 + 3600)


def test_temporary_errors_do_not_cool_down():
    gemini = FakeClient({"g1": ApiError(503, "overloaded"), "g2": completion("from g2")})
    service = make_service(gemini)

    assert service.generate_response(MESSAGES) == "from g2"
    assert (0, "g1") not in service._cooldown_until


def test_per_model_reasoning_effort():
    gemini = FakeClient({"g1": DAILY_429, "g2": completion("ok")})
    service = make_service(gemini, models="g1,g2:low")
    service.generate_response(MESSAGES)

    assert gemini.calls[1]["reasoning_effort"] == "low"


def test_falls_back_to_openrouter_when_all_gemini_models_fail():
    gemini = FakeClient({"g1": DAILY_429, "g2": ApiError(400, "Thinking level MINIMAL is not supported")})
    openrouter = FakeClient({"other-test": completion("<think>hmm</think>from openrouter")})
    service = make_service(gemini, openrouter)

    assert service.generate_response(MESSAGES) == "from openrouter"


def test_raises_when_everything_fails():
    service = make_service(
        FakeClient({"g1": DAILY_429, "g2": DAILY_429}),
        FakeClient({"other-test": ApiError(500, "down")}),
    )

    with pytest.raises(Exception):
        service.generate_response(MESSAGES)


def test_stream_yields_gemini_pieces():
    service = make_service(FakeClient({"g1": stream_chunks("Hel", "lo", None)}), models="g1")

    assert list(service.stream_response(MESSAGES)) == ["Hel", "lo"]


def test_stream_moves_to_next_model_before_any_text():
    gemini = FakeClient({"g1": DAILY_429, "g2": stream_chunks("from ", "g2")})
    service = make_service(gemini)

    assert list(service.stream_response(MESSAGES)) == ["from ", "g2"]


def test_stream_falls_back_to_openrouter_as_one_piece():
    service = make_service(
        FakeClient({"g1": DAILY_429, "g2": DAILY_429}),
        FakeClient({"other-test": completion("fallback answer")}),
    )

    assert list(service.stream_response(MESSAGES)) == ["fallback answer"]


def test_second_key_is_tried_for_the_same_model_first():
    # Fastest model on every key before falling to a slower model
    key1 = FakeClient({"g1": DAILY_429, "g2": completion("key1 g2")})
    key2 = FakeClient({"g1": completion("key2 g1"), "g2": completion("key2 g2")})
    service = make_service([key1, key2])

    assert service.generate_response(MESSAGES) == "key2 g1"
    assert service.generate_response(MESSAGES) == "key2 g1"
    assert [c["model"] for c in key1.calls] == ["g1"]  # skipped once in cooldown


def test_quota_is_tracked_per_key():
    key1 = FakeClient({"g1": DAILY_429, "g2": completion("ok")})
    key2 = FakeClient({"g1": completion("key2 g1"), "g2": completion("ok")})
    service = make_service([key1, key2])
    service.generate_response(MESSAGES)

    assert (0, "g1") in service._cooldown_until
    assert (1, "g1") not in service._cooldown_until


def test_parse_openrouter_models():
    assert parse_openrouter_models("m1, m2 , ,m3") == ["m1", "m2", "m3"]


def test_openrouter_rotates_on_failure_and_cools_down_rate_limited_model():
    openrouter = FakeClient({
        "or1": MINUTE_429,
        "or2": completion("from or2"),
    })
    service = make_service(None, openrouter, openrouter_models="or1,or2")

    assert service.generate_response(MESSAGES) == "from or2"
    assert service.generate_response(MESSAGES) == "from or2"
    # or1 was only tried once because 429 put it in cooldown
    assert [c["model"] for c in openrouter.calls] == ["or1", "or2", "or2"]
    assert ("openrouter", 0, "or1") in service._cooldown_until


def test_openrouter_stream_rotates_on_failure():
    openrouter = FakeClient({
        "or1": ApiError(503, "overloaded"),
        "or2": completion("streamed from or2"),
    })
    service = make_service(None, openrouter, openrouter_models="or1,or2")

    assert list(service.stream_response(MESSAGES)) == ["streamed from or2"]
    assert [c["model"] for c in openrouter.calls] == ["or1", "or2"]
    assert ("openrouter", 0, "or1") not in service._cooldown_until


def test_openrouter_second_key_is_tried_for_same_model_first():
    key1 = FakeClient({"or1": MINUTE_429, "or2": completion("key1 or2")})
    key2 = FakeClient({"or1": completion("key2 or1"), "or2": completion("key2 or2")})
    service = make_service(None, [key1, key2], openrouter_models="or1,or2")

    assert service.generate_response(MESSAGES) == "key2 or1"
    assert service.generate_response(MESSAGES) == "key2 or1"
    assert [c["model"] for c in key1.calls] == ["or1"]
    assert ("openrouter", 0, "or1") in service._cooldown_until
    assert ("openrouter", 1, "or1") not in service._cooldown_until


def test_groq_runs_after_gemini_and_falls_back_to_openrouter():
    groq = FakeClient({"groq1": MINUTE_429, "groq2": completion("from groq2")})
    openrouter = FakeClient({"other-test": completion("from openrouter")})
    service = make_service(None, openrouter, groq=groq)

    assert service.generate_response(MESSAGES) == "from groq2"
    assert ("groq", 0, "groq1") in service._cooldown_until
    assert openrouter.calls == []

    # Now fail groq2 too -> falls back to openrouter
    groq.results["groq2"] = ApiError(503, "down")
    assert service.generate_response(MESSAGES) == "from openrouter"


def test_groq_streams_pieces():
    groq = FakeClient({"groq1": stream_chunks("Hi ", "there")})
    service = make_service(None, groq=groq, groq_models="groq1:low")

    assert list(service.stream_response(MESSAGES)) == ["Hi ", "there"]
    assert groq.calls[0]["reasoning_effort"] == "low"
