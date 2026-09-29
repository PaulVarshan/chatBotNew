import threading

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


def greeting_node(state):
    return {
        "response": "Hi! 👋 How may I assist you?"
    }


def goodbye_node(state):
    return {
        "response": "Goodbye! 👋 Feel free to ask if you need any help with your AIESEC exchange."
    }


def knowledge_node(state):
    rag_service = get_rag_service()
    response = rag_service.generate_response(
        state["message"],
        state.get("history", [])
    )

    return {
        "response": response
    }
