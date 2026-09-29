from app.ai.retriever import Retriever
from app.services.llm_service import LLMService


SYSTEM_PROMPT = """You are EPBot, an AI assistant for AIESEC exchange participants in Sri Lanka.
Answer the user's question clearly, helpfully, and concisely based strictly on the knowledge base below.

Guidelines:
- Provide practical, numbered step-by-step guidance when explaining procedures.
- Only provide factual information and links directly supported by the knowledge base.
- Use the earlier conversation to understand follow-up questions, but take facts only from the knowledge base.
- If the question is outside the knowledge base or cannot be answered from the provided text, say: "I don't have enough information in my current knowledge base to answer that accurately."

KNOWLEDGE BASE:
{context}"""


class RAGService:
    def __init__(self):
        self.retriever = Retriever()
        self.llm_service = LLMService()

    def _build_search_query(self, question: str, history: list[dict]) -> str:
        # Follow-ups like "how much does it cost?" need the previous question
        # for retrieval to find the right topic.
        previous_user_messages = [
            m["content"] for m in history if m["role"] == "user"
        ]
        if previous_user_messages:
            return f"{previous_user_messages[-1]}\n{question}"
        return question

    def generate_response(self, question: str, history: list[dict] | None = None) -> str:
        history = history or []

        # Retrieve relevant knowledge
        results = self.retriever.retrieve(
            self._build_search_query(question, history),
            n_results=4
        )

        # Build knowledge context
        context_parts = []

        for result in results:
            context_parts.append(
                f"Source: {result['source']}\n"
                f"{result['content']}"
            )

        context = "\n\n---\n\n".join(context_parts)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(context=context)},
            *history,
            {"role": "user", "content": question},
        ]

        return self.llm_service.generate_response(messages)
