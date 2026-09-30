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


def greeting_node(state):
    return _fixed_reply("Hi! 👋 How may I assist you?")


def goodbye_node(state):
    return _fixed_reply("Goodbye! 👋 Feel free to ask if you need any help with your AIESEC exchange.")


def thanks_node(state):
    return _fixed_reply("You're welcome! 😊 Let me know if there's anything else I can help with.")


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
