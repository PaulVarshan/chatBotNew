import numpy as np

from app.ai.embedding_service import EmbeddingService

TEXTS = [
    "How can I extend my visa?",
    "hi",
    "A much longer passage about visa extensions and payment deadlines. " * 20,
]


def test_single_text_path_matches_batch_path():
    # The single-text path skips padding for speed; vectors must not change
    service = EmbeddingService()
    batch = service.generate_embeddings(TEXTS)

    for text, expected in zip(TEXTS, batch):
        single = service.generate_embedding(text)
        assert single.shape == (384,)
        assert np.dot(single, expected) > 0.99999


def test_embeddings_are_normalized():
    vectors = EmbeddingService().generate_embeddings(TEXTS)
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1.0, atol=1e-5)
