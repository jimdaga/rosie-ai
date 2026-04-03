import pytest
import numpy as np
from local_agent.embeddings.embedder import Embedder


class TestEmbedder:
    def test_embedder_init(self):
        """Embedder initializes with model_name='all-MiniLM-L6-v2'."""
        embedder = Embedder(model_name="all-MiniLM-L6-v2")
        assert embedder.model_name == "all-MiniLM-L6-v2"
        assert embedder.model is not None

    def test_embed_single_text(self):
        """Returns 384-dimensional list for single text."""
        embedder = Embedder()
        embedding = embedder.embed_single("This is a test sentence.")

        assert isinstance(embedding, list)
        assert len(embedding) == 384
        assert all(isinstance(x, float) for x in embedding)

    def test_embed_batch(self):
        """Returns list of 384-dim arrays for multiple texts."""
        embedder = Embedder()
        texts = [
            "First sentence.",
            "Second sentence.",
            "Third sentence."
        ]
        embeddings = embedder.embed(texts)

        assert isinstance(embeddings, list)
        assert len(embeddings) == 3
        for emb in embeddings:
            assert isinstance(emb, list)
            assert len(emb) == 384

    def test_embed_deterministic(self):
        """Same text produces same embedding."""
        embedder = Embedder()
        text = "Deterministic test sentence."

        embedding1 = embedder.embed_single(text)
        embedding2 = embedder.embed_single(text)

        # Should be identical (or very close due to floating point)
        assert len(embedding1) == len(embedding2)
        for e1, e2 in zip(embedding1, embedding2):
            assert abs(e1 - e2) < 1e-6
