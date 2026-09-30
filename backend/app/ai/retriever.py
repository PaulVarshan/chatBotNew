import re

from app.ai.embedding_service import EmbeddingService
from app.ai.vector_store import VectorStore

# Words too common to show that a question and a chunk share a topic
STOPWORDS = set("""
a an the is are was were be been am to of in on for and or but not no i me my we our you your
it its this that these those there here with at by from as into about than then so if can
could would should will do does did done have has had how what when where which who whom why
much many more most some any all tell know need want get got give please thanks thank hi hello
u ur pls im its whats hows also just like one two use using sri lanka lankan
""".split())


def keywords(text: str) -> set[str]:
    """Meaningful lowercase words, with plural/possessive "s" dropped: "Tuk-Tuks" -> {"tuk"}."""
    words = set()
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        if len(word) >= 3 and word not in STOPWORDS:
            words.add(word)
    return words


class Retriever:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

    def retrieve(
        self,
        query: str,
        n_results: int = 3,
        max_distance: float | None = None,
        keyword_max_distance: float | None = None,
    ):
        """Return the closest chunks.

        A chunk is kept if it is within max_distance, or — when it shares a
        meaningful word with the query — within keyword_max_distance. The
        embedding model underrates rare terms ("can u tell me about tuk tuks"
        scores 0.79 against the Tuk-Tuk fares), so a shared keyword earns a
        looser limit, while off-topic questions share no words and stay out.
        """
        query_embedding = self.embedding_service.generate_embedding(query)

        results = self.vector_store.search(
            query_embedding,
            n_results=n_results
        )

        query_keywords = keywords(query)
        retrieved_documents = []

        for i, document in enumerate(results["documents"][0]):
            distance = results["distances"][0][i]
            if max_distance is not None and distance > max_distance:
                shares_keyword = bool(query_keywords & keywords(document))
                if not (keyword_max_distance and shares_keyword and distance <= keyword_max_distance):
                    continue

            metadata = results["metadatas"][0][i]
            retrieved_documents.append({
                "content": document,
                "source": metadata["source"],
                "section": metadata.get("section", ""),
                "chunk_id": metadata["chunk_id"],
                "distance": distance
            })

        return retrieved_documents
