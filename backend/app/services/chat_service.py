from app.graph.chat_graph import chat_graph


class ChatService:

    def process_message(self, message: str) -> str:
        result = chat_graph.invoke({
            "message": message,
            "intent": "",
            "response": ""
        })

        return result["response"]