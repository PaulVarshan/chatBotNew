from app.services.rag_service import RAGService


class ChatService:

    def __init__(self):
        self.rag_service = RAGService()

    def process_message(self, message: str) -> str:
        return self.rag_service.generate_response(message)