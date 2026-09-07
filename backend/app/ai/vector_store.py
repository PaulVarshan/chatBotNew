import chromadb


class VectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(
            path="knowledge_base/chroma_db"
        )

        self.collection = self.client.get_or_create_collection(
            name="aiesec_knowledge"
        )

    def add_documents(self, chunks, embeddings):
        ids = [
            f"{chunk['source']}_{chunk['chunk_id']}"
            for chunk in chunks
        ]

        documents = [
            chunk["content"]
            for chunk in chunks
        ]

        metadatas = [
            {
                "source": chunk["source"],
                "chunk_id": chunk["chunk_id"]
            }
            for chunk in chunks
        ]

        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings.tolist(),
            metadatas=metadatas
        )

    def search(self, query_embedding, n_results=3):
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=n_results
        )

        return results
