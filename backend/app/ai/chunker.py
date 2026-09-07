from typing import List, Dict


class DocumentChunker:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_document(self, document: Dict) -> List[Dict]:
        content = document["content"]
        source = document["source"]

        chunks = []
        start = 0
        chunk_id = 0

        while start < len(content):
            end = start + self.chunk_size
            chunk_content = content[start:end]

            chunks.append({
                "content": chunk_content,
                "source": source,
                "chunk_id": chunk_id
            })

            chunk_id += 1
            start = end - self.chunk_overlap

        return chunks

    def chunk_documents(self, documents: List[Dict]) -> List[Dict]:
        all_chunks = []

        for document in documents:
            chunks = self.chunk_document(document)
            all_chunks.extend(chunks)

        return all_chunks
