from app.ai.embedding_service import EmbeddingService
from app.ai.vector_store import VectorStore


class Retriever:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

    def retrieve(self, query: str, n_results: int = 3, max_distance: float | None = None):
        """Return the closest chunks, dropping any farther than max_distance."""
        query_embedding = self.embedding_service.generate_embedding(query)

        results = self.vector_store.search(
            query_embedding,
            n_results=n_results
        )

        retrieved_documents = []

        for i, document in enumerate(results["documents"][0]):
            distance = results["distances"][0][i]
            if max_distance is not None and distance > max_distance:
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
