import logging
import re
import threading
import time

from openai import OpenAI

from app.config.settings import (
    GEMINI_API_KEYS,
    GEMINI_MODEL,
    GEMINI_REASONING_EFFORT,
    GROQ_API_KEYS,
    GROQ_MODEL,
    OPENROUTER_API_KEYS,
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


def parse_models(spec: str) -> list[str]:
    """"a, b , " -> ["a", "b"]"""
    return [item.strip() for item in spec.split(",") if item.strip()]


parse_openrouter_models = parse_models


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
    if status in (400, 404):
        return BAD_REQUEST_COOLDOWN
    return 0  # timeouts, 5xx: likely temporary


class LLMService:

    def __init__(self):
        # Checked here rather than at import so tools that don't call the LLM
        # (the indexer, the Docker build) work without keys
        if not GEMINI_API_KEYS and not GROQ_API_KEYS and not OPENROUTER_API_KEYS:
            raise ValueError("Neither GEMINI_API_KEY, GROQ_API_KEY, nor OPENROUTER_API_KEY is set (.env or host secrets)")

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
        # (key number, model) for Gemini or (provider, key number, model) -> cooldown until
        self._cooldown_until: dict[tuple, float] = {}
        self._cooldown_lock = threading.Lock()
        self._clock = time.monotonic

        # 2. Secondary: Groq (fast free tier, OpenAI-compatible)
        self.groq_clients = [
            OpenAI(
                base_url="https://api.groq.com/openai/v1",
                api_key=key,
                timeout=LLM_TIMEOUT_SECONDS,
                max_retries=LLM_MAX_RETRIES,
            )
            for key in GROQ_API_KEYS
        ]
        self.groq_models = parse_gemini_models(GROQ_MODEL, None)

        # 3. Fallback: OpenRouter (one client per key)
        self.openrouter_clients = [
            OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=key,
                timeout=LLM_TIMEOUT_SECONDS,
                max_retries=LLM_MAX_RETRIES,
            )
            for key in OPENROUTER_API_KEYS
        ]
        self.openrouter_models = parse_models(OPENROUTER_MODEL)

    # --- Shared rotation helpers ----------------------------------------

    @staticmethod
    def _cooldown_key(provider: str, key: int, model: str) -> tuple:
        return (key, model) if provider == "gemini" else (provider, key, model)

    def _available_models(self, provider: str, clients: list, models: list) -> list[tuple[int, str, dict]]:
        """(key number, model, options) to try, first model across all keys."""
        if not clients:
            return []
        now = self._clock()
        with self._cooldown_lock:
            result = []
            for item in models:
                name, options = item if isinstance(item, tuple) else (item, {})
                for key in range(len(clients)):
                    if self._cooldown_until.get(self._cooldown_key(provider, key, name), 0) <= now:
                        result.append((key, name, options))
            return result

    def _provider_failed(self, provider: str, key: int, model: str, error: Exception):
        # Keys are logged by number, never by value
        cooldown = _cooldown_for(error)
        label = provider.capitalize()
        if cooldown:
            with self._cooldown_lock:
                self._cooldown_until[self._cooldown_key(provider, key, model)] = self._clock() + cooldown
            logger.warning("%s %s (key %d) failed (%s). Skipping it for %ds.", label, model, key + 1, error, cooldown)
        else:
            logger.warning("%s %s (key %d) failed (%s). Trying the next option.", label, model, key + 1, error)

    def _chat_request(self, client: OpenAI, model: str, options: dict, messages: list[dict], stream: bool):
        return client.chat.completions.create(
            model=model,
            messages=messages,
            max_tokens=1500,
            temperature=0.2,
            stream=stream,
            **options,
        )

    def _stream_provider(self, provider: str, clients: list, models: list, messages: list[dict]):
        """Yield streamed tokens from a provider; returns True if any text was produced."""
        for key, model, options in self._available_models(provider, clients, models):
            produced_text = False
            try:
                for chunk in self._chat_request(clients[key], model, options, messages, stream=True):
                    if not chunk.choices:
                        continue
                    delta = chunk.choices[0].delta.content
                    if delta:
                        produced_text = True
                        yield delta
                if produced_text:
                    return True
            except Exception as e:
                if produced_text:
                    # Can't switch models mid-answer without repeating text
                    raise
                self._provider_failed(provider, key, model, e)
        return False

    def _generate_provider(self, provider: str, clients: list, models: list, messages: list[dict]) -> str | None:
        for key, model, options in self._available_models(provider, clients, models):
            try:
                response = self._chat_request(clients[key], model, options, messages, stream=False)
                content = response.choices[0].message.content or ""
                if content:
                    return content.strip()
            except Exception as e:
                self._provider_failed(provider, key, model, e)
        return None

    # --- OpenRouter fallback --------------------------------------------

    def _call_openrouter(self, key: int, messages: list[dict], model: str) -> str:
        payload = {
            "model": model,
            "messages": messages,
            "max_tokens": 1500,
            "temperature": 0.2,
        }

        if "nemotron" in model.lower():
            payload["extra_body"] = {"reasoning": {"exclude": True}}

        response = self.openrouter_clients[key].chat.completions.create(**payload)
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
        if self.openrouter_clients:
            logger.warning("Falling back to OpenRouter...")
            last_error = None
            for key, model, _ in self._available_models("openrouter", self.openrouter_clients, self.openrouter_models):
                try:
                    content = self._call_openrouter(key, messages, model)
                    if content:
                        return content
                except Exception as e:
                    last_error = e
                    self._provider_failed("openrouter", key, model, e)

            if last_error is not None:
                logger.error("All OpenRouter models failed: %s", last_error)
                raise last_error
            raise RuntimeError("No OpenRouter model available (all models are in cooldown or none configured).")

        raise RuntimeError("No LLM provider succeeded (Gemini, Groq, and OpenRouter failed or not configured).")

    # --- Public API -----------------------------------------------------

    def stream_response(self, messages: list[dict]):
        """Yield the reply in pieces as it is generated.

        Gemini, then Groq models are tried in order and streamed. A model that
        fails before producing any text is skipped for the next one. The
        OpenRouter fallback is returned as a single piece because its reasoning
        cleanup needs the full text.
        """
        for provider, clients, models in (
            ("gemini", self.gemini_clients, self.gemini_models),
            ("groq", self.groq_clients, self.groq_models),
        ):
            if (yield from self._stream_provider(provider, clients, models, messages)):
                return

        yield self._openrouter_fallback(messages)

    def generate_response(self, messages: list[dict]) -> str:
        """Generate a reply for an OpenAI-style message list (system, history, user)."""
        for provider, clients, models in (
            ("gemini", self.gemini_clients, self.gemini_models),
            ("groq", self.groq_clients, self.groq_models),
        ):
            content = self._generate_provider(provider, clients, models, messages)
            if content:
                return content

        return self._openrouter_fallback(messages)
