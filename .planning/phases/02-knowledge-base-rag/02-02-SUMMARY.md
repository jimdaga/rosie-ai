---
phase: 02-knowledge-base-rag
plan: 02
subsystem: embeddings
tags: [rag, embeddings, vectorstore, chunking, chromadb, sentence-transformers]
dependency_graph:
  requires: []
  provides:
    - text_chunking_pipeline
    - sentence_transformers_embeddings
    - chromadb_vectorstore
  affects:
    - future_indexing_orchestrator
tech_stack:
  added:
    - chromadb==1.5.5
    - sentence-transformers==5.3.0
  patterns:
    - recursive_character_splitting_512_tokens_100_overlap
    - sha256_content_hashing_deduplication
    - chromadb_persistent_client_cosine_similarity
    - normalized_embeddings_384_dim
key_files:
  created:
    - src/local_agent/embeddings/__init__.py
    - src/local_agent/embeddings/chunker.py
    - src/local_agent/embeddings/embedder.py
    - src/local_agent/embeddings/vectorstore.py
    - tests/test_embeddings_chunker.py
    - tests/test_embeddings_embedder.py
    - tests/test_embeddings_vectorstore.py
  modified:
    - pyproject.toml
    - tests/conftest.py
    - uv.lock
decisions:
  - use_all_minilm_l6_v2_over_mpnet: "Chose all-MiniLM-L6-v2 (384-dim, 5x faster) over all-mpnet-base-v2 (768-dim, higher quality) for initial implementation based on research showing 84-85% accuracy is sufficient for small team use case"
  - word_based_token_approximation: "Used word count as rough token approximation in chunking (text.split()) to avoid dependency on tokenizer library at this stage"
  - sha256_for_content_hash: "Selected SHA256 for content hashing (64-char hex) over MD5 for better collision resistance despite deduplication-only use case"
  - cosine_similarity_metric: "Configured ChromaDB with cosine distance metric for semantic search, using normalized embeddings to enable faster dot-product similarity"
metrics:
  duration_minutes: 5
  tasks_completed: 2
  tests_added: 21
  tests_passing: 21
  files_created: 7
  dependencies_added: 2
  completed_date: "2026-04-03"
---

# Phase 02 Plan 02: Embedding Pipeline Summary

**One-liner:** Text chunking with recursive splitting (512 tokens, 100 overlap), sentence-transformers embeddings (all-MiniLM-L6-v2, 384-dim), and ChromaDB vector storage with hash-based deduplication

## What Was Built

Implemented the complete embedding pipeline for RAG retrieval:

1. **Text Chunking Module** (`chunker.py`):
   - Recursive character splitting at 512 tokens with 100-token overlap (69% accuracy per 2026 benchmark)
   - Per-message email chunking with thread metadata (subject, sender, date, thread_id, message_id)
   - Google Doc chunking with separate summary and transcript sections
   - SHA256 content hashing for deduplication (Plan 03 will use this)
   - All chunks include source_type, source_id, chunk_index, and content_hash metadata

2. **Embedder Module** (`embedder.py`):
   - sentence-transformers wrapper using all-MiniLM-L6-v2 model
   - 384-dimensional normalized embeddings
   - Single-text and batch embedding methods
   - Deterministic embeddings (same text produces same vector)

3. **VectorStore Module** (`vectorstore.py`):
   - ChromaDB PersistentClient with "rosie_knowledge" collection
   - Cosine similarity search with HNSW indexing
   - add_chunks() method with content_hash-based upsert for deduplication
   - query() method returning top-N results with metadata and distances
   - get_existing_hashes() for incremental indexing support

4. **Test Coverage**:
   - 11 chunker tests covering recursive split, email chunking, gdoc chunking, metadata
   - 4 embedder tests covering initialization, single/batch embedding, determinism
   - 6 vectorstore tests covering init, add, query, relevance, hash retrieval, empty collection

## Tasks Completed

| Task | Name | Commit | Files |
|------|------|--------|-------|
| 1 | Text chunking strategies | 1ffe17e | chunker.py, test_embeddings_chunker.py |
| 2 | Embedder and VectorStore | 9f7f015 | embedder.py, vectorstore.py, test_embeddings_embedder.py, test_embeddings_vectorstore.py, pyproject.toml |

## Deviations from Plan

None - plan executed exactly as written. All specified behaviors implemented and tested.

## Verification Results

```bash
uv run pytest tests/test_embeddings_chunker.py tests/test_embeddings_embedder.py tests/test_embeddings_vectorstore.py -x -v
```

