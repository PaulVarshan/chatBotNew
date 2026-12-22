import os
import threading
from functools import cached_property

import numpy as np
import onnxruntime as ort
from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2

from app.config.settings import EMBEDDING_THREADS

# all-MiniLM-L6-v2 run with ONNX Runtime (bundled with chromadb) instead of
# PyTorch/sentence-transformers. Same model, identical normalized vectors
# (cosine 1.00000 against sentence-transformers on this knowledge base), but
# ~2 GB less to install and much less RAM — small enough for free hosting.
# The model (~80 MB) downloads to ~/.cache/chroma on first use.


class _ThreadLimitedMiniLM(ONNXMiniLM_L6_V2):
    """chromadb's model with a capped ONNX thread pool.

    By default ONNX Runtime starts one thread per visible core. On free hosts
    the container sees all the machine's cores (8 in testing) but gets ~0.1 of
    one, and the threads fight over it: 6.4s per query vs 1.4s with 1 thread
    (docker --cpus=0.1).
    """

    @cached_property
    def model(self):
        options = ort.SessionOptions()
        options.log_severity_level = 3
        options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        options.intra_op_num_threads = EMBEDDING_THREADS
        options.inter_op_num_threads = 1
        return ort.InferenceSession(
            os.path.join(self.DOWNLOAD_PATH, self.EXTRACTED_FOLDER_NAME, "model.onnx"),
            providers=["CPUExecutionProvider"],
            sess_options=options,
        )


class _SingleTextMiniLM(_ThreadLimitedMiniLM):
    """Same model, for embedding one text at a time without padding.

    chromadb pads every text to 256 tokens so batches line up. A lone question
    needs no padding, and skipping it gives identical vectors (padding is
    masked out) ~14x faster: 1.4s -> 0.1s at 0.1 CPU. Only call with one text.
    """

    def __init__(self, shared: _ThreadLimitedMiniLM):
        super().__init__()
        # Reuse the loaded ONNX session instead of loading the model twice
        self.__dict__["model"] = shared.model

    @cached_property
    def tokenizer(self):
        tokenizer = ONNXMiniLM_L6_V2.tokenizer.func(self)
        tokenizer.no_padding()
        return tokenizer


_batch_model = None
_single_model = None
_lock = threading.Lock()


class EmbeddingService:
    def __init__(self):
        global _batch_model, _single_model
        with _lock:
            if _batch_model is None:
                _batch_model = _ThreadLimitedMiniLM()
                _batch_model(["warmup"])  # downloads the model if needed
                _single_model = _SingleTextMiniLM(_batch_model)
        self.batch_model = _batch_model
        self.single_model = _single_model

    def generate_embedding(self, text: str) -> np.ndarray:
        return np.asarray(self.single_model([text])[0], dtype=np.float32)

    def generate_embeddings(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        # Embed one text at a time with single_model (no 256-token batch padding)
        # so re-indexing stays well under 512 MB RAM on free-tier hosts.
        return np.stack([self.generate_embedding(t) for t in texts], axis=0)
