"""In-memory rate limiting for the chat endpoints.

Good enough for a single server process (one Hugging Face Space). Counts
reset when the server restarts; use Redis or similar if you ever run
several instances.
"""
import threading
import time
from collections import deque
from datetime import date

from fastapi import HTTPException, Request

from app.config.settings import (
    RATE_LIMIT_PER_MINUTE,
    RATE_LIMIT_PER_DAY,
    RATE_LIMIT_TOTAL_PER_DAY,
)


def client_ip(request: Request) -> str:
    # Behind a proxy (Hugging Face, Vercel, ...) the real client is the first
    # X-Forwarded-For entry. Clients can fake this header to dodge the per-IP
    # limits, which is why there is also a global daily cap.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


class RateLimiter:

    def __init__(self, per_minute: int, per_day: int, total_per_day: int, clock=time.monotonic, today=date.today):
        self.per_minute = per_minute
        self.per_day = per_day
        self.total_per_day = total_per_day
        self._clock = clock
        self._today = today
        self._lock = threading.Lock()
        self._recent: dict[str, deque] = {}
        self._day = today()
        self._daily: dict[str, int] = {}
        self._total = 0

    def check(self, key: str):
        """Count one request for key, or raise HTTP 429 if a limit is reached."""
        with self._lock:
            now = self._clock()

            if self._today() != self._day:
                self._day = self._today()
                self._daily.clear()
                self._recent.clear()
                self._total = 0

            if self.total_per_day and self._total >= self.total_per_day:
                raise HTTPException(
                    status_code=429,
                    detail="EPBot has reached its daily message limit. Please try again tomorrow.",
                )

            if self.per_day and self._daily.get(key, 0) >= self.per_day:
                raise HTTPException(
                    status_code=429,
                    detail="You've reached today's message limit. Please try again tomorrow.",
                )

            recent = self._recent.setdefault(key, deque())
            while recent and now - recent[0] >= 60:
                recent.popleft()
            if self.per_minute and len(recent) >= self.per_minute:
                retry_after = int(60 - (now - recent[0])) + 1
                raise HTTPException(
                    status_code=429,
                    detail=f"You're sending messages too quickly. Please wait {retry_after} seconds.",
                    headers={"Retry-After": str(retry_after)},
                )

            recent.append(now)
            self._daily[key] = self._daily.get(key, 0) + 1
            self._total += 1


limiter = RateLimiter(RATE_LIMIT_PER_MINUTE, RATE_LIMIT_PER_DAY, RATE_LIMIT_TOTAL_PER_DAY)


def rate_limit(request: Request):
    """FastAPI dependency for the chat endpoints."""
    limiter.check(client_ip(request))
