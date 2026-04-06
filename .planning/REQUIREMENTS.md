# Requirements: Local Agent

**Defined:** 2026-04-03
**Core Value:** Ask a natural language question about your team's work and get an accurate, current answer drawn from emails and meeting notes.

## v1 Requirements (Complete)

### Authentication

- [x] **AUTH-01**: User can authenticate with Google Workspace via OAuth2
- [x] **AUTH-02**: OAuth tokens persist securely across agent restarts
- [x] **AUTH-03**: Agent gracefully handles token expiration and re-authentication

### Ingestion

- [x] **INGE-01**: Agent ingests Gmail messages from user's inbox
- [x] **INGE-02**: Agent parses Google Meet auto-generated meeting summaries from email
- [x] **INGE-03**: Agent follows and ingests linked Google Docs from meeting notes
- [x] **INGE-04**: Agent continuously syncs new data via polling (1-5 minute intervals)
- [x] **INGE-05**: Agent stores all ingested data locally (SQLite + ChromaDB)
- [x] **INGE-06**: Agent performs incremental sync (only processes new/changed content)

### Query

- [x] **QUER-01**: User can ask natural language questions about ingested data
- [x] **QUER-02**: Agent uses RAG (retrieval-augmented generation) to find relevant content
- [x] **QUER-03**: Agent uses Claude API for reasoning over retrieved content
- [x] **QUER-04**: Agent uses local embeddings (sentence-transformers) for vector search
- [x] **QUER-05**: User can ask team-oriented questions like "What is Bob working on?"

### Interface

- [x] **INTF-01**: User can interact via CLI REPL
- [x] **INTF-02**: User can interact via browser-based Streamlit chat UI
- [x] **INTF-03**: Chat responses include inline citations to source emails/docs

## v2 Requirements

### UI Redesign

- [ ] **UIDN-01**: Homepage uses tile-based layout with chat and tasks as primary tiles
- [ ] **UIDN-02**: Tile layout adapts responsively to window size
- [ ] **UIDN-03**: App uses multi-page navigation (homepage, tasks page)
- [ ] **UIDN-04**: App has distinctive visual design with custom CSS (not default Streamlit theme)

### Task Management

- [ ] **TASK-01**: User can view a dedicated tasks page with full task list
- [ ] **TASK-02**: User can view task detail with title, priority, source, and creation date
- [ ] **TASK-03**: User can add notes to tasks in the detail view
- [ ] **TASK-04**: Tasks show source provenance (user-created vs AI-extracted, with source doc/email link)

### Calendar Integration

- [ ] **CALC-01**: Agent syncs Google Calendar events into local storage
- [ ] **CALC-02**: Homepage displays upcoming events in a calendar tile (next 3-5 events)
- [ ] **CALC-03**: Tasks can be linked to calendar events showing meeting context (attendees, notes)
- [ ] **CALC-04**: Calendar events are searchable via RAG queries ("what meetings do I have this week?")

### Agentic Behavior

- [ ] **AGNT-01**: Agent proactively suggests tasks based on emails and meeting notes (with confidence threshold)
- [ ] **AGNT-02**: Chat supports calendar tools (query events, meeting prep, daily summary)
- [ ] **AGNT-03**: Agent links emails, calendar events, and tasks with provenance tracking

## Future Requirements

### Integrations

- **INTG-01**: Todoist sync for cross-device task access
- **INTG-02**: Jira integration for work ticket awareness
- **INTG-03**: Slack integration for team communication context

### Advanced

- **ADVN-01**: Mobile-responsive design for phone/tablet use
- **ADVN-02**: Task deadlines auto-suggested from calendar event dates
- **ADVN-03**: Autonomous calendar awareness ("meeting in 15 minutes")

## Out of Scope

| Feature | Reason |
|---------|--------|
| Calendar event creation/editing | Users have Google Calendar for CRUD; Rosie reads, not writes |
| Complex task hierarchies (subtasks, deps) | Keep tasks flat; link to source instead of parent/child |
| Drag-and-drop reordering | Priority + sort sufficient; adds complexity without clear value |
| Real-time collaborative editing | Single-user app; no conflict resolution needed |
| Full mobile app | Desktop-first; responsive grid preps for mobile later |
| Notification system | Proactive suggestions shown in-app, not push notifications |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| UIDN-01 | Pending | Pending |
| UIDN-02 | Pending | Pending |
| UIDN-03 | Pending | Pending |
| UIDN-04 | Pending | Pending |
| TASK-01 | Pending | Pending |
| TASK-02 | Pending | Pending |
| TASK-03 | Pending | Pending |
| TASK-04 | Pending | Pending |
| CALC-01 | Pending | Pending |
| CALC-02 | Pending | Pending |
| CALC-03 | Pending | Pending |
| CALC-04 | Pending | Pending |
| AGNT-01 | Pending | Pending |
| AGNT-02 | Pending | Pending |
| AGNT-03 | Pending | Pending |

**Coverage:**
- v2 requirements: 15 total
- Mapped to phases: 0
- Unmapped: 15 (pending roadmap)

---
*Requirements defined: 2026-04-03*
*Last updated: 2026-04-06 after v2.0 milestone start*
