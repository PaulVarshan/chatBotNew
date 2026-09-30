from app.config.settings import MAX_HISTORY_MESSAGES
from app.graph.chat_graph import chat_graph


class ChatService:

    def _initial_state(self, message: str, history: list[dict] | None, stream: bool) -> dict:
        return {
            "message": message,
            # Only the most recent turns are sent to the LLM to keep prompts small
            "history": (history or [])[-MAX_HISTORY_MESSAGES:],
            "stream": stream,
            "intent": "",
            "response": "",
            "sources": []
        }

    def process_message(self, message: str, history: list[dict] | None = None) -> dict:
        result = chat_graph.invoke(self._initial_state(message, history, stream=False))

        return {
            "response": result["response"],
            "sources": result.get("sources", [])
        }

    def stream_message(self, message: str, history: list[dict] | None = None):
        """Yield {"type": "token" | "sources", ...} events as the reply is generated."""
        yield from chat_graph.stream(
            self._initial_state(message, history, stream=True),
            stream_mode="custom"
        )
