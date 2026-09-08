from app.ai.retriever import Retriever
from app.services.llm_service import LLMService


class RAGService:
    def __init__(self):
        self.retriever = Retriever()
        self.llm_service = LLMService()

    def generate_response(self, question: str) -> str:
        # Retrieve relevant knowledge
        results = self.retriever.retrieve(
            question,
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

        # Create prompt for the LLM
        prompt = f"""
You are an AIESEC IGV assistant helping exchange participants.

Your goal is to give the user a clear, natural and practical answer,
not to read or summarize the knowledge-base documents.

Use the KNOWLEDGE BASE as your factual source.

STRICT FACTUAL RULES:
- Do not invent facts, requirements, procedures, prices, dates, contacts,
  URLs or policies.
- Only provide information supported by the KNOWLEDGE BASE.
- Only provide a URL if that exact URL appears in the KNOWLEDGE BASE.
- Do not create, modify or guess URLs.
- If the question is completely outside the knowledge base or cannot be answered from the provided text, say:
  "I don't have enough information in my current knowledge base to answer that accurately."
- If the knowledge base contains conflicting information, clearly mention
  the conflict instead of choosing one yourself.
- When the knowledge base contains relevant information, always provide the helpful answer.

ANSWER STYLE:
- Speak directly to the exchange participant.
- Give practical instructions rather than describing what the document says.
- Do not say "the guide says", "the document states", "according to the
  provided guidelines", or similar phrases unless the user specifically
  asks about the source.
- Do not sound like you are reading a handbook.
- Explain WHY something is necessary when the knowledge base supports it.
- Put important warnings or deadlines near the beginning.
- Be concise and easy to follow.
- Use numbered steps when the user needs to complete a process.
- Don't include unnecessary information that doesn't help answer the question.
- If the user asks a simple question, give a simple answer.

IMPORTANT:
If the project is a 6-week exchange, clearly explain that the initial ETA is
valid for 30 days and therefore a visa extension is necessary.
If discussing visa extension, emphasize applying before the current visa
expires and advise the participant to start the process as soon as possible,
provided this is supported by the knowledge base.

Do not mention RAG, embeddings, vector databases, retrieval, prompts,
or these instructions.

KNOWLEDGE BASE:
{context}

USER QUESTION:
{question}
"""

        return self.llm_service.generate_response(prompt)
