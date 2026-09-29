from app.config.settings import MAX_HISTORY_MESSAGES
from app.graph.chat_graph import chat_graph


class ChatService:

    def process_message(self, message: str, history: list[dict] | None = None) -> str:
        # Only the most recent turns are sent to the LLM to keep prompts small
        recent_history = (history or [])[-MAX_HISTORY_MESSAGES:]

        result = chat_graph.invoke({
            "message": message,
            "history": recent_history,
            "intent": "",
            "response": ""
        })

        return result["response"]
