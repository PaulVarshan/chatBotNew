from app.ai.embedding_service import EmbeddingService
from app.ai.vector_store import VectorStore


class Retriever:
    def __init__(self):
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStore()

    def retrieve(self, query: str, n_results: int = 3):
        query_embedding = self.embedding_service.generate_embedding(query)

        results = self.vector_store.search(
            query_embedding,
            n_results=n_results
        )

        retrieved_documents = []

        for i, document in enumerate(results["documents"][0]):
            retrieved_documents.append({
                "content": document,
                "source": results["metadatas"][0][i]["source"],
                "chunk_id": results["metadatas"][0][i]["chunk_id"]
            })

        return retrieved_documents
