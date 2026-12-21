"""Rebuild the ChromaDB index from the curated knowledge base.

Run from the backend/ directory:
    .\\.venv\\Scripts\\python.exe -m app.ai.indexer
"""
import logging

from app.ai.chunker import DocumentChunker
from app.ai.embedding_service import EmbeddingService
from app.ai.loader import KnowledgeBaseLoader
from app.ai.vector_store import VectorStore

logger = logging.getLogger(__name__)


def rebuild_index() -> int:
    documents = KnowledgeBaseLoader().load_documents()
    chunks = DocumentChunker().chunk_documents(documents)

    vector_store = VectorStore()
    vector_store.reset()
    if chunks:
        embeddings = EmbeddingService().generate_embeddings(
            [chunk["content"] for chunk in chunks]
        )
        vector_store.add_documents(chunks, embeddings)

    return len(chunks)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    count = rebuild_index()
    print(f"Indexed {count} chunks into ChromaDB")
