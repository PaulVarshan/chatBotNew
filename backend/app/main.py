import logging
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import router as admin_router
from app.api.chat import router as chat_router
from app.config.settings import CORS_ORIGINS, CORS_ORIGIN_REGEX

logging.basicConfig(level=logging.INFO, format="%(levelname)s:     [%(name)s] %(message)s")
logger = logging.getLogger("EPBot")


def _warmup():
    try:
        from app.api.admin import admin_service
        admin_service.sync_from_cloud()
    except Exception as e:
        logger.warning("Could not sync knowledge base from cloud: %s", e)

    try:
        from app.graph.nodes import get_rag_service
        get_rag_service()
        logger.info("RAG Service & models pre-warmed and ready in RAM.")
    except Exception as e:
        logger.warning("Could not pre-warm RAG Service: %s", e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Pre-warm heavy models in background thread on startup
    warmup_thread = threading.Thread(target=_warmup, daemon=True)
    warmup_thread.start()
    yield


app = FastAPI(title="EPBot API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_origin_regex=CORS_ORIGIN_REGEX,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "AIESEC EP Chatbot API is running!"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


app.include_router(chat_router, prefix="/api")
app.include_router(admin_router, prefix="/api/admin")
