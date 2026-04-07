# Roadmap: Local Agent

## Milestones

- ✅ **v1.0 MVP** - Phases 1-4 (shipped 2026-04-06)
- 🚧 **v2.0 Agentic UI** - Phases 5-9 (in progress)

## Phases

<details>
<summary>✅ v1.0 MVP (Phases 1-4) - SHIPPED 2026-04-06</summary>

### Phase 1: Foundation & Data Access
**Goal**: Authenticate with Google Workspace and continuously ingest Gmail messages
**Requirements**: AUTH-01, AUTH-02, AUTH-03, INGE-01, INGE-05
**Success Criteria** (what must be TRUE):
  1. User can authenticate with Google Workspace via OAuth2 and tokens persist across restarts
  2. Agent can fetch Gmail messages and store them in local SQLite database
  3. OAuth tokens refresh automatically when expired
  4. All ingested email data is stored locally and accessible for downstream processing
**Plans**: 2/2 plans executed

Plans:
- [x] 01-01: Scaffold Python project with uv and implement SQLite storage layer
- [x] 01-02: OAuth2 authentication, Gmail sync pipeline, and CLI entry point

### Phase 2: Knowledge Base & RAG
**Goal**: Convert stored emails and documents into searchable knowledge base with semantic retrieval
**Requirements**: INGE-02, INGE-03, INGE-06, QUER-02, QUER-04
**Success Criteria** (what must be TRUE):
  1. Agent parses Google Meet summaries from emails and extracts meeting content
  2. Agent follows links in emails to fetch and store Google Docs content
  3. All ingested content is chunked, embedded, and stored in ChromaDB vector store
  4. System can retrieve relevant content chunks for a given natural language query
  5. Retrieval only processes new/changed content (incremental indexing)
**Plans**: 3/3 plans executed

Plans:
- [x] 02-01: Gemini meeting note detection and Google Docs content fetching
- [x] 02-02: Text chunking, sentence-transformers embeddings, and ChromaDB vector store
- [x] 02-03: Incremental indexing orchestrator and CLI 'index' command

### Phase 3: Query Interfaces
**Goal**: Users can ask natural language questions and receive accurate answers via CLI or web
**Requirements**: QUER-01, QUER-03, QUER-05, INTF-01, INTF-02, INTF-03
**Success Criteria** (what must be TRUE):
  1. User can ask questions via CLI and receive answers with source attribution
  2. User can ask questions via browser chat UI and see streaming responses
  3. Agent uses Claude API to reason over retrieved content accurately
  4. User can ask team-oriented questions like "What is Bob working on?"
  5. Both CLI and web UI query the same backend knowledge base
  6. Multi-turn conversations maintain context within a session
**Plans**: 3/3 plans executed

Plans:
- [x] 03-01: Shared query engine with Claude API streaming, RAG retrieval, and citations
- [x] 03-02: CLI chat REPL with Rich formatted streaming output
- [x] 03-03: Streamlit web chat UI with sidebar stats and sync button

### Phase 4: Production Ready
**Goal**: System runs continuously with near real-time data freshness and robust error handling
**Requirements**: INGE-04
**Success Criteria** (what must be TRUE):
  1. Agent continuously syncs new Gmail messages and Google Docs in background
  2. Background sync never blocks query operations (async execution)
  3. System gracefully handles API rate limits and network errors with exponential backoff
  4. User can see data freshness indicators ("Last synced: 2 minutes ago")
  5. Knowledge base stays current without manual intervention
**Plans**: 2/2 plans executed

Plans:
- [x] 04-01: SyncDaemon with backoff, concurrency control, tests, and CLI 'run' command
- [x] 04-02: Streamlit UI freshness indicators, stale banner, and daemon integration

</details>

### 🚧 v2.0 Agentic UI (In Progress)

**Milestone Goal:** Transform Rosie from a RAG chatbot into an agentic assistant with a polished tile-based UI, dedicated task management, and calendar awareness.

## Phase Details

