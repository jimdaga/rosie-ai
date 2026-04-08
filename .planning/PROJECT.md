# Local Agent

## What This Is

A personal AI assistant ("Rosie") that runs locally and continuously ingests email, meeting notes, and calendar events from Google Workspace, building a queryable knowledge base about what you and your small team (3-8 people) are working on. Features a tile-based dashboard with dedicated task management, Google Calendar integration, and proactive task suggestions extracted from emails. Interact via CLI or a polished browser-based chat UI with a distinctive blue-slate visual design.

## Current Milestone: v3.0 Integrations & Agents

**Goal:** Connect external developer tools (Jira, GitHub) and add autonomous scheduled agents to evolve from a personal email/calendar assistant into a full developer productivity hub.

**Target features:**
- Repo cleanup and publish to GitHub (README, .gitignore, LICENSE, Docker, CI)
- Settings page overhaul (per-integration config pages, user preferences, chat personality)
- Jira integration (sprint cards on tasks page, Jira Cloud PAT auth, configurable filters)
- GitHub integration (repo monitoring, PR tracking with AI summaries, activity feed, PAT auth)
- AI agents with schedules (server-side scheduled prompts, in-app notifications, daily summaries)

## Core Value

Ask a natural language question about your team's work — like "What is Bob working on?" — and get an accurate, current answer drawn from emails and meeting notes, without manually reading everything yourself.

## Requirements

### Validated

- ✓ Local agent code with all data stored locally — v1.0
- ✓ Ingest Gmail messages continuously (near real-time) — v1.0
- ✓ Ingest Google Meet auto-generated meeting summaries (emailed) — v1.0
- ✓ Ingest linked Google Docs from meeting notes — v1.0
- ✓ Build and maintain a knowledge base of team members and their work — v1.0
- ✓ Answer natural language questions about team members' activities — v1.0
- ✓ CLI interface for querying the agent — v1.0
- ✓ Browser-based chat UI for querying the agent — v1.0
- ✓ Cloud AI integration (Claude) for reasoning over ingested data — v1.0
- ✓ Tile-based homepage redesign (chat + tasks as primary tiles) — v2.0
- ✓ Dedicated tasks page with notes field and detail view — v2.0
- ✓ Visual polish — distinctive blue-slate CSS theme — v2.0
- ✓ Agentic behavior — proactive task suggestions, safety guardrails — v2.0
- ✓ Google Calendar integration — sync, weekly view, chat tools, task-event linking — v2.0

### Active

- [ ] Repo cleanup, best-practice structure, and publish to GitHub
- [ ] Settings page overhaul with per-integration config pages and user preferences
- [ ] Jira Cloud integration — sprint cards on tasks page with PAT auth
- [ ] GitHub integration — repo monitoring, PR tracking, AI summaries with PAT auth
- [ ] AI agents with server-side scheduled prompts and in-app notifications

### Out of Scope

- Jira integration — moved to Active (v3.0)
- Slack integration — deferred to future milestone (may have corporate access limitations)
- Todoist sync — deferred, local todos sufficient for now
- Fully local LLM — cloud AI is acceptable
- Mobile app — desktop only for now, responsive grid preps for later

## Context

- User is on Google Workspace (Gmail, Google Meet, Google Docs, Google Calendar) through their company
- Team is small (3-8 people), so data volume is manageable
- User is new to agent development — this is a learning project as much as a product
- Cloud AI APIs are acceptable for processing work data (no strict privacy constraints)
- Python is the implementation language
- Shipped v2.0 with 10,228 LOC Python across 91 files (as of 2026-04-08)
- Tech stack: Python 3.13, Streamlit, ChromaDB, SQLite, sentence-transformers, AnthropicVertex
- Schema at v4 (SQLite migrations: users, emails, docs, todos, task_notes, calendar_events, task_suggestions)
- Calendar integrated via Google Calendar API with incremental syncToken sync
- v3.0 adds Jira Cloud and GitHub integrations (both via PAT auth, user has no admin access)
- v3.0 adds server-side scheduled agents (run while app is running, no external cron)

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
| Claude API only | Only paid resource available; no OpenAI budget | ✓ AnthropicVertex, claude-sonnet-4-6 — Validated Phase 3 |
| Local embeddings (sentence-transformers) | Free; avoids paid embedding API costs | ✓ all-MiniLM-L6-v2, 384-dim — Validated Phase 2 |
| ChromaDB + SQLite | Free, open-source, runs locally | ✓ ChromaDB persistent + SQLite — Validated Phase 2 |
| Python | Best ecosystem for AI/agent tooling | ✓ Python 3.13, uv — Validated Phase 1 |
| Both CLI and chat UI | User wants flexibility in interaction mode | ✓ Rich REPL + Streamlit — Validated Phase 3 |
| Near real-time sync | User wants current answers, not stale data | ✓ SyncDaemon with exponential backoff — Validated Phase 4 |
| st.navigation multi-page | Cleaner sidebar nav than manual routing | ✓ Good — Validated Phase 5 |
| Schema versioning with PRAGMA user_version | Idempotent migrations across restarts | ✓ Good — v1→v4 chain validated Phase 6-8 |
| OAuth scope upgrade pattern | Calendar scope added without breaking existing users | ✓ Good — graceful fallback Phase 7 |
| MAX_TOOL_TURNS=5, MAX_TOKENS=50K | Prevent runaway agentic loops and cost overruns | ✓ Good — Validated Phase 8 |
| CSS-styled HTML logo | More flexible than PIL generation | ✓ Good — Validated Phase 9 |

---
## Shipped Milestones

- **v1.0 MVP** (2026-04-06) — Core RAG pipeline: Gmail/Docs ingestion, knowledge base, CLI + Streamlit chat
- **v2.0 Agentic UI** (2026-04-08) — Tile-based dashboard, task management, calendar integration, proactive suggestions, visual polish

---
*Last updated: 2026-04-08 after v3.0 milestone start*
