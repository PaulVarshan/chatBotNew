import os
from pathlib import Path
from dotenv import load_dotenv

# backend/ directory — all paths are resolved from here so the app works
# no matter which directory uvicorn is started from.
BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")

# Knowledge base
KNOWLEDGE_BASE_DIR = BASE_DIR / "knowledge_base" / "curated"
CHROMA_DB_DIR = BASE_DIR / "knowledge_base" / "chroma_db"

# Retrieval: chunks farther than RAG_MAX_DISTANCE (cosine) are treated as
# unrelated. Measured on this knowledge base: on-topic questions score
# <= ~0.71, off-topic ones >= ~0.80. Top 5 contained an answering chunk for
# all 20 test questions (top 4: 19), so 6 leaves some margin.
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "6"))
RAG_MAX_DISTANCE = float(os.getenv("RAG_MAX_DISTANCE", "0.78"))
# Looser limit for chunks sharing a meaningful word with the question: the
# embedding underrates rare terms ("can u tell me about tuk tuks" -> 0.79).
RAG_KEYWORD_MAX_DISTANCE = float(os.getenv("RAG_KEYWORD_MAX_DISTANCE", "0.90"))
# ONNX threads for embeddings. 1 is fastest on small/shared CPUs (free hosts);
# raise it only on a machine with dedicated cores.
EMBEDDING_THREADS = int(os.getenv("EMBEDDING_THREADS", "1"))

# Primary LLM: Google Gemini
def _api_keys(prefix: str) -> list[str]:
    # PREFIX, then any PREFIX_* env vars sorted by name (also supports comma-separated keys).
    names = [prefix] + sorted(k for k in os.environ if k.startswith(f"{prefix}_"))
    keys = []
    for name in names:
        for key in (os.getenv(name) or "").split(","):
            if key.strip() and key.strip() not in keys:
                keys.append(key.strip())
    return keys


GEMINI_API_KEYS = _api_keys("GEMINI_API_KEY")
GEMINI_API_KEY = GEMINI_API_KEYS[0] if GEMINI_API_KEYS else None
# Models tried in order; each has its own free-tier quota, and one that
# returns 429 is skipped until it recovers. Optional ":effort" per model sets
# its reasoning level (":none" to omit). Measured first-text latency:
# 3.5-flash-lite 1.1s, 3.1-flash-lite 1.4s, 3.6-flash ~2s (only 20/day free),
# 3.8-flash 5.5s (rejects "minimal", needs "low").
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.6-flash,gemini-3.8-flash:low",
)
# Default reasoning level for models without ":effort". "minimal" cut
# gemini-3.6-flash's first token from ~5s to ~1.6s.
GEMINI_REASONING_EFFORT = os.getenv("GEMINI_REASONING_EFFORT", "minimal")

# Secondary LLM: Groq (fast free tier, OpenAI-compatible)
GROQ_API_KEYS = _api_keys("GROQ_API_KEY")
GROQ_API_KEY = GROQ_API_KEYS[0] if GROQ_API_KEYS else None
GROQ_MODEL = os.getenv("GROQ_MODEL", "qwen/qwen3.8-27b,openai/gpt-oss-120b:low,openai/gpt-oss-20b:low")

# Fallback LLM: OpenRouter
OPENROUTER_API_KEYS = _api_keys("OPENROUTER_API_KEY")
OPENROUTER_API_KEY = OPENROUTER_API_KEYS[0] if OPENROUTER_API_KEYS else None
OPENROUTER_MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "google/gemma-4-26b-a4b-it:free,google/gemma-4-31b-it:free,nvidia/nemotron-3.5-lightning:free",
)

# LLM request limits — fail over quickly since LLMService rotates keys/models/providers
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "12"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "0"))

# API limits
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "2000"))
MAX_HISTORY_MESSAGES = int(os.getenv("MAX_HISTORY_MESSAGES", "10"))

# Frontend origins allowed by CORS
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]
# Optional regex for extra origins, e.g. Vercel preview deployments:
# https://epbot-.*\.vercel\.app
CORS_ORIGIN_REGEX = os.getenv("CORS_ORIGIN_REGEX") or None

# Rate limits for /api/chat* — protect the LLM quota on a public deployment.
# Per-IP limits stop one visitor hogging it; the daily total is a hard cap
# across everyone. 0 disables a limit.
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "10"))
RATE_LIMIT_PER_DAY = int(os.getenv("RATE_LIMIT_PER_DAY", "100"))
RATE_LIMIT_TOTAL_PER_DAY = int(os.getenv("RATE_LIMIT_TOTAL_PER_DAY", "1000"))

# Admin panel & optional cloud persistence (Supabase preferred, or GitHub fallback)
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPO = os.getenv("GITHUB_REPO", "")  # e.g. "username/chatBotNew"
GITHUB_BRANCH = os.getenv("GITHUB_BRANCH", "main")
GITHUB_KB_PREFIX = os.getenv("GITHUB_KB_PREFIX", "backend/knowledge_base/curated").strip("/")
