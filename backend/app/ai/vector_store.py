import threading

import chromadb

from app.config.settings import CHROMA_DB_DIR

COLLECTION_NAME = "aiesec_knowledge"
# Cosine distance: 0 = same meaning, 1 = unrelated. The relevance
# threshold in settings (RAG_MAX_DISTANCE) assumes this metric.
COLLECTION_METADATA = {"hnsw:space": "cosine"}

_shared_client = None
_shared_collection = None
_lock = threading.Lock()


class VectorStore:
    def __init__(self):
        global _shared_client, _shared_collection
        with _lock:
            if _shared_client is None:
                _shared_client = chromadb.PersistentClient(
                    path=str(CHROMA_DB_DIR)
                )
                _shared_collection = _shared_client.get_or_create_collection(
                    name=COLLECTION_NAME,
                    metadata=COLLECTION_METADATA
                )
        self.client = _shared_client

    @property
    def collection(self):
        return _shared_collection

    def reset(self):
        """Delete and recreate the collection so no stale chunks survive a re-index."""
        global _shared_collection
        with _lock:
            try:
                self.client.delete_collection(COLLECTION_NAME)
            except Exception:
                pass  # collection did not exist yet
            _shared_collection = self.client.create_collection(
                name=COLLECTION_NAME,
                metadata=COLLECTION_METADATA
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
                "section": chunk.get("section", ""),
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
            n_results=n_results,
            include=["documents", "metadatas", "distances"]
        )

        return results
