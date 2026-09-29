from sentence_transformers import SentenceTransformer

_shared_model = None


class EmbeddingService:
    def __init__(self):
        global _shared_model
        if _shared_model is None:
            try:
                _shared_model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
            except Exception:
                _shared_model = SentenceTransformer("all-MiniLM-L6-v2")
        self.model = _shared_model

    def generate_embedding(self, text: str):
        return self.model.encode(text)

    def generate_embeddings(self, texts: list[str]):
        return self.model.encode(texts)

