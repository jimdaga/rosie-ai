# Phase 7: Calendar Integration - Context

**Gathered:** 2026-04-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Sync Google Calendar events and display them on the homepage tile and a dedicated calendar page. Make events searchable via RAG and provide chat tools for calendar queries. Enable task-calendar linking with both manual and AI-suggested approaches. No calendar event creation/editing (read-only). No autonomous proactive behavior (Phase 8).

</domain>

<decisions>
## Implementation Decisions

### Homepage layout redesign
- **Full-width Quick Ask** on top row (currently shares row with Tasks — this changes)
- **Calendar tile (2/3 width)** + **Tasks tile (1/3 width)** in the row below
- Stat cards row stays above as-is
- Calendar tile shows **today's remaining events** with time + title + duration per row
- Empty state: "All clear! Next: Tomorrow 9:00 [Event Title]" — peeks at next upcoming event
- Calendar tile header has "View all →" link to dedicated calendar page

### Dedicated calendar page
- **Weekly grid view** — day columns with time slots, like Google Calendar's week view
- New page added to `st.navigation`: Home, Chat, Tasks, **Calendar**, Settings
- Events displayed in grid cells with title and duration

### Data strategy — live API + RAG cache
- **No local SQLite table for events** — homepage and calendar page fetch live from Google Calendar API
- **ChromaDB embedding for RAG** — events are synced into vector store for semantic search
- RAG sync runs during regular daemon sync cycle (same as email indexing)
- 7-day lookahead window for API queries
- This keeps display always fresh while enabling "meetings about the redesign" style queries

### OAuth scope upgrade
- Add `https://www.googleapis.com/auth/calendar.readonly` to SCOPES
- **Auto-detect + prompt**: on startup, detect missing Calendar scope in existing token
- Show non-blocking banner: "Calendar features require re-authentication" with a button
- Rest of app works without calendar until re-auth completes
- After re-auth, calendar features activate automatically

### Task-calendar linking
- **Both manual + AI-suggested** link creation
- Manual: "Link to event" button in task detail panel reveals dropdown of upcoming events (next 7 days)
- AI-suggested: Rosie suggests links when creating tasks from emails/meetings ("This task came from your 2pm Design Review")
- Linked event display in task detail: **event title + time only** (minimal)
- Linked events are **clickable** — open Google Calendar event in new browser tab (same pattern as email source provenance links)
- Store link as event_id reference on the todo record

### Chat tools (4 new tools)
- **query_calendar** — "what meetings this week?", "when is my next 1:1 with Bob?" — queries live API + RAG
- **link_task_to_event** — "link task 5 to my 2pm meeting" — finds event, creates link
- **daily_summary** — "what's my day look like?" — today's events + pending tasks as morning briefing
- **meeting_prep** — "prep me for my 2pm meeting" — shows attendees, recent emails from attendees, linked tasks
- Tools follow existing pattern in `query/engine.py` (TOOLS list + `_execute_tool` dispatch)

### Claude's Discretion
- RAG embedding strategy for calendar events (text chunking approach, metadata fields)
- Weekly grid view implementation details (CSS/HTML approach within Streamlit)
- Calendar API error handling patterns (rate limits, 410 errors)
- How to match AI-suggested event links (heuristic for connecting emails to meetings)
- Responsive behavior of calendar tile on narrow screens (stack vertically)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project requirements
- `.planning/REQUIREMENTS.md` — CALC-01 (sync events), CALC-02 (calendar tile), CALC-03 (task-event linking), CALC-04 (RAG search)
- `.planning/ROADMAP.md` — Phase 7 success criteria (5 items)

### Prior phase context
- `.planning/phases/05-multi-page-foundation-tile-homepage/05-CONTEXT.md` — Homepage tile layout decisions, st.navigation setup, shared resources pattern, session state patterns
- `.planning/phases/06-enhanced-task-management/06-CONTEXT.md` — Task detail panel layout, source provenance display pattern, tool definitions pattern, schema versioning

### Existing implementation
- `src/local_agent/auth/oauth.py` — OAuth SCOPES (currently Gmail + Docs only), credential loading/refresh logic
- `src/local_agent/pages/home.py` — Current homepage layout (stat cards, Quick Ask + Tasks tiles) — must be restructured
- `src/local_agent/pages/tasks.py` — Task detail panel with source provenance — linking UI goes here
- `src/local_agent/storage/database.py` — Schema versioning with PRAGMA user_version (currently v2)
- `src/local_agent/storage/models.py` — Todo CRUD functions — needs event_id field support
- `src/local_agent/query/engine.py` — Tool definitions and execution — 4 new calendar tools added here
- `src/local_agent/sync/daemon.py` — SyncDaemon class — calendar RAG embedding added to sync cycle
- `src/local_agent/indexing/` — Existing embedding pipeline for emails/docs — calendar events follow same pattern

### Blockers flagged in STATE.md
- "Calendar API 410 error handling must be implemented from day one"
- "SQLite WAL mode should be verified enabled before concurrent calendar sync" (less relevant now with live API approach, but RAG sync still uses DB)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `auth/oauth.py` — OAuth flow with scope-based auth, token refresh, browser flow fallback. Add Calendar scope here.
- `pages/home.py` — Dashboard layout with stat cards, Quick Ask, Recent Tasks. Restructure: Quick Ask full-width, Calendar + Tasks below.
- `pages/tasks.py` — Task detail panel with side-panel layout, source provenance badges, clickable source links. Add "Link to event" dropdown here.
- `query/engine.py` — TOOLS list + `_execute_tool()` dispatch pattern. Add 4 calendar tools following same pattern.
- `sync/daemon.py` — SyncDaemon with backoff. Calendar RAG embedding hooks into existing sync_fn.
- `indexing/` — Embedding pipeline (sentence-transformers, ChromaDB). Calendar events follow same embed flow.

### Established Patterns
- `@st.cache_resource` for singleton resources (DB, vector store, daemon)
- `st.session_state` for per-page state
- Schema versioning with `PRAGMA user_version` for migrations
- Tool confirmation pattern: "MUST confirm" in tool description for destructive actions
- Source provenance display: badge + clickable link opening in new tab

### Integration Points
- `oauth.py` SCOPES list — add calendar.readonly
- `home.py` — restructure tile layout (full-width Quick Ask, 2/3 Calendar + 1/3 Tasks)
- `tasks.py` detail panel — add "Link to event" dropdown and linked event display
- `engine.py` — add query_calendar, link_task_to_event, daily_summary, meeting_prep tools
- `prompts.py` — update system prompt to describe calendar capabilities
- `app.py` — add Calendar page to st.navigation
- New file: `pages/calendar.py` — weekly grid view
- New file: `calendar/client.py` (or similar) — Google Calendar API client for live queries
- `database.py` — migration v2→v3: add event_id column to todos table for linking

</code_context>

<specifics>
## Specific Ideas

- Homepage layout change is deliberate: user wants calendar to be prominent (2/3 width) since it's the most time-sensitive information on the dashboard
- Weekly grid view was chosen despite Streamlit complexity — user wants a real calendar experience, not just a list
- meeting_prep kept in Phase 7 scope (not deferred to Phase 8) — user sees it as a natural calendar tool, not requiring Phase 8's autonomous behavior
- Live API approach chosen over local cache because calendar data is small and user wants it always fresh

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 07-calendar-integration*
*Context gathered: 2026-04-06*
