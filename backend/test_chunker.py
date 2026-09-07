from app.ai.loader import KnowledgeBaseLoader
from app.ai.chunker import DocumentChunker


loader = KnowledgeBaseLoader()
documents = loader.load_documents()

chunker = DocumentChunker(
    chunk_size=1000,
    chunk_overlap=200
)

chunks = chunker.chunk_documents(documents)

print(f"Loaded documents: {len(documents)}")
print(f"Created chunks: {len(chunks)}")

for chunk in chunks[:5]:
    print("\n--------------------")
    print("Source:", chunk["source"])
    print("Chunk ID:", chunk["chunk_id"])
    print("Characters:", len(chunk["content"]))
    print(chunk["content"][:200])
    print("--------------------")
