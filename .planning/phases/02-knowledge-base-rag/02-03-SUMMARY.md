---
phase: 02-knowledge-base-rag
plan: 03
subsystem: indexing-pipeline
tags: [indexing, orchestration, deduplication, cli]
dependency_graph:
  requires:
    - 02-01-gmail-gdocs-integration
    - 02-02-embedding-pipeline
  provides:
    - incremental-indexing
    - content-hashing
    - cli-index-command
  affects:
    - vector-store-population
    - knowledge-base-management
tech_stack:
  added:
    - hashlib.sha256 for content deduplication
  patterns:
    - Incremental indexing with hash-based filtering
    - End-to-end pipeline orchestration
    - Permission error handling for Google Docs
key_files:
  created:
    - src/local_agent/indexing/__init__.py
    - src/local_agent/indexing/hasher.py
    - src/local_agent/indexing/orchestrator.py
    - tests/test_indexing_hasher.py
    - tests/test_indexing_orchestrator.py
  modified:
    - src/local_agent/storage/models.py (added get_all_messages)
    - src/local_agent/cli.py (added cmd_index, Google Docs imports)
    - src/local_agent/auth/oauth.py (added documents.readonly scope)
    - tests/conftest.py (added mock_vector_store fixture)
decisions:
  - decision: SHA256 for content hashing
    rationale: Better collision resistance than MD5, standard library availability
    alternatives: [MD5 (weaker), xxHash (requires extra dependency)]
  - decision: Filter chunks before embedding
    rationale: Avoids redundant embedding computation for existing content
    alternatives: [Embed first then deduplicate (wasteful)]
  - decision: Log and skip permission-denied Google Docs
    rationale: User may not have access to all linked docs, shouldn't block indexing
    alternatives: [Fail entire pipeline (too strict), retry indefinitely (wasteful)]
  - decision: Single CLI index command (not auto-sync)
    rationale: User controls when indexing happens, avoids unexpected API quota usage
    alternatives: [Auto-index on sync (less control), background daemon (Phase 4)]
metrics:
  duration: 189s
  completed: 2026-04-03T19:19:42Z
  tasks_completed: 2
  files_created: 5
  files_modified: 4
  tests_added: 10
  commits: 2
---

# Phase 02 Plan 03: Indexing Pipeline & CLI Summary

**One-liner:** SHA256-based incremental indexing pipeline connecting Gmail/Docs ingestion with ChromaDB vector store, exposed via `local-agent index` CLI command.

## Objective

Wire the incremental indexing pipeline that connects Gmail/Docs ingestion with the embedding/vector store, and expose it via CLI. Complete the Phase 2 knowledge base by orchestrating all modules into a single indexing pipeline that processes emails and Gemini meeting docs, chunks them, filters duplicates via content hashing, and stores new chunks in ChromaDB.

## What Was Built

### Core Components

**1. Content Hashing (hasher.py)**
- `hash_content()`: SHA256 hashing for content deduplication
- `filter_new_chunks()`: Filters chunks whose content_hash already exists in vector store
- Logged filtering stats: total chunks, new chunks, skipped chunks

**2. Indexing Orchestrator (orchestrator.py)**
- `index_emails()`: Reads all messages from SQLite, chunks them, filters new ones, adds to vector store
- `index_gemini_docs()`: Fetches Gemini notes, extracts Google Docs links, fetches docs, chunks and indexes
- `run_indexing()`: Coordinates full pipeline (emails + docs), returns metrics
- Graceful handling of Google Docs permission errors (403/404)

**3. CLI Integration**
- Added `cmd_index()` command to CLI
- Wired to argparse as `local-agent index` subcommand
- Creates ChromaDB vector store at `~/.local-agent/data/chroma_db`
- Prints indexing results: email chunks, doc chunks, total vectors

**4. OAuth Scope Update**
- Added `https://www.googleapis.com/auth/documents.readonly` to SCOPES
- Enables Google Docs API access for fetching meeting notes

### Database Extensions

- Added `get_all_messages()` to `storage/models.py` for bulk email retrieval

### Testing