### Phase 5: Multi-Page Foundation + Tile Homepage
**Goal**: Refactor from single-page to multi-page app with tile-based dashboard
**Depends on**: Phase 4
**Requirements**: UIDN-01, UIDN-02, UIDN-03
**Success Criteria** (what must be TRUE):
  1. User sees tile-based homepage with chat and tasks as primary tiles
  2. User can navigate between homepage, tasks page, and settings via multi-page navigation
  3. Tile layout adapts responsively to different window sizes (desktop, tablet, mobile)
  4. Session state persists across page navigation (selected tasks, chat history)
**Plans**: 2 plans

Plans:
- [x] 05-01-PLAN.md — Multi-page foundation: refactor app.py into entrypoint + page modules (Home, Chat, Tasks, Settings)
- [ ] 05-02-PLAN.md — Tile-based homepage with Chat/Tasks tiles and quick actions row

### Phase 6: Enhanced Task Management
**Goal**: Dedicated tasks page with detail view, notes field, and source provenance
**Depends on**: Phase 5
**Requirements**: TASK-01, TASK-02, TASK-03, TASK-04
**Success Criteria** (what must be TRUE):
  1. User can view full task list on dedicated tasks page
  2. User can click task to see detail view with title, priority, source, and creation date
  3. User can add and edit notes in task detail view
  4. Tasks show clear provenance (user-created vs AI-extracted with source link)
  5. Agent provides expanded todo tools (update, delete with notes support)
**Plans**: 4 plans

Plans:
- [x] 06-00-PLAN.md — Wave 0: Test stubs for storage functions (19 tests) and tasks UI (6 tests)
- [x] 06-01-PLAN.md — Schema migration (task_notes table) and new model functions (notes CRUD, update_todo, get_todo_by_id, get_source_url)
- [x] 06-02-PLAN.md — Agent tools (update_todo, delete_todo, add_note, get_todo_detail) and updated system prompt
- [ ] 06-03-PLAN.md — Enhanced tasks page UI with side-panel layout, filter tabs, detail view, notes timeline, and source provenance

### Phase 7: Calendar Integration
**Goal**: Sync Google Calendar events and display in homepage tile with RAG search
**Depends on**: Phase 6
**Requirements**: CALC-01, CALC-02, CALC-03, CALC-04
**Success Criteria** (what must be TRUE):
  1. Agent syncs Google Calendar events continuously into local storage
  2. User sees next 3-5 upcoming events in calendar tile on homepage
  3. User can link tasks to calendar events showing meeting context (attendees, notes)
  4. User can ask calendar questions via chat ("what meetings this week?")
  5. Calendar sync handles token invalidation gracefully with automatic full re-sync
**Plans**: 4 plans

Plans:
- [ ] 07-01-PLAN.md — Calendar API client, OAuth scope upgrade, schema migration v2->v3 (event_id)
- [ ] 07-02-PLAN.md — Calendar RAG sync (syncToken incremental), 4 chat tools (query_calendar, link_task_to_event, daily_summary, meeting_prep)
- [ ] 07-03-PLAN.md — Homepage restructure (full-width Quick Ask, Calendar 2/3 + Tasks 1/3), calendar page with weekly grid view
- [ ] 07-04-PLAN.md — Task-event linking UI in task detail panel (link/unlink events)

### Phase 8: Agentic Behavior
**Goal**: Proactive task suggestions and enhanced tool use with calendar awareness
**Depends on**: Phase 7
**Requirements**: AGNT-01, AGNT-02, AGNT-03
**Success Criteria** (what must be TRUE):
  1. Agent proactively suggests tasks from emails and meetings with confidence indicators
  2. User can approve or reject suggested tasks before creation
  3. Agent supports calendar tools in chat (query events, meeting prep, daily summary)
  4. Agent links emails, calendar events, and tasks with clear provenance trails
  5. Hard limits prevent runaway loops (max turns, token caps, timeouts)
**Plans**: 3 plans