All 21 tests pass:
- 11 chunker tests (100%)
- 4 embedder tests (100%)
- 6 vectorstore tests (100%)

Test execution time: ~11 seconds (after model download)

## Technical Decisions

1. **Model Selection**: Chose all-MiniLM-L6-v2 over all-mpnet-base-v2
   - Rationale: Research showed 84-85% accuracy sufficient for small team corpus, 5x speed advantage outweighs 2-3% accuracy loss
   - Future: Can upgrade to mpnet if retrieval quality testing shows issues

2. **Chunking Strategy**: Word-based approximation instead of tokenizer
   - Rationale: `text.split()` provides good-enough token approximation without additional dependency
   - Tradeoff: May chunk slightly differently than true token boundaries, but overlap mitigates risk

3. **Content Hashing**: SHA256 instead of MD5
   - Rationale: Better collision resistance for long-term deduplication despite performance overhead
   - Impact: 64-char hex strings in metadata vs 32-char for MD5

4. **Similarity Metric**: Cosine distance with normalized embeddings
   - Rationale: Normalized embeddings enable faster dot-product similarity instead of full cosine calculation
   - ChromaDB optimization: `normalize_embeddings=True` in both Embedder and VectorStore

## Integration Points

**Provides for Plan 03 (Incremental Indexing Orchestrator):**
- `chunker.chunk_email_message()` - per-message email chunking with metadata
- `chunker.chunk_gdoc_content()` - separate summary/transcript chunking
- `vectorstore.add_chunks()` - batch chunk storage with deduplication
- `vectorstore.get_existing_hashes()` - hash set for incremental indexing
- `embedder.embed()` - batch embedding generation (Plan 03 won't call directly - ChromaDB handles it)

**Chunk metadata schema** (shared with Plan 03):
```python
{
    'content_hash': str,      # SHA256 for deduplication
    'source_type': str,       # 'email' | 'gdoc_summary' | 'gdoc_transcript'
    'source_id': str,         # message_id or doc_id
    'chunk_index': int,       # 0-based position in source
    # Email-specific:
    'message_id': str,
    'thread_id': str,
    'subject': str,
    'sender': str,
    'date': str,              # ISO format
    # GDoc-specific:
    'doc_id': str,
    'doc_title': str,
    'doc_url': str,
    'is_transcript': bool,
}
```

## Known Limitations

1. **Chunking Token Approximation**: Word count != exact token count. May produce chunks slightly over/under 512 tokens. Overlap mitigates boundary issues.

2. **No Hybrid Search**: Pure semantic search only. If name/acronym lookup becomes critical, need to add BM25 sparse vectors (ChromaDB 1.5.5 supports this).

3. **Fixed Model**: all-MiniLM-L6-v2 hardcoded in VectorStore. Changing models requires re-indexing entire corpus.

4. **No Sentence Boundary Detection**: Recursive splitter uses word boundaries only. True sentence splitting would require NLP library.

## Next Steps (Plan 03)

Plan 03 (Incremental Indexing Orchestrator) will:
1. Use `chunker` functions to process emails and Google Docs
2. Call `vectorstore.get_existing_hashes()` before embedding new content
3. Filter out already-indexed chunks to avoid re-processing
4. Call `vectorstore.add_chunks()` with only new chunks
5. Integrate with Gmail sync pipeline from Phase 01

## Self-Check

Verifying created files exist:

```bash
[ -f "src/local_agent/embeddings/__init__.py" ] && echo "FOUND: __init__.py" || echo "MISSING: __init__.py"
[ -f "src/local_agent/embeddings/chunker.py" ] && echo "FOUND: chunker.py" || echo "MISSING: chunker.py"
[ -f "src/local_agent/embeddings/embedder.py" ] && echo "FOUND: embedder.py" || echo "MISSING: embedder.py"
[ -f "src/local_agent/embeddings/vectorstore.py" ] && echo "FOUND: vectorstore.py" || echo "MISSING: vectorstore.py"
```

Verifying commits exist:

```bash
git log --oneline --all | grep -q "1ffe17e" && echo "FOUND: 1ffe17e (Task 1)" || echo "MISSING: 1ffe17e"
git log --oneline --all | grep -q "9f7f015" && echo "FOUND: 9f7f015 (Task 2)" || echo "MISSING: 9f7f015"
```

## Self-Check: PASSED

All files created:
- FOUND: __init__.py
- FOUND: chunker.py
- FOUND: embedder.py
- FOUND: vectorstore.py

All commits verified:
- FOUND: 1ffe17e (Task 1)
- FOUND: 9f7f015 (Task 2)
