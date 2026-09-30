from app.ai.retriever import Retriever
from app.config.settings import RAG_KEYWORD_MAX_DISTANCE, RAG_MAX_DISTANCE, RAG_TOP_K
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

    def _search(self, question: str, history: list[dict]) -> list[dict]:
        """Find relevant chunks for the question, using the conversation for follow-ups.

        Searches the question alone and, if there is a previous question, the
        two combined. Follow-ups like "how much does it cost?" need the earlier
        topic, but searching only the combined text made topic changes fail:
        after a visa question, "tell me about tuk tuks" found visa chunks.
        """
        queries = [question]
        previous_user_messages = [m["content"] for m in history if m["role"] == "user"]
        if previous_user_messages:
            queries.append(f"{previous_user_messages[-1]}\n{question}")

        ranked_lists = [
            self.retriever.retrieve(
                query,
                n_results=RAG_TOP_K,
                max_distance=RAG_MAX_DISTANCE,
                keyword_max_distance=RAG_KEYWORD_MAX_DISTANCE,
            )
            for query in queries
        ]

        # Alternate between the lists (question-alone first) rather than
        # sorting by distance: the combined query can match the old topic so
        # strongly that it would crowd out the new one. With both topics in
        # the context, the LLM picks the right one from the conversation.
        merged, seen = [], set()
        for rank in range(RAG_TOP_K):
            for results in ranked_lists:
                if rank < len(results):
                    key = (results[rank]["source"], results[rank]["chunk_id"])
                    if key not in seen:
                        seen.add(key)
                        merged.append(results[rank])
        return merged[:RAG_TOP_K]

    def prepare(self, question: str, history: list[dict] | None = None):
        """Retrieve context and build the LLM messages.

        Returns (messages, sources). messages is None when nothing in the
        knowledge base is relevant, so the caller can skip the LLM call.
        """
        history = history or []

        results = self._search(question, history)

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
