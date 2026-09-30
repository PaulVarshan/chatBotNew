from datetime import date, timedelta

import pytest
from fastapi import HTTPException

from app.api import rate_limit
from app.api.rate_limit import RateLimiter


class FakeClock:
    def __init__(self):
        self.now = 1000.0
        self.day = date(2026, 10, 1)

    def clock(self):
        return self.now

    def today(self):
        return self.day


def make_limiter(per_minute=0, per_day=0, total_per_day=0):
    clock = FakeClock()
    return RateLimiter(per_minute, per_day, total_per_day, clock=clock.clock, today=clock.today), clock


def test_per_minute_limit_blocks_then_recovers():
    limiter, clock = make_limiter(per_minute=2)
    limiter.check("a")
    limiter.check("a")

    with pytest.raises(HTTPException) as error:
        limiter.check("a")
    assert error.value.status_code == 429
    assert "Retry-After" in error.value.headers

    clock.now += 61
    limiter.check("a")


def test_limits_are_per_ip():
    limiter, _ = make_limiter(per_minute=1)
    limiter.check("a")
    limiter.check("b")

    with pytest.raises(HTTPException):
        limiter.check("a")


def test_per_day_limit_resets_next_day():
    limiter, clock = make_limiter(per_day=2)
    limiter.check("a")
    clock.now += 3600
    limiter.check("a")

    with pytest.raises(HTTPException):
        limiter.check("a")

    clock.day += timedelta(days=1)
    limiter.check("a")


def test_total_daily_cap_applies_to_everyone():
    limiter, _ = make_limiter(total_per_day=2)
    limiter.check("a")
    limiter.check("b")

    with pytest.raises(HTTPException) as error:
        limiter.check("c")
    assert "daily message limit" in error.value.detail


def test_forwarded_ip_is_used_behind_a_proxy(client, monkeypatch, fake_llm):
    monkeypatch.setattr(rate_limit, "limiter", RateLimiter(1, 0, 0))

    first = client.post("/api/chat", json={"message": "hi"}, headers={"X-Forwarded-For": "1.1.1.1, 10.0.0.1"})
    second = client.post("/api/chat", json={"message": "hi"}, headers={"X-Forwarded-For": "1.1.1.1"})
    other = client.post("/api/chat", json={"message": "hi"}, headers={"X-Forwarded-For": "2.2.2.2"})

    assert first.status_code == 200
    assert second.status_code == 429
    assert other.status_code == 200


def test_stream_endpoint_is_limited_too(client, monkeypatch, fake_llm):
    monkeypatch.setattr(rate_limit, "limiter", RateLimiter(1, 0, 0))

    assert client.post("/api/chat/stream", json={"message": "hi"}).status_code == 200
    response = client.post("/api/chat/stream", json={"message": "hi"})

    assert response.status_code == 429
    assert "too quickly" in response.json()["detail"]
