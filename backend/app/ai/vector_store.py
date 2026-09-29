import chromadb

from app.config.settings import CHROMA_DB_DIR

_shared_client = None
_shared_collection = None


class VectorStore:
    def __init__(self):
        global _shared_client, _shared_collection
        if _shared_client is None:
            _shared_client = chromadb.PersistentClient(
                path=str(CHROMA_DB_DIR)
            )
            _shared_collection = _shared_client.get_or_create_collection(
                name="aiesec_knowledge"
            )
        self.client = _shared_client
        self.collection = _shared_collection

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
