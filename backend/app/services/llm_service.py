import logging
import re
from openai import OpenAI

from app.config.settings import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_REASONING_EFFORT,
    OPENROUTER_API_KEY,
    OPENROUTER_MODEL,
    LLM_TIMEOUT_SECONDS,
    LLM_MAX_RETRIES,
)

logger = logging.getLogger(__name__)


class LLMService:

    def __init__(self):
        # Checked here rather than at import so tools that don't call the LLM
        # (the indexer, the Docker build) work without keys
        if not GEMINI_API_KEY and not OPENROUTER_API_KEY:
            raise ValueError("Neither GEMINI_API_KEY nor OPENROUTER_API_KEY is set (.env or host secrets)")

        # 1. Primary: Google Gemini (using Google's official OpenAI-compatible endpoint)
        self.gemini_client = None
        if GEMINI_API_KEY:
            self.gemini_client = OpenAI(
                base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
                api_key=GEMINI_API_KEY,
                timeout=LLM_TIMEOUT_SECONDS,
                max_retries=LLM_MAX_RETRIES,
            )
        self.gemini_model = GEMINI_MODEL
        self.gemini_options = (
            {"reasoning_effort": GEMINI_REASONING_EFFORT} if GEMINI_REASONING_EFFORT else {}
        )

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

    def _call_gemini(self, messages: list[dict]) -> str:
        if not self.gemini_client:
            raise ValueError("GEMINI_API_KEY is not configured.")

        response = self.gemini_client.chat.completions.create(
            model=self.gemini_model,
            messages=messages,
            max_tokens=1500,
            temperature=0.2,
            **self.gemini_options,
        )
        return response.choices[0].message.content or ""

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

    def stream_response(self, messages: list[dict]):
        """Yield the reply in pieces as it is generated.

        Gemini is streamed. If it fails before producing any text, the
        OpenRouter fallback is used, returned as a single piece because its
        reasoning cleanup needs the full text.
        """
        if self.gemini_client:
            produced_text = False
            try:
                stream = self.gemini_client.chat.completions.create(
                    model=self.gemini_model,
                    messages=messages,
                    max_tokens=1500,
                    temperature=0.2,
                    stream=True,
                    **self.gemini_options,
                )
                for chunk in stream:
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
                    # Can't fall back mid-answer without repeating text
                    raise
                logger.warning("Gemini streaming failed (%s). Falling back to OpenRouter...", e)

        if self.openrouter_client:
            try:
                yield self._call_openrouter(messages)
                return
            except Exception as e:
                logger.error("OpenRouter also failed: %s", e)
                raise

        raise RuntimeError("No LLM provider succeeded (both Gemini and OpenRouter failed or not configured).")

    def generate_response(self, messages: list[dict]) -> str:
        """Generate a reply for an OpenAI-style message list (system, history, user)."""
        # Step 1: Try Gemini first
        if self.gemini_client:
            try:
                content = self._call_gemini(messages)
                if content:
                    return content.strip()
            except Exception as e:
                logger.warning("Gemini failed or out of quota (%s). Falling back to OpenRouter...", e)

        # Step 2: Fallback to OpenRouter
        if self.openrouter_client:
            try:
                return self._call_openrouter(messages)
            except Exception as e:
                logger.error("OpenRouter also failed: %s", e)
                raise

        raise RuntimeError("No LLM provider succeeded (both Gemini and OpenRouter failed or not configured).")
