from app.ai.retriever import Retriever
from app.config.settings import RAG_MAX_DISTANCE, RAG_TOP_K
from app.services.llm_service import LLMService


NO_ANSWER_RESPONSE = (
    "I don't have enough information in my current knowledge base to answer that accurately. "
    "I can help with visa guidelines, visa extension, and living costs in Sri Lanka."
)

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

    def prepare(self, question: str, history: list[dict] | None = None):
        """Retrieve context and build the LLM messages.

        Returns (messages, sources). messages is None when nothing in the
        knowledge base is relevant, so the caller can skip the LLM call.
        """
        history = history or []

        results = self.retriever.retrieve(
            self._build_search_query(question, history),
            n_results=RAG_TOP_K,
            max_distance=RAG_MAX_DISTANCE
        )

        if not results:
            return None, []

        context = "\n\n---\n\n".join(
            f"Source: {result['source']}\n{result['content']}"
            for result in results
        )

        # Unique section titles, best match first
        sources = list(dict.fromkeys(
            result["section"] or result["source"] for result in results
        ))

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT.format(context=context)},
            *history,
            {"role": "user", "content": question},
        ]

        return messages, sources

    def generate_response(self, question: str, history: list[dict] | None = None) -> dict:
        messages, sources = self.prepare(question, history)
        if messages is None:
            return {"response": NO_ANSWER_RESPONSE, "sources": []}

        return {
            "response": self.llm_service.generate_response(messages),
            "sources": sources
        }