**10 TDD tests added:**
- `test_hash_content`: SHA256 hash determinism and known value validation
- `test_filter_new_chunks_*`: All-new, some-existing, all-existing scenarios
- `test_index_emails_processes_all_messages`: End-to-end email indexing
- `test_index_emails_skips_already_indexed`: Incremental behavior verification
- `test_index_gemini_docs_fetches_and_indexes`: Full Gemini docs pipeline
- `test_index_gemini_docs_logs_permission_error`: Graceful 403/404 handling
- `test_run_indexing_calls_both`: Orchestrator integration test

All 90 tests in the suite pass (including all Phase 1 and Phase 2 tests).

## Deviations from Plan

None - plan executed exactly as written.

## Technical Highlights

### Incremental Indexing Flow

1. **Get existing hashes:** Query ChromaDB for all `content_hash` values in metadata
2. **Chunk content:** Email messages or Google Docs → text chunks with metadata
3. **Filter new chunks:** Keep only chunks whose `content_hash` not in existing set
4. **Embed and store:** Pass new chunks to VectorStore.add_chunks() (embeds via SentenceTransformer)

### Content Hash Strategy

- SHA256 hash computed by chunker (in `embeddings/chunker.py`)
- Stored in chunk metadata as `content_hash`
- Used as ChromaDB document ID (automatic upsert on duplicate)
- Filtering happens **before** embedding to save computation

### Permission Error Handling

Google Docs fetch can fail with:
- 403 Forbidden: User doesn't have view access
- 404 Not Found: Document deleted or ID invalid

Orchestrator logs warning and continues (doesn't block entire indexing run).

### CLI User Experience

```bash
# First-time setup
local-agent auth
local-agent sync --days 30

# Build knowledge base
local-agent index
# Output:
# Rosie indexed 42 email chunks and 15 doc chunks.
# Total vectors in knowledge base: 57
```

## Integration Points

### Upstream Dependencies
- **02-01 (Gmail/Docs):** Uses `fetch_gemini_notes`, `extract_gdocs_links`, `fetch_document`, `extract_text_from_doc`
- **02-02 (Embeddings):** Uses `chunk_email_message`, `chunk_gdoc_content`, `VectorStore.add_chunks`
- **Phase 1 (Storage):** Uses `get_all_messages`, `get_db_connection`, `init_schema`

### Downstream Impact
- **Phase 3 (Query):** Knowledge base is now populated and ready for RAG queries
- **Phase 4 (Production):** Indexing command can be scheduled or triggered automatically

## File Structure

```
src/local_agent/indexing/
├── __init__.py          # Package marker
├── hasher.py            # SHA256 hashing + chunk filtering
└── orchestrator.py      # End-to-end indexing pipeline

tests/
├── test_indexing_hasher.py       # 5 tests
└── test_indexing_orchestrator.py # 5 tests
```

## Commits

1. **98dfdb1:** `feat(02-03): implement content hasher and indexing orchestrator`
   - SHA256 content hashing
   - Filter new chunks
   - Email and Gemini docs indexing
   - get_all_messages database function
   - 10 TDD tests

2. **6130e95:** `feat(02-03): add CLI index command and Google Docs OAuth scope`
   - documents.readonly OAuth scope
   - cmd_index CLI command
   - Argparse wiring

## Success Criteria

- [x] Content hashing with SHA256 enables deduplication
- [x] Indexing orchestrator processes emails and Gemini docs end-to-end
- [x] Incremental indexing only embeds new/changed content
- [x] CLI 'index' command is functional
- [x] OAuth scopes include Google Docs readonly
- [x] Full test suite passes (all Phase 1 + Phase 2 tests)

## Performance

- **Duration:** 189 seconds (3.2 minutes)
- **Tasks completed:** 2
- **Files created:** 5
- **Files modified:** 4
- **Tests added:** 10
- **Test suite:** 90 tests, all passing

## Next Steps (Phase 02 Plan 04 - if exists)

Phase 2 complete. Ready for Phase 3 (Query Interfaces):
- RAG query pipeline
- CLI query command
- Chat UI (if planned)

## Self-Check

Verifying all claims in this summary:

**Created files:**
- FOUND: src/local_agent/indexing/__init__.py
- FOUND: src/local_agent/indexing/hasher.py
- FOUND: src/local_agent/indexing/orchestrator.py
- FOUND: tests/test_indexing_hasher.py
- FOUND: tests/test_indexing_orchestrator.py

**Commits:**
- FOUND: 98dfdb1 (content hasher and orchestrator)
- FOUND: 6130e95 (CLI index command and OAuth scope)

**Self-Check: PASSED**
