import json
import logging
from typing import Literal

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.api.rate_limit import rate_limit
from app.config.settings import MAX_MESSAGE_LENGTH
from app.services.chat_service import ChatService

logger = logging.getLogger(__name__)

router = APIRouter()

chat_service = ChatService()

FALLBACK_RESPONSE = (
    "Sorry, I'm having trouble reaching my AI service right now. "
    "Please try again in a moment."
)


class HistoryMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=MAX_MESSAGE_LENGTH * 4)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=MAX_MESSAGE_LENGTH)
    history: list[HistoryMessage] = Field(default_factory=list, max_length=50)


class ChatResponse(BaseModel):
    response: str
    sources: list[str] = []


@router.post("/chat", response_model=ChatResponse, dependencies=[Depends(rate_limit)])
def chat(request: ChatRequest):
    history = [m.model_dump() for m in request.history]

    try:
        result = chat_service.process_message(request.message, history)
    except Exception:
        logger.exception("Failed to generate chat response")
        result = {"response": FALLBACK_RESPONSE, "sources": []}

    return ChatResponse(**result)


@router.post("/chat/stream", dependencies=[Depends(rate_limit)])
def chat_stream(request: ChatRequest):
    """Stream the reply as newline-delimited JSON events.

    {"type": "sources", "sources": [...]}   knowledge base sections used
    {"type": "token", "content": "..."}     next piece of the answer
    {"type": "error", "message": "..."}     generation failed
    {"type": "done"}                        end of the reply
    """
    history = [m.model_dump() for m in request.history]

    def events():
        try:
            for event in chat_service.stream_message(request.message, history):
                yield json.dumps(event) + "\n"
        except Exception:
            logger.exception("Failed to stream chat response")
            yield json.dumps({"type": "error", "message": FALLBACK_RESPONSE}) + "\n"
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(events(), media_type="application/x-ndjson")
