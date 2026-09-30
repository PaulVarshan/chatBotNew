import threading

import numpy as np
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

# all-MiniLM-L6-v2 run with ONNX Runtime (bundled with chromadb) instead of
# PyTorch/sentence-transformers. Same model, identical normalized vectors
# (cosine 1.00000 against sentence-transformers on this knowledge base), but
# ~2 GB less to install and much less RAM — small enough for free hosting.
# The model (~80 MB) downloads to ~/.cache/chroma on first use.
_shared_model = None
_lock = threading.Lock()


class EmbeddingService:
    def __init__(self):
        global _shared_model
        with _lock:
            if _shared_model is None:
                _shared_model = ONNXMiniLM_L6_V2()
        self.model = _shared_model

    def generate_embedding(self, text: str) -> np.ndarray:
        return np.asarray(self.model([text])[0], dtype=np.float32)

    def generate_embeddings(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self.model(texts), dtype=np.float32)
