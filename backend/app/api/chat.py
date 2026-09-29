import logging
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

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


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    history = [m.model_dump() for m in request.history]

    try:
        response = chat_service.process_message(request.message, history)
    except Exception:
        logger.exception("Failed to generate chat response")
        response = FALLBACK_RESPONSE

    return ChatResponse(response=response)
