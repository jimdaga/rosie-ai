# Roadmap: Local Agent

**Project:** Local AI Personal Knowledge Agent
**Core Value:** Ask a natural language question about your team's work and get an accurate, current answer drawn from emails and meeting notes.
**Granularity:** Coarse (4 phases)
**Created:** 2026-04-03

## Phases

- [x] **Phase 1: Foundation & Data Access** - Establish authentication, storage, and basic data ingestion
- [x] **Phase 2: Knowledge Base & RAG** - Build retrieval-augmented generation pipeline with embeddings and vector search
- [x] **Phase 3: Query Interfaces** - Deploy CLI and web chat UI with agent orchestration
- [ ] **Phase 4: Production Ready** - Enable continuous sync and finalize system reliability

## Phase Details

### Phase 1: Foundation & Data Access
**Goal:** Users can authenticate with Google Workspace and the system can fetch and store emails and documents locally.

**Depends on:** Nothing (first phase)

**Requirements:** AUTH-01, AUTH-02, AUTH-03, INGE-01, INGE-05

**Success Criteria** (what must be TRUE):
1. User can authenticate with Google Workspace via OAuth2 and tokens persist across agent restarts
2. Agent can fetch Gmail messages from user's inbox and store them in local SQLite database
3. OAuth tokens refresh automatically when expired without requiring user re-authentication
4. All ingested email data is stored locally and accessible for downstream processing

**Plans:** 2/2 plans executed

Plans:
- [x] 01-01-PLAN.md — Scaffold Python project with uv and implement SQLite storage layer
- [x] 01-02-PLAN.md — OAuth2 authentication, Gmail sync pipeline, and CLI entry point

---

### Phase 2: Knowledge Base & RAG
**Goal:** System can convert stored emails and documents into searchable knowledge base with semantic retrieval.

**Depends on:** Phase 1 (requires stored email/doc data)

**Requirements:** INGE-02, INGE-03, INGE-06, QUER-02, QUER-04

**Success Criteria** (what must be TRUE):
1. Agent parses Google Meet summaries from emails and extracts meeting content
2. Agent follows links in emails to fetch and store Google Docs content
3. All ingested content is chunked, embedded, and stored in ChromaDB vector store
4. System can retrieve relevant content chunks for a given natural language query using hybrid search
5. Retrieval only processes new/changed content (incremental indexing based on content hashing)

**Plans:** 3/3 plans executed

Plans:
- [x] 02-01-PLAN.md — Gemini meeting note detection from Gmail and Google Docs content fetching
- [x] 02-02-PLAN.md — Text chunking, sentence-transformers embeddings, and ChromaDB vector store
- [x] 02-03-PLAN.md — Incremental indexing orchestrator and CLI 'index' command

---

### Phase 3: Query Interfaces
**Goal:** Users can ask natural language questions and receive accurate answers through CLI or web interface.

**Depends on:** Phase 2 (requires RAG retrieval working)

**Requirements:** QUER-01, QUER-03, QUER-05, INTF-01, INTF-02, INTF-03

**Success Criteria** (what must be TRUE):
1. User can ask questions via CLI and receive answers with source attribution (links to emails/docs)
2. User can ask questions via browser chat UI and see streaming responses in real-time
3. Agent uses Claude API to reason over retrieved content and answer questions accurately
4. User can ask team-oriented questions like "What is Bob working on?" and get relevant answers
5. Both CLI and web UI query the same backend knowledge base (no data divergence)
6. Multi-turn conversations maintain context within a session

**Plans:** 3 plans

Plans:
- [x] 03-01-PLAN.md — Shared query engine with Claude API streaming, RAG retrieval, and citation formatting (DONE: 03-01-SUMMARY.md)
- [x] 03-02-PLAN.md — CLI chat REPL with Rich formatted streaming output (DONE: 03-02-SUMMARY.md)
- [x] 03-03-PLAN.md — Streamlit web chat UI with sidebar stats and sync button (DONE: 03-03-SUMMARY.md)

---

### Phase 4: Production Ready
**Goal:** System runs continuously with near real-time data freshness and robust error handling.

**Depends on:** Phase 3 (requires query interfaces validated)

**Requirements:** INGE-04

**Success Criteria** (what must be TRUE):
1. Agent continuously syncs new Gmail messages and Google Docs in background (1-5 minute intervals)
2. Background sync never blocks query operations (async execution)
3. System gracefully handles API rate limits and network errors with exponential backoff
4. User can see data freshness indicators ("Last synced: 2 minutes ago")
5. Knowledge base stays current without manual intervention

**Plans:** 2 plans

Plans:
- [x] 04-01-PLAN.md — SyncDaemon with backoff, concurrency control, tests, and CLI 'run' command
- [x] 04-02-PLAN.md — Streamlit UI freshness indicators, stale banner, and daemon integration

---

## Progress

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation & Data Access | 2/2 | Complete | 2026-04-03 |
| 2. Knowledge Base & RAG | 3/3 | Complete | 2026-04-03 |
| 3. Query Interfaces | 3/3 | Complete | 2026-04-03 |
| 4. Production Ready | 2/2 | Complete | 2026-04-06 |

---

## Coverage Summary

**Total v1 Requirements:** 17
**Mapped to Phases:** 17 (100%)
**Unmapped:** 0

### Requirement Mapping

| Requirement | Phase | Category |
|-------------|-------|----------|
| AUTH-01 | 1 | Authentication |
| AUTH-02 | 1 | Authentication |
| AUTH-03 | 1 | Authentication |
| INGE-01 | 1 | Ingestion |
| INGE-02 | 2 | Ingestion |
| INGE-03 | 2 | Ingestion |
| INGE-04 | 4 | Ingestion |
| INGE-05 | 1 | Ingestion |
| INGE-06 | 2 | Ingestion |
| QUER-01 | 3 | Query |
| QUER-02 | 2 | Query |
| QUER-03 | 3 | Query |
| QUER-04 | 2 | Query |
| QUER-05 | 3 | Query |
| INTF-01 | 3 | Interface |
| INTF-02 | 3 | Interface |
| INTF-03 | 3 | Interface |

---

## Notes

**Granularity Calibration:** Coarse granularity applied by combining research's 5-phase suggestion into 4 phases:
- Research Phase 1 (Foundation) + Phase 2 partial (basic ingestion) -> Roadmap Phase 1
- Research Phase 2 (RAG Pipeline) -> Roadmap Phase 2
- Research Phase 3 (CLI) + Phase 5 (Web UI) -> Roadmap Phase 3
- Research Phase 4 (Continuous Sync) -> Roadmap Phase 4

**Dependency Rationale:**
- Phase 1 establishes data access (auth + storage) that all other phases require
- Phase 2 builds knowledge base that enables queries
- Phase 3 delivers user-facing query capabilities once retrieval works
- Phase 4 adds continuous sync polish after core functionality validated

**Research Flags from SUMMARY.md:**
- Phase 4 may need `/gsd:research-phase` for Gmail push notifications if polling proves insufficient
- All other phases use standard patterns with comprehensive documentation

---
*Last updated: 2026-04-06*

## Project Status: v1.0 MILESTONE REACHED

All 4 phases complete. All 17 v1 requirements satisfied. System is production-ready with:
- Google Workspace authentication and data ingestion (Phase 1)
- Knowledge base with RAG retrieval (Phase 2)
- CLI and web chat interfaces (Phase 3)
- Continuous background sync with freshness indicators (Phase 4)
