import logging
import re
import threading
import time

from openai import OpenAI

from app.config.settings import (
    GEMINI_API_KEYS,
    GEMINI_MODEL,
    GEMINI_REASONING_EFFORT,
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    LLM_TIMEOUT_SECONDS,
    LLM_MAX_RETRIES,
)

logger = logging.getLogger(__name__)

# How long to skip a Gemini model after it fails in a way that won't fix
# itself on the next request
DAILY_QUOTA_COOLDOWN = 3600    # daily quota used up: recheck hourly
DEFAULT_RATE_COOLDOWN = 60     # per-minute limit without a retry hint
BAD_REQUEST_COOLDOWN = 3600    # e.g. unsupported reasoning level (config error)


def parse_gemini_models(spec: str, default_effort: str | None) -> list[tuple[str, dict]]:
    """"a,b:low,c:none" -> [("a", {"reasoning_effort": default}), ("b", {...low}), ("c", {})]"""
    models = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        name, _, effort = item.partition(":")
        effort = effort.strip() or default_effort
        options = {} if not effort or effort == "none" else {"reasoning_effort": effort}
        models.append((name.strip(), options))
    return models


def _cooldown_for(error: Exception) -> float:
    """Seconds to skip a model after this error (0 = try it again next time)."""
    status = getattr(error, "status_code", None)
    message = str(error)
    if status == 429:
        if "PerDay" in message:
            return DAILY_QUOTA_COOLDOWN
        retry = re.search(r"retry in ([\d.]+)s", message)
        return float(retry.group(1)) if retry else DEFAULT_RATE_COOLDOWN
    if status == 400:
        return BAD_REQUEST_COOLDOWN
    return 0  # timeouts, 5xx: likely temporary


class LLMService:

    def __init__(self):
        # Checked here rather than at import so tools that don't call the LLM
        # (the indexer, the Docker build) work without keys
        if not GEMINI_API_KEYS and not OPENROUTER_API_KEY:
            raise ValueError("Neither GEMINI_API_KEY nor OPENROUTER_API_KEY is set (.env or host secrets)")

        # 1. Primary: Google Gemini (using Google's official OpenAI-compatible
        # endpoint). One client per key; each key's project has its own quota.
        self.gemini_clients = [
            OpenAI(
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                api_key=key,
                timeout=LLM_TIMEOUT_SECONDS,
                max_retries=LLM_MAX_RETRIES,
            )
            for key in GEMINI_API_KEYS
        ]
        self.gemini_models = parse_gemini_models(GEMINI_MODEL, GEMINI_REASONING_EFFORT)
        # (key number, model) -> time until which it is skipped
        self._cooldown_until: dict[tuple[int, str], float] = {}
        self._cooldown_lock = threading.Lock()
        self._clock = time.monotonic

        # 2. Fallback: OpenRouter
        self.openrouter_client = None
        if OPENROUTER_API_KEY:
            self.openrouter_client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=OPENROUTER_API_KEY,
                timeout=LLM_TIMEOUT_SECONDS,
                max_retries=LLM_MAX_RETRIES,
            )
        self.openrouter_model = OPENROUTER_MODEL

    # --- Gemini model rotation ------------------------------------------

    def _available_gemini_models(self) -> list[tuple[int, str, dict]]:
        """(key number, model, options) to try, fastest model first across all keys."""
        now = self._clock()
        with self._cooldown_lock:
            return [
                (key, name, options)
                for name, options in self.gemini_models
                for key in range(len(self.gemini_clients))
                if self._cooldown_until.get((key, name), 0) <= now
            ]

    def _gemini_failed(self, key: int, model: str, error: Exception):
        # Keys are logged by number, never by value
        cooldown = _cooldown_for(error)
        if cooldown:
            with self._cooldown_lock:
                self._cooldown_until[(key, model)] = self._clock() + cooldown
            logger.warning("Gemini %s (key %d) failed (%s). Skipping it for %ds.", model, key + 1, error, cooldown)
        else:
            logger.warning("Gemini %s (key %d) failed (%s). Trying the next option.", model, key + 1, error)

    def _gemini_request(self, key: int, model: str, options: dict, messages: list[dict], stream: bool):
        return self.gemini_clients[key].chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=1500,
            temperature=0.2,
            stream=stream,
            **options,
        )

    # --- OpenRouter fallback --------------------------------------------

    def _call_openrouter(self, messages: list[dict]) -> str:
        if not self.openrouter_client:
            raise ValueError("OPENROUTER_API_KEY is not configured.")

        payload = {
            "model": self.openrouter_model,
            "messages": messages,
            "max_tokens": 1500,
            "temperature": 0.2,
        }

        if "nemotron" in self.openrouter_model.lower():
            payload["extra_body"] = {"reasoning": {"exclude": True}}

        response = self.openrouter_client.chat.completions.create(**payload)
        content = response.choices[0].message.content or ""

        # Clean any residual reasoning blocks or thinking preambles if present
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL)
        content = re.sub(
            r"^Here's a thinking (?:process|checklist).*?\n\n(?=[A-Z0-9\*\#\-])",
            "",
            content,
            flags=re.DOTALL | re.IGNORECASE,
        )
        return content.strip()

    def _openrouter_fallback(self, messages: list[dict]) -> str:
        if self.openrouter_client:
            logger.warning("No Gemini model answered. Falling back to OpenRouter...")
            try:
                return self._call_openrouter(messages)
            except Exception as e:
                logger.error("OpenRouter also failed: %s", e)
                raise

        raise RuntimeError("No LLM provider succeeded (Gemini models and OpenRouter failed or not configured).")

    # --- Public API -----------------------------------------------------

    def stream_response(self, messages: list[dict]):
        """Yield the reply in pieces as it is generated.

        Gemini models are tried in order and streamed. A model that fails
        before producing any text is skipped for the next one. The OpenRouter
        fallback is returned as a single piece because its reasoning cleanup
        needs the full text.
        """
        for key, model, options in self._available_gemini_models():
            produced_text = False
            try:
                for chunk in self._gemini_request(key, model, options, messages, stream=True):
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta.content
                    if delta:
                        produced_text = True
                        yield delta
                if produced_text:
                    return
            except Exception as e:
                if produced_text:
                    # Can't switch models mid-answer without repeating text
                    raise
                self._gemini_failed(key, model, e)

        yield self._openrouter_fallback(messages)

    def generate_response(self, messages: list[dict]) -> str:
        """Generate a reply for an OpenAI-style message list (system, history, user)."""
        for key, model, options in self._available_gemini_models():
            try:
                response = self._gemini_request(key, model, options, messages, stream=False)
                content = response.choices[0].message.content or ""
                if content:
                    return content.strip()
            except Exception as e:
                self._gemini_failed(key, model, e)

        return self._openrouter_fallback(messages)
