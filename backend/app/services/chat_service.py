from app.services.llm_service import LLMService


class ChatService:

    def __init__(self):
        self.llm_service = LLMService()

    def process_message(self, message: str) -> str:
        return self.llm_service.generate_response(message)