import threading

from langgraph.config import get_stream_writer

_rag_service = None
_rag_service_lock = threading.Lock()


def get_rag_service():
    global _rag_service
    # The startup warmup thread and the first request can race here
    with _rag_service_lock:
        if _rag_service is None:
            from app.services.rag_service import RAGService
            _rag_service = RAGService()
    return _rag_service


# Nodes emit {"type": "token" | "sources", ...} events through the stream
# writer so /api/chat/stream can forward them. With graph.invoke() the
# writer is a no-op and only the returned state matters.

def _fixed_reply(text):
    get_stream_writer()({"type": "token", "content": text})
    return {"response": text, "sources": []}


GREETING_RESPONSE = (
    "Hey there! 👋 I'm EPBot, your AIESEC buddy for Sri Lanka. "
    "Ask me anything about your visa, living costs, getting around, or your exchange — what can I help you with today?"
)

CAPABILITIES_RESPONSE = (
    "Hey! I'm EPBot, your friendly guide for AIESEC exchanges in Sri Lanka. Here's how I can help you out:\n\n"
    "- **Visa & Travel Support:** Applying for your Sri Lanka ETA, extending your visa, required documents, deadlines, fees, and flight tips.\n"
    "- **Living Costs & Budgeting:** Currency & ATMs, daily food and grocery prices, monthly volunteering budgets, and accommodation notes.\n"
    "- **Getting Around & Exploring:** Tuk-tuks, buses, trains, PickMe/Uber apps, and places to visit.\n"
    "- **Health & Safety:** Nearby hospitals, typical medical costs, and travel insurance guidance.\n"
    "- **AIESEC & Project Support:** Connecting you with the right AIESEC in Colombo North contacts whenever you need hands-on help with your exchange or project.\n\n"
    "Just ask me anything in your own words — for example, *\"How do I extend my visa?\"* or *\"How much should I budget for a month?\"*"
)

GOODBYE_RESPONSE = (
    "See you around! 👋 Wishing you an amazing AIESEC exchange in Sri Lanka — "
    "drop back in anytime if another question pops up."
)

THANKS_RESPONSE = (
    "You're very welcome! 😊 Happy to help anytime — let me know if anything else comes up."
)


def greeting_node(state):
    return _fixed_reply(GREETING_RESPONSE)


def capabilities_node(state):
    return _fixed_reply(CAPABILITIES_RESPONSE)


def goodbye_node(state):
    return _fixed_reply(GOODBYE_RESPONSE)


def thanks_node(state):
    return _fixed_reply(THANKS_RESPONSE)


def knowledge_node(state):
    from app.services.rag_service import NO_ANSWER_RESPONSE

    rag_service = get_rag_service()
    write = get_stream_writer()

    if not state.get("stream"):
        return rag_service.generate_response(
            state["message"],
            state.get("history", [])
        )

    messages, sources = rag_service.prepare(
        state["message"],
        state.get("history", [])
    )
    if messages is None:
        return _fixed_reply(NO_ANSWER_RESPONSE)

    write({"type": "sources", "sources": sources})

    parts = []
    for piece in rag_service.llm_service.stream_response(messages):
        parts.append(piece)
        write({"type": "token", "content": piece})

    return {"response": "".join(parts), "sources": sources}
