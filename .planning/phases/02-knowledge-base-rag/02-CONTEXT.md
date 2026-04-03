---
phase: 2
name: Knowledge Base & RAG
created: 2026-04-03
---

# Phase 2 Context: Knowledge Base & RAG

## Agent Name

The agent is called **Rosie** (from The Jetsons). Use this name in CLI output, logs, and user-facing messages.

## Meeting Summary Detection

- Gemini meeting notes arrive via email from `gemini-notes@google.com`
- User filters these to skip inbox and applies Gmail label `"Gemini"`
- Detection strategy: query Gmail API for messages with label "Gemini" (not inbox scanning)
- Each meeting summary is treated independently (no linking of recurring meetings)
- Ingest all meetings — no exclusions by type or participant

## Google Docs Ingestion

- Gemini emails link to a Google Doc containing both the meeting summary and full transcript
- Fetch linked Google Docs from Gemini summary emails (one-time snapshot, not re-fetched on subsequent syncs)
- Google Doc structure: summary section at top, full transcript below (separated by heading)
- Only fetch Google Docs (skip Slides, Sheets, or other linked file types)
- Log access permission errors (don't silently skip) so user knows what Rosie couldn't reach
- No recursive link-following — only fetch docs directly linked in the Gemini email

## Chunking Strategy

- **Regular emails:** Chunk per-message (threads are typically short, 2-3 replies). Attach thread metadata (subject, sender, date) to each chunk for retrieval context.
- **Gemini meeting summaries (email body):** Usually ~1 page. Index as a single chunk if under threshold, split if longer.
- **Gemini Google Docs (summary section):** Extract summary section as a single chunk.
- **Gemini Google Docs (transcript section):** Long transcripts need aggressive chunking with overlap. Detect summary/transcript boundary by heading (e.g., "Transcript").
- **Retrieval:** Top-N chunks with synthesis across multiple sources (not single-source answers).

## Incremental Indexing

- Use content hashing to detect new/changed content (INGE-06)
- Only embed and store chunks for content not already in ChromaDB
- Emails already have historyId-based incremental sync from Phase 1 — indexing layer should respect this

## Prior Decisions (from Phase 1 / PROJECT.md)

- Embedding model: sentence-transformers (local, free) — specific model TBD by researcher (candidates: all-MiniLM-L6-v2, all-mpnet-base-v2)
- Vector store: ChromaDB (local, free)
- Structured storage: SQLite with WAL mode (already built in Phase 1)
- Auth: Google OAuth2 already working, token refresh handled
- Gmail sync: Full + incremental sync already built, CLI entry point exists

## Code Integration Points

- `src/local_agent/storage/models.py` — message insert/query functions (extend for meeting notes metadata?)
- `src/local_agent/gmail/sync.py` — existing sync pipeline (add label-based query for "Gemini" label)
- `src/local_agent/gmail/client.py` — Gmail API client with retry logic (reuse for Docs API?)
- `src/local_agent/cli.py` — CLI entry point (add indexing commands)

## Deferred Ideas

- Re-fetching Google Docs on subsequent syncs to catch updates (living documents)
- Slides/Sheets content extraction
- Linking recurring meeting summaries into a series
