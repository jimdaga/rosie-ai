---
phase: 03-query-interfaces
plan: 01
subsystem: query-engine
tags: [rag, claude-api, vertex-ai, streaming, citations]
dependency_graph:
  requires: [vectorstore, chromadb]
  provides: [query-engine, rag-backend]
  affects: [cli, streamlit-ui]
tech_stack:
  added: [anthropic-vertex, rich, streamlit]
  patterns: [streaming-generator, conversation-history, inline-citations]
key_files:
  created:
    - src/local_agent/query/__init__.py
    - src/local_agent/query/engine.py
    - src/local_agent/query/prompts.py
    - tests/test_query_engine.py
  modified:
    - pyproject.toml
    - tests/conftest.py
decisions:
  - "Use AnthropicVertex (not Anthropic) for Claude API access via Vertex AI"
  - "Retrieve top 5 chunks per query from ChromaDB"
  - "Maintain last 5 Q&A turns in conversation history"
  - "Stream responses token-by-token using generator pattern"
  - "Inline citations [1][2] with source list at bottom (Perplexity-style)"
  - "Return NO_INFO_RESPONSE when no chunks retrieved (honest, no hallucination)"
metrics:
  duration_minutes: 2
  completed_date: "2026-04-03"
  commits: 2
  files_created: 4
  files_modified: 2
  tests_added: 7
---

# Phase 03 Plan 01: Query Engine with AnthropicVertex Summary

**One-liner:** RAG query engine combining ChromaDB retrieval with Claude Sonnet 4.6 via Vertex AI, streaming responses with inline citations and conversation history.

## What Was Built

Created the shared query engine module that both CLI and Streamlit will import. The QueryEngine class:

1. Retrieves top 5 chunks from ChromaDB using VectorStore.query()
2. Formats context with numbered citations for email and gdoc sources
3. Streams Claude responses token-by-token using AnthropicVertex client
4. Maintains conversation history (last 5 turns) for follow-up context
5. Returns honest NO_INFO_RESPONSE when no relevant chunks found

## Key Implementation Details

### AnthropicVertex Integration
- Uses `from anthropic import AnthropicVertex` (NOT `anthropic.Anthropic()`)
- Auth via Google Cloud Application Default Credentials (gcloud ADC)
- Env vars: `ANTHROPIC_VERTEX_PROJECT_ID` (default: itpc-gcp-hcm-pe-eng-claude), `CLOUD_ML_REGION` (default: us-east5)
- Model: `claude-sonnet-4-6-20250514`
- Streaming API: `client.messages.stream(model=..., max_tokens=4096, messages=..., system=SYSTEM_PROMPT)`

### RAG Prompt Design
- SYSTEM_PROMPT instructs Rosie to answer from Context only
- Citation rules: inline [1][2] references with Sources section at end
- Email format: `[N] Email: "Subject" (YYYY-MM-DD)`
- Doc format: `[N] Doc: "Title"`
- No-answer instruction: suggest syncing emails or asking different question

### Conversation History
- Stores list of (question, answer) tuples
- Last 5 turns included in Claude messages for follow-up context
- Pruned to last 50 turns to avoid unbounded growth
- `reset_history()` method for session cleanup

### Response Streaming
- `query()` method returns Generator[str, None, None]
- Yields text chunks from `stream.text_stream`
- Accumulates full response for conversation history
- Compatible with both CLI REPL and Streamlit `st.write_stream()`

## TDD Execution

### RED Phase (commit f6c69f3)
Created 7 failing tests:
1. test_query_with_retrieval - verifies n_results=5 and streaming output
2. test_conversation_history - verifies only last 5 turns included
3. test_format_context_email - verifies email citation format
4. test_format_context_gdoc - verifies doc citation format
5. test_empty_retrieval - verifies NO_INFO_RESPONSE without Claude call
6. test_vertex_client_init - verifies AnthropicVertex with project_id/region
7. test_system_prompt_contains_citation_instructions - verifies prompt content

Added mock_anthropic_vertex fixture to conftest.py.

### GREEN Phase (commit 93d539e)
Implemented:
- src/local_agent/query/__init__.py - package init re-exporting QueryEngine
- src/local_agent/query/prompts.py - SYSTEM_PROMPT and NO_INFO_RESPONSE constants
- src/local_agent/query/engine.py - QueryEngine class with all methods
- pyproject.toml - added anthropic[vertex], rich, streamlit dependencies

All 7 tests passing.

### REFACTOR Phase
No refactoring needed. Code clean on first pass.

## Deviations from Plan

None - plan executed exactly as written.

## Requirements Satisfied

- QUER-01: Natural language questions over knowledge base
- QUER-03: Claude API reasoning via Vertex AI
- QUER-05: Team-oriented questions (via system prompt instructions)
- INTF-03: Shared backend for both CLI and Streamlit

## Files Created

- src/local_agent/query/__init__.py (3 lines)
- src/local_agent/query/engine.py (154 lines)
- src/local_agent/query/prompts.py (43 lines)
- tests/test_query_engine.py (155 lines)

## Files Modified

- pyproject.toml - added anthropic[vertex], rich, streamlit to dependencies
- tests/conftest.py - added mock_anthropic_vertex fixture

## Commits

1. f6c69f3: test(03-01): add failing tests for QueryEngine with AnthropicVertex
2. 93d539e: feat(03-01): implement QueryEngine with AnthropicVertex streaming

## Verification Results

- All 7 tests pass: `uv run pytest tests/test_query_engine.py -x -v`
- Import succeeds: `from local_agent.query import QueryEngine`
- Dependencies present: anthropic[vertex], rich, streamlit in pyproject.toml
- No ANTHROPIC_API_KEY references in src/local_agent/query/
- No anthropic.Anthropic( references in src/local_agent/query/

## Next Steps

- Plan 02: CLI chat REPL using Rich for terminal formatting
- Plan 03: Streamlit web chat UI with sidebar stats and sync button

Both will import and use this QueryEngine class.

## Self-Check: PASSED

Verified all created files exist:
- FOUND: src/local_agent/query/__init__.py
- FOUND: src/local_agent/query/engine.py
- FOUND: src/local_agent/query/prompts.py
- FOUND: tests/test_query_engine.py

Verified all commits exist:
- FOUND: f6c69f3
- FOUND: 93d539e

All claims in summary verified against actual repository state.
