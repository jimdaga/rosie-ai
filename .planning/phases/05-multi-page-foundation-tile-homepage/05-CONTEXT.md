# Phase 5: Multi-Page Foundation + Tile Homepage - Context

**Gathered:** 2026-04-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Refactor the current single-page Streamlit app (`app.py`) into a multi-page app with sidebar navigation and a tile-based dashboard homepage. Pages: Home (tiles), Chat, Tasks, Settings. Current sidebar content redistributed across pages and homepage quick actions. No new data sources, no new query capabilities, no visual polish (Phase 9).

</domain>

<decisions>
## Implementation Decisions

### Tile layout & content
- Homepage has two primary tiles: **Chat** and **Tasks**, arranged side-by-side
- Below tiles: a **quick actions row** with Add Task button, last synced indicator, and KB stats (indexed chunks count)
- **Chat tile** shows status summary (e.g., "5 conversations today") with a "Start chatting" button — clicking navigates to Chat page
- **Tasks tile** shows top 3-5 pending tasks with priority indicators — clicking navigates to Tasks page
- Tiles are **clickable** — they double as large navigation targets to their respective pages
- On narrow screens, tiles **stack vertically** (Chat on top, Tasks below) — use Streamlit's natural column collapse
- No Sync Now button on homepage — moved to Settings page

### Navigation structure
- **Sidebar navigation** using Streamlit's native `st.navigation` / `st.Page` API
- Four pages: **Home** (tiles dashboard), **Chat**, **Tasks**, **Settings**
- Sidebar contains **nav links only** — no stats, no extra info. Clean and minimal.
- Same sidebar visible on all pages (consistent navigation)
- KB stats and last synced info moved to homepage quick actions row (not sidebar)

### Chat page behavior
- Clicking Chat tile on homepage **navigates to the chat page** (no inline expand or modal)
- Chat page is full-width content area with the **same global sidebar** as all other pages
- **Stale data warning banner** appears on chat page only (not homepage, not tasks, not settings)
- Rosie mascot placement deferred to Phase 9 (UI redesign) — user leans toward bottom-right but wants design phase to decide

### Settings page (Phase 5 scope)
- Contains **Sync Now** button (moved from sidebar)
- Contains **placeholder sections** for future settings (API config, sync interval, etc.)
- No KB stats display on settings page (stats are on homepage quick actions row)

### Session state & transitions
- **Chat history** persists across page navigation within a session — resets only on browser refresh
- No scroll position or task selection persistence needed for Phase 5
- **Streamlit `st.navigation` API** for multi-page routing (requires Streamlit 1.36+)
- **Centralized resource initialization** in main app.py — daemon, DB connection, vector store all initialized with `@st.cache_resource` in the entry point. Pages import shared resources.
- Page transitions are **instant** (Streamlit default) — no spinners or animations

### Claude's Discretion
- Exact file structure for multi-page app (pages/ directory layout)
- How to structure shared resource imports across pages
- Quick actions row styling and spacing
- Task list compact rendering in tile
- Exact status summary text/format for chat tile

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

No external specs — requirements are fully captured in decisions above and the following project files:

### Project requirements
- `.planning/REQUIREMENTS.md` — UIDN-01 (tile layout), UIDN-02 (responsive), UIDN-03 (multi-page nav)
- `.planning/ROADMAP.md` — Phase 5 success criteria (4 items)

### Prior phase context
- `.planning/phases/03-query-interfaces/03-CONTEXT.md` — Streamlit chosen, chat UI decisions, sidebar layout, session memory (last 5 turns)
- `.planning/phases/04-production-ready/04-CONTEXT.md` — Sync daemon design, freshness indicators, stale banner logic

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/local_agent/app.py` — Current single-page app (~220 lines). Must be refactored into entry point + page modules. Contains all initialization logic, sidebar, chat, and tasks code.
- `src/local_agent/storage/models.py` — `get_sync_state()`, `get_todo_counts()`, `list_todos()`, `create_todo()`, `update_todo_status()`, `delete_todo()` — all task/sync functions ready to use from any page
- `src/local_agent/query/` — QueryEngine class for chat page
- `src/local_agent/sync/daemon.py` — SyncDaemon class, currently started in app.py with `@st.cache_resource`
- `src/local_agent/assets/rosie.webp` — Mascot image

### Established Patterns
- `@st.cache_resource` for singleton resources (vector store, DB connection, daemon)
- `st.session_state` for chat messages
- `structlog` for logging
- `python-dotenv` for config
- Sidebar layout with `st.sidebar` context manager

### Integration Points
- `app.py` becomes the multi-page entry point using `st.navigation()` + `st.Page()`
- New page files needed: `pages/home.py`, `pages/chat.py`, `pages/tasks.py`, `pages/settings.py`
- Chat page absorbs current chat logic from app.py
- Tasks page absorbs current sidebar tasks section from app.py
- Settings page gets Sync Now button (currently in sidebar)
- Homepage is new code: tile layout + quick actions row

</code_context>

<specifics>
## Specific Ideas

- User wants chat history persistence across sessions in the future, but explicitly said "we don't need that now" — just session-level persistence for Phase 5
- Sync Now deliberately moved to Settings — user doesn't want users running sync unless they need to
- User wants consistent sidebar across all pages ("I want the same sidebar across all pages")

</specifics>

<deferred>
## Deferred Ideas

- **Chat history persistence across sessions** — user wants to allow continuing previous conversations in a future phase
- **Rosie mascot placement** — deferred to Phase 9 (Visual Polish / UI redesign). User leans toward bottom-right but wants design phase to finalize.
- **Calendar tile on homepage** — Phase 7 will add this
- **Sync Now on homepage** — user explicitly doesn't want this; stays in Settings only

</deferred>

---

*Phase: 05-multi-page-foundation-tile-homepage*
*Context gathered: 2026-04-06*
