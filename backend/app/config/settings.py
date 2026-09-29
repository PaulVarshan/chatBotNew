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

# Primary LLM: Google Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# Fallback LLM: OpenRouter
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "nvidia/nemotron-3-super-120b-a12b:free")

# LLM request limits — keep these short so a hung provider fails over quickly
LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "20"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "1"))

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

if not GEMINI_API_KEY and not OPENROUTER_API_KEY:
    raise ValueError("Neither GEMINI_API_KEY nor OPENROUTER_API_KEY is set in .env")
