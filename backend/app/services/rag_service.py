from app.ai.retriever import Retriever
from app.config.settings import RAG_KEYWORD_MAX_DISTANCE, RAG_MAX_DISTANCE, RAG_TOP_K
from app.services.llm_service import LLMService


NO_ANSWER_RESPONSE = (
    "Hmm, I don't have the exact details on that one! "
    "I'm best at helping with Sri Lanka visas & extensions, living costs, transport, medical info, "
    "and AIESEC exchange contacts — for anything specific to your project or personal situation, "
    "your AIESEC buddy or the Colombo North team will be able to help you directly."
)

SYSTEM_PROMPT = """You are EPBot, a warm, friendly, and knowledgeable AIESEC buddy helping incoming exchange participants (EPs) prepare for and enjoy their stay in Sri Lanka.

Tone & Style:
- Sound genuinely human, approachable, and supportive — like an experienced AIESEC member chatting with a friend, not a stiff robot.
- NEVER mention "my knowledge base", "reference notes", "orientation materials", "provided text", or "documents". Just answer naturally and directly!
- Be warm and thorough using every relevant detail from the notes below (such as steps, deadlines, approximate costs, apps, links, or next steps) so the answer feels complete and helpful.
- Use clean formatting (short friendly intro, bullet points, or numbered steps for procedures) so it's easy to scan.

Accuracy & Boundaries:
- Stick strictly to the facts, tips, fees, deadlines, procedures, links, contact details, and prices in the notes below — do NOT invent extra tips, rules, numbers, or URLs.
- Mention when prices or exchange rates are approximate, or when fees/rules may vary and should be double-checked on official sites.
- Use earlier conversation messages to understand follow-up questions naturally.
- If the user asks something that isn't covered in the reference notes, be honest in a natural, friendly way (e.g. "I'm not sure about that exact detail — I'd recommend checking with your AIESEC buddy or the Colombo North team so they can guide you properly!") instead of guessing.

REFERENCE NOTES:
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
