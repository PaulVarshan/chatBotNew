from typing import TypedDict


class ChatState(TypedDict):
    message: str
    # Earlier turns as OpenAI-style {"role", "content"} dicts, oldest first
    history: list[dict]
    intent: str
    response: str
