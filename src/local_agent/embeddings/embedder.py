"""
Embedder wrapper for sentence-transformers.

Provides embedding generation using all-MiniLM-L6-v2 model (384-dim vectors).
"""

from sentence_transformers import SentenceTransformer


class Embedder:
    """
    Wrapper for sentence-transformers embedding model.

    Uses all-MiniLM-L6-v2 by default (384-dim, 5x faster than mpnet).
    """

    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize embedder with specified model.

        Args:
            model_name: HuggingFace model name (default: all-MiniLM-L6-v2)
        """
        self.model = SentenceTransformer(model_name)
        self.model_name = model_name

    def embed(self, texts: list[str]) -> list:
        """
        Generate embeddings for a list of texts.

        Args:
            texts: List of text strings to embed

        Returns:
            List of embedding vectors (each 384-dim for MiniLM)
        """
        return self.model.encode(texts, normalize_embeddings=True).tolist()

    def embed_single(self, text: str) -> list:
        """
        Generate embedding for a single text.

        Args:
            text: Text string to embed

        Returns:
            Embedding vector as list of floats (384-dim for MiniLM)
        """
        return self.model.encode([text], normalize_embeddings=True)[0].tolist()
