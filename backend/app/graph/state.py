from typing import TypedDict, NotRequired


class ChatState(TypedDict):
    message: str
    # Earlier turns as OpenAI-style {"role", "content"} dicts, oldest first
    history: NotRequired[list[dict]]
    # True when the caller streams the reply (graph.stream with "custom" mode)
    stream: NotRequired[bool]
    intent: str
    response: str
    # Knowledge base sections the answer was based on
    sources: NotRequired[list[str]]
