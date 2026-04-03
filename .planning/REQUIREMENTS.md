# Requirements: Local Agent

**Defined:** 2026-04-03
**Core Value:** Ask a natural language question about your team's work and get an accurate, current answer drawn from emails and meeting notes.

## v1 Requirements

### Authentication

- [ ] **AUTH-01**: User can authenticate with Google Workspace via OAuth2
- [ ] **AUTH-02**: OAuth tokens persist securely across agent restarts
- [ ] **AUTH-03**: Agent gracefully handles token expiration and re-authentication

### Ingestion

- [ ] **INGE-01**: Agent ingests Gmail messages from user's inbox
- [ ] **INGE-02**: Agent parses Google Meet auto-generated meeting summaries from email
- [ ] **INGE-03**: Agent follows and ingests linked Google Docs from meeting notes
- [ ] **INGE-04**: Agent continuously syncs new data via polling (1-5 minute intervals)
- [ ] **INGE-05**: Agent stores all ingested data locally (SQLite + ChromaDB)
- [ ] **INGE-06**: Agent performs incremental sync (only processes new/changed content)

### Query

- [ ] **QUER-01**: User can ask natural language questions about ingested data
- [ ] **QUER-02**: Agent uses RAG (retrieval-augmented generation) to find relevant content
- [ ] **QUER-03**: Agent uses Claude API for reasoning over retrieved content
- [ ] **QUER-04**: Agent uses local embeddings (sentence-transformers) for vector search
- [ ] **QUER-05**: User can ask team-oriented questions like "What is Bob working on?"

### Interface

- [ ] **INTF-01**: User can query the agent via CLI in the terminal
- [ ] **INTF-02**: User can query the agent via browser-based chat UI
- [ ] **INTF-03**: Both interfaces share the same backend/knowledge base

## v2 Requirements

### Conversations

- **CONV-01**: Agent retains context across multi-turn conversations
- **CONV-02**: Agent supports follow-up questions without re-stating context

### Team Intelligence

- **TEAM-01**: Agent extracts team member entities from ingested data
- **TEAM-02**: Agent builds knowledge graph of people, projects, and relationships
- **TEAM-03**: Agent resolves entity aliases ("Bob" = "Robert" = "bob@company.com")

### Integrations

- **INTG-01**: Agent ingests calendar events
- **INTG-02**: Agent ingests Jira ticket activity
- **INTG-03**: Agent ingests Slack messages (if corporate access permits)

### Advanced Sync

- **SYNC-01**: Agent supports webhook-based near real-time sync
- **SYNC-02**: Agent provides historical trend analysis ("What changed this month?")

### Proactive

- **PROA-01**: Agent generates proactive weekly summaries of team activity
- **PROA-02**: Agent detects significant changes in team focus areas

## Out of Scope

| Feature | Reason |
|---------|--------|
| OpenAI API / paid embedding APIs | Cost constraint — Claude API only, local embeddings |
| Paid SaaS databases (Pinecone, etc.) | Cost constraint — local-only storage (SQLite, ChromaDB) |
| Screen capture / Rewind-style recording | Noisy data with low signal-to-noise ratio |
| Autonomous actions (auto-reply, auto-create tickets) | Premature automation without testing |
| Mobile app | Desktop only for v1; validate value first |
| Sentiment analysis on teammates | Privacy concern even in small teams |
| Custom LLM fine-tuning | Overkill for 3-8 person team; RAG sufficient |
| Multi-user permissions / access control | Premature for single-user personal assistant |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| AUTH-01 | — | Pending |
| AUTH-02 | — | Pending |
| AUTH-03 | — | Pending |
| INGE-01 | — | Pending |
| INGE-02 | — | Pending |
| INGE-03 | — | Pending |
| INGE-04 | — | Pending |
| INGE-05 | — | Pending |
| INGE-06 | — | Pending |
| QUER-01 | — | Pending |
| QUER-02 | — | Pending |
| QUER-03 | — | Pending |
| QUER-04 | — | Pending |
| QUER-05 | — | Pending |
| INTF-01 | — | Pending |
| INTF-02 | — | Pending |
| INTF-03 | — | Pending |

**Coverage:**
- v1 requirements: 17 total
- Mapped to phases: 0
- Unmapped: 17 ⚠️

---
*Requirements defined: 2026-04-03*
*Last updated: 2026-04-03 after initial definition*
