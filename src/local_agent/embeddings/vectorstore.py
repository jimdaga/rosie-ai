"""
ChromaDB vector store for RAG retrieval.

Provides CRUD operations for storing and querying embedded chunks.
"""

import chromadb
from chromadb.utils import embedding_functions
import structlog

logger = structlog.get_logger()


class VectorStore:
    """
    ChromaDB-based vector store with sentence-transformers embeddings.

    Uses all-MiniLM-L6-v2 embeddings (384-dim) with cosine similarity.
    """

    def __init__(self, persist_path: str, collection_name: str = "rosie_knowledge"):
        """
        Initialize ChromaDB client and collection.

        Args:
            persist_path: Path to persist ChromaDB data
            collection_name: Name of the collection (default: rosie_knowledge)
        """
        self.client = chromadb.PersistentClient(path=persist_path)
        self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2",
            normalize_embeddings=True
        )
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=self.ef,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info("vectorstore_initialized", path=persist_path, collection=collection_name)

    def add_chunks(self, chunks: list[tuple[str, dict]]) -> int:
        """
        Add chunks to the vector store.

        Args:
            chunks: List of (text, metadata) tuples. metadata must include 'content_hash'.

        Returns:
            Number of chunks added.
        """
        if not chunks:
            return 0

        # Deduplicate by content_hash within the batch (last wins)
        seen = {}
        for text, meta in chunks:
            seen[meta['content_hash']] = (text, meta)
        deduped = list(seen.values())

        texts = [c[0] for c in deduped]
        metadatas = [c[1] for c in deduped]
        ids = [m['content_hash'] for m in metadatas]

        self.collection.upsert(
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
        logger.info("chunks_added", count=len(chunks))
        return len(chunks)

    def query(self, query_text: str, n_results: int = 10, where: dict | None = None) -> dict:
        """
        Query for similar chunks.

        Args:
            query_text: Natural language query
            n_results: Number of results to return
            where: Optional ChromaDB metadata filter (e.g., {"date": {"$gte": "1712620800"}})

        Returns:
            Dict with keys: documents, metadatas, distances, ids
        """
        kwargs = {
            "query_texts": [query_text],
            "n_results": n_results,
        }
        if where:
            kwargs["where"] = where

        results = self.collection.query(**kwargs)
        return {
            'documents': results['documents'][0] if results['documents'] else [],
            'metadatas': results['metadatas'][0] if results['metadatas'] else [],
            'distances': results['distances'][0] if results['distances'] else [],
            'ids': results['ids'][0] if results['ids'] else [],
        }

    def get_existing_hashes(self) -> set[str]:
        """
        Get all content_hash values currently in the store.

        Returns:
            Set of hash strings.
        """
        all_data = self.collection.get(include=['metadatas'])
        hashes = set()
        for meta in all_data.get('metadatas', []):
            if meta and 'content_hash' in meta:
                hashes.add(meta['content_hash'])
        return hashes

    def count(self) -> int:
        """Return number of documents in the collection."""
        return self.collection.count()
