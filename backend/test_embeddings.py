from app.ai.loader import KnowledgeBaseLoader
from app.ai.chunker import DocumentChunker
from app.ai.embedding_service import EmbeddingService


# Load documents
loader = KnowledgeBaseLoader()
documents = loader.load_documents()

# Create chunks
chunker = DocumentChunker(
    chunk_size=1000,
    chunk_overlap=200
)

chunks = chunker.chunk_documents(documents)

# Generate embeddings
embedding_service = EmbeddingService()

texts = [chunk["content"] for chunk in chunks]

embeddings = embedding_service.generate_embeddings(texts)

print("Documents:", len(documents))
print("Chunks:", len(chunks))
print("Embeddings:", len(embeddings))
print("Embedding dimensions:", len(embeddings[0]))