Plans:
- [ ] 08-01-PLAN.md — Schema migration v3->v4 (suggestions table), suggestion CRUD with dedup, agentic loop guardrails (max turns, token budget)
- [ ] 08-02-PLAN.md — Email suggestion extraction with Claude Haiku, sync daemon integration, per-item timeout
- [ ] 08-03-PLAN.md — Suggestion UI on tasks page (approve/dismiss), homepage badge count, multi-source provenance

### Phase 9: Visual Polish
**Goal**: Distinctive visual design that differentiates from generic Streamlit apps
**Depends on**: Phase 8
**Requirements**: UIDN-04
**Success Criteria** (what must be TRUE):
  1. App uses custom CSS theme with distinctive color palette
  2. Visual design avoids AI design cliches (purple gradients, Inter font, nested cards)
  3. Navigation and tiles have icons and clear visual hierarchy
  4. Loading states and errors have polished UI (spinners, progress bars, clear messages)
**Plans**: 2 plans

Plans:
- [ ] 09-01-PLAN.md — Create theme.py module (CSS variables, typography, components, skeleton loaders), update app.py (inject theme, replace PIL logo, polish mascot), update config.toml
- [ ] 09-02-PLAN.md — Remove CSS from page files (chat, tasks, calendar, home), apply theme classes, visual verification checkpoint

## Progress

**Execution Order:**
Phases execute in numeric order: 5 → 6 → 7 → 8 → 9

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Foundation & Data Access | v1.0 | 2/2 | Complete | 2026-04-06 |
| 2. Knowledge Base & RAG | v1.0 | 3/3 | Complete | 2026-04-06 |
| 3. Query Interfaces | v1.0 | 3/3 | Complete | 2026-04-06 |
| 4. Production Ready | v1.0 | 2/2 | Complete | 2026-04-06 |
| 5. Multi-Page Foundation + Tile Homepage | v2.0 | 1/2 | In Progress | - |
| 6. Enhanced Task Management | v2.0 | 3/4 | In Progress | - |
| 7. Calendar Integration | v2.0 | 0/4 | Planned | - |
| 8. Agentic Behavior | v2.0 | 0/3 | Planned | - |
| 9. Visual Polish | v2.0 | 0/2 | Not started | - |

---

## Coverage Summary

**v1.0 Requirements:** 17 mapped (100%)
**v2.0 Requirements:** 15 mapped (100%)

### v2.0 Requirement Mapping

| Requirement | Phase | Category |
|-------------|-------|----------|
| UIDN-01 | 5 | UI Redesign |
| UIDN-02 | 5 | UI Redesign |
| UIDN-03 | 5 | UI Redesign |
| UIDN-04 | 9 | UI Redesign |
| TASK-01 | 6 | Task Management |
| TASK-02 | 6 | Task Management |
| TASK-03 | 6 | Task Management |
| TASK-04 | 6 | Task Management |
| CALC-01 | 7 | Calendar Integration |
| CALC-02 | 7 | Calendar Integration |
| CALC-03 | 7 | Calendar Integration |
| CALC-04 | 7 | Calendar Integration |
| AGNT-01 | 8 | Agentic Behavior |
| AGNT-02 | 8 | Agentic Behavior |
| AGNT-03 | 8 | Agentic Behavior |

---

## Notes

**Granularity Calibration:** Coarse granularity (3-5 phases) applied to v2.0 milestone:
- 15 requirements organized into 5 phases
- Averages 3 requirements per phase
- Natural clustering by feature category and dependencies

**Dependency Rationale:**
- Phase 5 establishes multi-page foundation that all other phases require
- Phase 6 validates enhanced tool use patterns before calendar complexity
- Phase 7 adds calendar integration after UI patterns stabilized
- Phase 8 adds agentic behavior only after all tooling in place (calendar + tasks)
- Phase 9 visual polish comes last (cosmetic, doesn't block functionality)

**Research Flags from SUMMARY.md:**
- Phase 7 (Calendar Integration) may need `/gsd:research-phase` for Google Calendar incremental sync patterns
- Phase 8 (Agentic Behavior) may need `/gsd:research-phase` for Claude API cost control and loop prevention
- Phases 5, 6, 9 use standard patterns with comprehensive documentation

---
*Last updated: 2026-04-07*
