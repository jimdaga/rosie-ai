import pytest
from local_agent.embeddings.vectorstore import VectorStore


class TestVectorStore:
    def test_vectorstore_init(self, tmp_chroma_path):
        """VectorStore creates ChromaDB PersistentClient and collection 'rosie_knowledge'."""
        vs = VectorStore(persist_path=tmp_chroma_path, collection_name="rosie_knowledge")

        assert vs.client is not None
        assert vs.collection is not None
        assert vs.collection.name == "rosie_knowledge"

    def test_vectorstore_add_chunks(self, vector_store):
        """add_chunks stores texts with metadata, retrievable by query."""
        chunks = [
            ("Python is a programming language.", {
                'content_hash': 'hash1',
                'source_type': 'email',
                'source_id': 'msg1',
                'chunk_index': 0
            }),
            ("JavaScript is also a programming language.", {
                'content_hash': 'hash2',
                'source_type': 'email',
                'source_id': 'msg2',
                'chunk_index': 0
            })
        ]

        count = vector_store.add_chunks(chunks)
        assert count == 2
        assert vector_store.count() == 2

    def test_vectorstore_query(self, vector_store):
        """query returns top-N results with texts, metadatas, and distances."""
        chunks = [
            ("Python programming tutorial", {
                'content_hash': 'hash1',
                'source_type': 'email',
                'source_id': 'msg1',
                'chunk_index': 0
            }),
            ("Cooking recipes for dinner", {
                'content_hash': 'hash2',
                'source_type': 'email',
                'source_id': 'msg2',
                'chunk_index': 0
            })
        ]
        vector_store.add_chunks(chunks)

        results = vector_store.query("programming", n_results=2)

        assert 'documents' in results
        assert 'metadatas' in results
        assert 'distances' in results
        assert 'ids' in results
        assert len(results['documents']) <= 2

    def test_vectorstore_query_relevance(self, vector_store):
        """query for semantically similar text ranks it highest."""
        chunks = [
            ("Python programming and software development", {
                'content_hash': 'hash1',
                'source_type': 'email',
                'source_id': 'msg1',
                'chunk_index': 0
            }),
            ("Cooking pasta and making sauce", {
                'content_hash': 'hash2',
                'source_type': 'email',
                'source_id': 'msg2',
                'chunk_index': 0
            }),
            ("Writing Python code for data analysis", {
                'content_hash': 'hash3',
                'source_type': 'email',
                'source_id': 'msg3',
                'chunk_index': 0
            })
        ]
        vector_store.add_chunks(chunks)

        results = vector_store.query("Python code", n_results=3)

        # First result should be most relevant (Python code)
        assert len(results['documents']) == 3
        # Check that Python-related chunks rank higher than cooking
        # ChromaDB returns lower distance = more similar
        python_indices = [i for i, doc in enumerate(results['documents'])
                          if 'Python' in doc or 'code' in doc]
        cooking_indices = [i for i, doc in enumerate(results['documents'])
                           if 'Cooking' in doc or 'pasta' in doc]

        if python_indices and cooking_indices:
            # Python chunks should have lower distances (more similar)
            assert min(python_indices) < max(cooking_indices)

    def test_vectorstore_get_existing_hashes(self, vector_store):
        """returns set of content_hash values already stored."""
        chunks = [
            ("First chunk", {
                'content_hash': 'hash_a',
                'source_type': 'email',
                'source_id': 'msg1',
                'chunk_index': 0
            }),
            ("Second chunk", {
                'content_hash': 'hash_b',
                'source_type': 'email',
                'source_id': 'msg2',
                'chunk_index': 0
            })
        ]
        vector_store.add_chunks(chunks)

        existing_hashes = vector_store.get_existing_hashes()

        assert isinstance(existing_hashes, set)
        assert 'hash_a' in existing_hashes
        assert 'hash_b' in existing_hashes
        assert len(existing_hashes) == 2

    def test_vectorstore_empty_query(self, vector_store):
        """query on empty collection returns empty results."""
        results = vector_store.query("anything", n_results=10)

        assert results['documents'] == []
        assert results['metadatas'] == []
        assert results['distances'] == []
        assert results['ids'] == []
