from pathlib import Path


class KnowledgeBaseLoader:
    def __init__(self, knowledge_base_path: str = "knowledge_base/curated"):
        self.knowledge_base_path = Path(knowledge_base_path)

    def load_documents(self):
        documents = []

        for file_path in self.knowledge_base_path.glob("*.md"):
            content = file_path.read_text(encoding="utf-8")

            documents.append({
                "content": content,
                "source": file_path.name
            })

        return documents
