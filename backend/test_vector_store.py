from app.ai.loader import KnowledgeBaseLoader
from app.ai.chunker import DocumentChunker
from app.ai.embedding_service import EmbeddingService
from app.ai.vector_store import VectorStore


# Load documents
loader = KnowledgeBaseLoader()
documents = loader.load_documents()

# Chunk documents
chunker = DocumentChunker(
    chunk_size=1000,
    chunk_overlap=200
)

chunks = chunker.chunk_documents(documents)

# Generate embeddings
embedding_service = EmbeddingService()

texts = [chunk["content"] for chunk in chunks]
embeddings = embedding_service.generate_embeddings(texts)

# Store embeddings
vector_store = VectorStore()

vector_store.add_documents(
    chunks,
    embeddings
)

print(f"Stored {len(chunks)} chunks in ChromaDB")
