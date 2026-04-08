# Local Agent

## What This Is

A personal AI assistant that runs locally and continuously ingests email and meeting notes from Google Workspace, building a queryable knowledge base about what you and your small team (3-8 people) are working on. Interact via CLI or a browser-based chat UI, with cloud AI (Claude/GPT) handling the reasoning.

## Core Value

Ask a natural language question about your team's work — like "What is Bob working on?" — and get an accurate, current answer drawn from emails and meeting notes, without manually reading everything yourself.

## Requirements

### Validated

- [x] Local agent code with all data stored locally — Validated in Phase 1: Foundation & Data Access
- [x] Ingest Gmail messages continuously (near real-time) — Validated in Phase 1: Foundation & Data Access
- [x] Ingest Google Meet auto-generated meeting summaries (emailed) — Validated in Phase 2: Knowledge Base & RAG
- [x] Ingest linked Google Docs from meeting notes — Validated in Phase 2: Knowledge Base & RAG
- [x] Build and maintain a knowledge base of team members and their work — Validated in Phase 2: Knowledge Base & RAG
- [x] Answer natural language questions about team members' activities — Validated in Phase 3: Query Interfaces
- [x] CLI interface for querying the agent — Validated in Phase 3: Query Interfaces
- [x] Browser-based chat UI for querying the agent — Validated in Phase 3: Query Interfaces
- [x] Cloud AI integration (Claude or GPT) for reasoning over ingested data — Validated in Phase 3: Query Interfaces

### Active

- [ ] Tile-based homepage redesign (chat + tasks as primary tiles)
- [ ] Dedicated tasks page with notes field and detail view
- [ ] Visual polish — distinctive, non-generic design
- [x] More agentic behavior — autonomous actions, richer tool use — Validated in Phase 8: Agentic Behavior
- [ ] Google Calendar integration

### Out of Scope

- Jira integration — deferred to future milestone
- Slack integration — deferred to future milestone (may have corporate access limitations)
- Todoist sync — deferred, local todos sufficient for now
- Fully local LLM — cloud AI is acceptable
- Mobile app — desktop only for now

## Context

- User is on Google Workspace (Gmail, Google Meet, Google Docs) through their company
- Team is small (3-8 people), so data volume is manageable
- User is new to agent development — this is a learning project as much as a product
- Cloud AI APIs are acceptable for processing work data (no strict privacy constraints)
- Python is the implementation language
- Future extensibility to other tools (calendar, Jira, Slack) is a design consideration but not v1 scope

## Constraints

- **Platform**: macOS laptop — agent runs locally
- **Language**: Python
- **AI**: Claude API only — no OpenAI or other paid LLM APIs
- **Cost**: Free/open-source tools only (except Claude API) — no paid SaaS databases, no paid embedding APIs
- **Data source**: Google Workspace (Gmail API, Google Docs API)
- **Auth**: Google OAuth2 for API access
- **Storage**: All ingested data stored locally on the laptop

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Claude API only | Only paid resource available; no OpenAI budget | AnthropicVertex, claude-sonnet-4-6 — Validated Phase 3 |
| Local embeddings (sentence-transformers) | Free; avoids paid embedding API costs | all-MiniLM-L6-v2, 384-dim — Validated Phase 2 |
| ChromaDB + SQLite | Free, open-source, runs locally | ChromaDB persistent + SQLite — Validated Phase 2 |
| Python | Best ecosystem for AI/agent tooling | — Pending |
| Both CLI and chat UI | User wants flexibility in interaction mode | Rich REPL + Streamlit — Validated Phase 3 |
| Near real-time sync | User wants current answers, not stale data | — Pending |

---
## Current Milestone: v2.0 Agentic UI

**Goal:** Transform Rosie from a RAG chatbot into an agentic assistant with a polished tile-based UI, dedicated task management, and calendar awareness.

**Target features:**
- Tile-based homepage (chat + tasks as primary tiles)
- Dedicated tasks page with notes and detail view
- Visual design overhaul
- More agentic behavior (autonomous actions, richer tool use)
- Google Calendar integration

---
*Last updated: 2026-04-08 — Phase 8 (Agentic Behavior) complete*
