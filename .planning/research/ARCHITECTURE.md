# Architecture Research

**Domain:** Streamlit + SQLite + Tool-Use Agentic UI Redesign
**Researched:** 2026-04-03
**Confidence:** HIGH

## Current Architecture (v1.0)

### System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                     PRESENTATION LAYER                          │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  Streamlit Single-Page App (app.py)                      │   │
│  │  - Chat interface                                        │   │
│  │  - Sidebar (metrics, todos, sync button)                 │   │
│  │  - Session state management                              │   │
│  └───────────────────┬──────────────────────────────────────┘   │
├────────────────────────┼──────────────────────────────────────────┤
│                     AGENT LAYER                                 │
│  ┌─────────────────┴─────────────────┐                          │
│  │   QueryEngine (AnthropicVertex)   │                          │
│  │   - Tool use with 4 tools         │                          │
│  │   - Conversation history (50)     │                          │
│  │   - Streaming responses           │                          │
│  └───────┬─────────────────┬─────────┘                          │
├──────────┼─────────────────┼────────────────────────────────────┤
│          │                 │        BACKGROUND SERVICES         │
│  ┌───────▼──────┐    ┌────▼──────────────────────────┐          │
│  │ VectorStore  │    │     SyncDaemon (thread)      │          │
│  │  (ChromaDB)  │    │  - 10-min interval           │          │
│  │  - RAG       │    │  - Gmail sync + indexing     │          │
│  │  - Hashing   │    │  - Exponential backoff       │          │
│  └──────────────┘    └──────────────────────────────┘          │
├─────────────────────────────────────────────────────────────────┤
│                     DATA LAYER                                  │
│  ┌───────────┐  ┌────────────┐  ┌─────────────────┐            │
│  │  SQLite   │  │  ChromaDB  │  │  Google APIs    │            │
│  │  - msgs   │  │  - chunks  │  │  - Gmail        │            │
│  │  - todos  │  │  - embeds  │  │  - Docs         │            │
│  │  - sync   │  │  - hashes  │  │  - OAuth2       │            │
│  └───────────┘  └────────────┘  └─────────────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

### Current Component Responsibilities

| Component | Responsibility | Current Implementation |
|-----------|----------------|------------------------|
| **app.py** | UI entrypoint, chat display, sidebar widgets | Streamlit single-page (180 LOC), st.chat_message, st.sidebar |
| **QueryEngine** | Agentic reasoning, tool orchestration | AnthropicVertex, 4 tools (search, add_todo, list_todos, complete_todo), 3-phase flow |
| **VectorStore** | RAG retrieval, embedding storage | ChromaDB persistent, all-MiniLM-L6-v2 (384-dim), hash-based dedup |
| **SyncDaemon** | Background data sync | Threading-based, 10-min interval, rate limit + auth error handling |
| **Database** | Structured data storage | SQLite (WAL mode), 4 tables (messages, todos, sync_state, processed_docs) |
| **Google APIs** | External data sources | Gmail API, Docs API, OAuth2 with token.json |

### Current Data Flow

```
User Question
    ↓
QueryEngine (Phase 1: tool decision)
    ↓ (if search_knowledge tool)
VectorStore.query(n_results=5) → format context
    ↓
QueryEngine (Phase 2: tool execution)
    ↓
QueryEngine (Phase 3: streaming response)
    ↓
Streamlit chat display
```

### Background Sync Flow

```
SyncDaemon (10-min timer)
    ↓
sync_messages(gmail_service, conn) → SQLite messages table
    ↓
run_indexing(conn, gmail, docs, vector_store)
    ├─→ index_emails(conn, vector_store) → ChromaDB
    └─→ index_gemini_docs(gmail, docs, vector_store) → ChromaDB + extract_action_items → SQLite todos
    ↓
update_sync_state(conn, timestamp)
```

---

## Proposed Architecture (v2.0 Agentic UI)

### Multi-Page Structure with st.navigation

**Pattern:** Entrypoint file as router with st.Page and st.navigation

```
local-agent/
├── src/local_agent/
│   ├── app.py                    # ENTRYPOINT (router + shared elements)
│   ├── pages/
│   │   ├── __init__.py
│   │   ├── chat.py               # Chat interface (moved from app.py)
│   │   ├── tasks.py              # Dedicated tasks page
│   │   └── settings.py           # Settings/sync controls
│   ├── components/               # NEW - Shared UI components
│   │   ├── __init__.py
│   │   ├── tiles.py              # Tile layout components
│   │   └── widgets.py            # Reusable widgets
│   ├── calendar/                 # NEW - Calendar integration
│   │   ├── __init__.py
│   │   ├── client.py             # Google Calendar API
│   │   └── sync.py               # Calendar sync logic
│   └── [existing modules unchanged]
```

### v2.0 System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                  PRESENTATION LAYER (MULTI-PAGE)                │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │  app.py (Entrypoint/Router)                              │   │
│  │  - st.navigation() with tile homepage                    │   │
│  │  - Shared session state                                  │   │
│  │  - Common header/footer                                  │   │
│  └────┬─────────────────┬─────────────────┬─────────────────┘   │
│       │                 │                 │                     │
│  ┌────▼──────┐    ┌─────▼──────┐    ┌────▼──────────┐          │
│  │ chat.py   │    │ tasks.py   │    │ settings.py   │          │
│  │ - Chat UI │    │ - Task mgmt│    │ - Sync/config │          │
│  │ - History │    │ - Details  │    │ - Freshness   │          │
│  └───────────┘    └────────────┘    └───────────────┘          │
├─────────────────────────────────────────────────────────────────┤
│                     AGENT LAYER (ENHANCED)                      │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │   QueryEngine (Enhanced Tool Use)                       │    │
│  │   - NEW: calendar tools (list_events, create_event)     │    │
│  │   - NEW: update_todo, delete_todo tools                 │    │
│  │   - Programmatic tool calling (optional)                │    │
│  │   - Parallel tool execution                             │    │
│  └───────┬─────────────────────────────────┬───────────────┘    │
├──────────┼─────────────────────────────────┼────────────────────┤
│          │                                 │  BACKGROUND        │
│  ┌───────▼──────┐    ┌──────────────────┐ │  SERVICES          │
│  │ VectorStore  │    │  Enhanced Sync   │ │                    │
│  │  (ChromaDB)  │    │  - Gmail sync    │◄┼─ SyncDaemon       │
│  │  - RAG       │    │  - Calendar sync │ │   (unchanged)      │
│  │  - Hashing   │    │  - Docs indexing │ │                    │
│  └──────────────┘    └──────────────────┘ │                    │
├─────────────────────────────────────────────────────────────────┤
│                     DATA LAYER (EXTENDED)                       │
│  ┌───────────┐  ┌────────────┐  ┌──────────────────────┐       │
│  │  SQLite   │  │  ChromaDB  │  │  Google APIs         │       │
│  │  + events │  │  (unchanged)│  │  + Calendar API      │       │
│  │  + notes  │  │            │  │    (OAuth2 shared)   │       │
│  └───────────┘  └────────────┘  └──────────────────────┘       │
└─────────────────────────────────────────────────────────────────┘
```

### Integration Points: Current → v2.0

| Feature | Integration Strategy | Affected Components |
|---------|---------------------|---------------------|
| **Tile Homepage** | Refactor app.py as router; move chat UI to pages/chat.py; add tile layout in app.py entrypoint | app.py (refactor), pages/chat.py (new), components/tiles.py (new) |
| **Dedicated Tasks Page** | Create pages/tasks.py; add update_todo/delete_todo tools to QueryEngine | pages/tasks.py (new), query/engine.py (modify), storage/models.py (unchanged - funcs exist) |
| **Calendar Integration** | Add calendar/ module; new Google Calendar client; sync calendar events to SQLite; add calendar tools to QueryEngine | calendar/client.py (new), calendar/sync.py (new), storage/database.py (add events table), query/engine.py (add tools) |
| **Visual Polish** | Create components/tiles.py and components/widgets.py for reusable UI; add custom CSS via st.markdown | components/ (new), app.py (add theming) |
| **More Agentic Behavior** | Expand tool set (calendar, enhanced todos); optionally enable programmatic tool calling for multi-step workflows | query/engine.py (add tools, optionally add programmatic calling) |

---

## Architectural Patterns

### Pattern 1: Multi-Page App with st.navigation (Streamlit 2026)

**What:** Entrypoint file acts as router using st.navigation(); pages defined as Python files or functions via st.Page().

**When to use:** Apps with multiple distinct views (chat, tasks, settings) that share common state and services.

**Trade-offs:**
- ✅ Clean separation of concerns
- ✅ Session state persists across pages
- ✅ Shared resources (DB, QueryEngine) via st.cache_resource
- ❌ Must structure as entrypoint + page files (can't use pages/ directory if using st.navigation)
- ❌ st.navigation() must be called exactly once per run, only in entrypoint

**Example:**
```python
# app.py (entrypoint)
import streamlit as st

pg = st.navigation([
    st.Page("pages/chat.py", title="Chat", icon="💬"),
    st.Page("pages/tasks.py", title="Tasks", icon="✅"),
    st.Page("pages/settings.py", title="Settings", icon="⚙️"),
])
pg.run()
```

**Source:** [Streamlit Multi-page Apps Documentation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation)

### Pattern 2: Tile-Based Dashboard Layout

**What:** Use st.columns() + st.container(height=...) to create card/tile layouts for homepage.

**When to use:** When you want a dashboard-style landing page with multiple entry points (chat tile, tasks tile, metrics tile).

**Trade-offs:**
- ✅ Visually distinct from generic Streamlit apps
- ✅ Organizes attention, helps users compare/act faster
- ✅ Responsive to different screen sizes
- ❌ Streamlit recommends not nesting columns more than once (brittle layouts)
- ❌ Limited flex layout control compared to custom HTML/CSS

**Example:**
```python
# Homepage with tiles
row1 = st.columns(2)
with row1[0]:
    with st.container(height=300, border=True):
        st.subheader("💬 Chat")
        st.write("Ask about your team's work")
        if st.button("Open Chat", use_container_width=True):
            st.switch_page("pages/chat.py")

with row1[1]:
    with st.container(height=300, border=True):
        st.subheader("✅ Tasks")
        st.metric("Pending", todo_counts['pending'])
        if st.button("Manage Tasks", use_container_width=True):
            st.switch_page("pages/tasks.py")
```

**Source:** [Streamlit Layouts and Containers](https://docs.streamlit.io/develop/api-reference/layout)

### Pattern 3: Shared Session State Across Pages

**What:** st.session_state persists data across pages in multi-page apps for the duration of the session.

**When to use:** Sharing user-specific data (current query, selected task ID) between pages without re-initialization.

**Trade-offs:**
- ✅ Simple key-value API (dict-like or attribute syntax)
- ✅ Works across all pages automatically
- ✅ Supports any pickle-serializable Python object
- ❌ Not a cache for large shared datasets (use st.cache_resource for that)
- ❌ Cleared when session ends (browser tab close)

**Example:**
```python
# pages/tasks.py - set selected task
if st.button(f"View {task['title']}"):
    st.session_state.selected_task_id = task['id']
    st.rerun()

# pages/task_detail.py - read selected task
if 'selected_task_id' in st.session_state:
    task_id = st.session_state.selected_task_id
    task = get_todo_by_id(conn, task_id)
```

**Source:** [Streamlit Session State](https://docs.streamlit.io/develop/concepts/architecture/session-state)

### Pattern 4: OAuth2 Scope Consolidation (Google APIs)

**What:** Google Workspace APIs (Gmail, Docs, Calendar) share the same OAuth2 authentication pattern with different scopes.

**When to use:** Adding new Google API (Calendar) to existing OAuth-authenticated app (Gmail, Docs).

**Trade-offs:**
- ✅ Same token.json file can store all scopes
- ✅ User authorizes once for all scopes
- ✅ Consistent credential refresh logic
- ❌ Changing scopes requires re-authorization (delete token.json)
- ❌ All scopes requested upfront (can't be granular per-feature)

**Implementation:**
```python
# auth/oauth.py (updated)
SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/documents.readonly",
    "https://www.googleapis.com/auth/calendar.readonly",  # NEW
]

# calendar/client.py
from googleapiclient.discovery import build

def build_calendar_service(creds):
    """Build Calendar API service (same pattern as Gmail/Docs)."""
    return build('calendar', 'v3', credentials=creds)
```

**Source:** [Google Calendar API Python Quickstart](https://developers.google.com/workspace/calendar/api/quickstart/python)

### Pattern 5: Tool Use with Claude (Enhanced)

**What:** Define tools as JSON schemas; Claude decides when/how to use them; execute tools and return results.

**When to use:** Giving Claude capabilities beyond RAG (task management, calendar access, multi-step workflows).

**2026 Enhancements:**
- **Parallel tool execution:** Claude 4 models call multiple tools simultaneously
- **Programmatic tool calling:** Tools can be called from within code execution for multi-step workflows (reduces latency, token consumption)
- **Tool search tool:** Access thousands of tools without consuming context

**Trade-offs:**
- ✅ Natural language interface to structured actions
- ✅ Parallel execution speeds up multi-tool queries
- ✅ Programmatic calling enables complex workflows (e.g., "check all calendar conflicts for next week")
- ❌ Programmatic calling requires code execution (not eligible for ZDR)
- ❌ More tools = more context consumed (tool search tool helps at scale)

**Standard Tool Use Example:**
```python
TOOLS = [
    {
        "name": "list_calendar_events",
        "description": "List calendar events for a date range",
        "input_schema": {
            "type": "object",
            "properties": {
                "time_min": {"type": "string", "description": "ISO 8601 start time"},
                "time_max": {"type": "string", "description": "ISO 8601 end time"}
            },
            "required": ["time_min", "time_max"]
        }
    }
]
```

**Programmatic Tool Calling Example (Optional Advanced Pattern):**
```python
# For workflows like "check calendar conflicts for all todos"
TOOLS = [
    {"type": "code_execution_20260120", "name": "code_execution"},
    {
        "name": "get_calendar_events",
        "description": "Get events for a specific day",
        "input_schema": {...},
        "allowed_callers": ["code_execution_20260120"]  # Can be called from code
    }
]

# Claude can then write:
# todos = await list_todos()
# for todo in todos:
#     events = await get_calendar_events(todo['due_date'])
#     if has_conflict(events):
#         print(f"Conflict for {todo['title']}")
```

**Sources:**
- [Anthropic Tool Use Overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
- [Programmatic Tool Calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling)

---

## Data Flow Changes

### Enhanced Tool Execution Flow (v2.0)

```
User Question (chat or task action)
    ↓
QueryEngine.query() [Phase 1: tool decision with enhanced tools]
    ↓
Claude decides: search_knowledge | calendar tool | todo tool | direct response
    ↓
[If calendar tool]
    ├─→ list_calendar_events(time_min, time_max)
    │       ↓
    │   CalendarClient.list_events() → Google Calendar API
    │       ↓
    │   Format results → JSON
    ↓
[If enhanced todo tool]
    ├─→ update_todo(id, title, priority, notes)  # NEW notes field
    │       ↓
    │   storage/models.py → SQLite todos table
    ↓
QueryEngine [Phase 3: stream response with context]
    ↓
Streamlit page (chat.py or tasks.py)
```

### Calendar Sync Flow (Background)

```
SyncDaemon (10-min interval)
    ↓
sync_messages(gmail_service, conn)  # Existing
    ↓
sync_calendar(calendar_service, conn)  # NEW
    ├─→ list_events(timeMin=now, timeMax=now+30days)
    ├─→ Insert/update events table in SQLite
    └─→ Optional: Extract event-based todos (e.g., "Prep for X meeting")
    ↓
run_indexing(...)  # Existing
```

---

## Database Schema Changes

### New Tables (SQLite)

```sql
-- Calendar events cache
CREATE TABLE IF NOT EXISTS calendar_events (
    event_id TEXT PRIMARY KEY,
    calendar_id TEXT NOT NULL,
    summary TEXT,
    description TEXT,
    start_time INTEGER NOT NULL,  -- Unix timestamp
    end_time INTEGER NOT NULL,
    attendees TEXT,  -- JSON array
    created_at INTEGER DEFAULT (strftime('%s', 'now')),
    synced_at INTEGER
);

CREATE INDEX idx_events_time ON calendar_events(start_time, end_time);

-- Enhanced todos table (modify existing)
ALTER TABLE todos ADD COLUMN notes TEXT;  -- For task details/context
```

### Session State Schema (Streamlit)

```python
# Shared across pages via st.session_state
{
    "messages": [],  # Chat history (existing)
    "selected_task_id": None,  # NEW - for task detail view
    "current_page": "home",  # NEW - for tile navigation
    "calendar_view_range": (start, end),  # NEW - for calendar filtering
}
```

---

## Component Responsibilities (v2.0)

| Component | Responsibility | Implementation Changes |
|-----------|----------------|------------------------|
| **app.py** | Router + tile homepage + shared elements | REFACTOR: Move chat UI to pages/chat.py; add st.navigation() with tiles; define shared services (QueryEngine, DB, etc.) |
| **pages/chat.py** | Chat interface | NEW: Extract from app.py; use st.session_state.messages; call shared QueryEngine |
| **pages/tasks.py** | Task management with detail view | NEW: List/filter todos; detail view with notes field; update/delete actions |
| **pages/settings.py** | Sync controls, metrics, freshness | NEW: Move sidebar content here; add manual calendar sync button |
| **components/tiles.py** | Tile layout helpers | NEW: Reusable tile() function with st.container + border + height |
| **calendar/client.py** | Google Calendar API client | NEW: build_calendar_service(), list_events(), create_event() |
| **calendar/sync.py** | Calendar sync logic | NEW: sync_calendar() to fetch events and update SQLite |
| **query/engine.py** | Agentic reasoning + tool orchestration | MODIFY: Add calendar tools (list_events, create_event); add enhanced todo tools (update, delete) |
| **storage/models.py** | Database operations | MODIFY: Add calendar_events table funcs; add notes field to update_todo() |

---

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| **Current (1 user)** | Single-page Streamlit is fine; SQLite + ChromaDB local is sufficient |
| **v2.0 (1 user, richer features)** | Multi-page structure improves UX; background sync handles Gmail + Calendar; no performance bottlenecks expected |
| **Future (3-8 users)** | Consider multi-user auth (Streamlit auth component); shared ChromaDB + SQLite on network drive or cloud; rate limits become relevant |
| **Scale (100+ users)** | Replace SQLite with PostgreSQL; replace ChromaDB with Pinecone/Weaviate; move to cloud hosting (GCP Cloud Run); add user workspace isolation |

### Scaling Priorities for v2.0

1. **First bottleneck:** Sync time if calendar has 1000+ events
   - **Fix:** Add pagination to calendar sync; cache events in SQLite; only sync last 30 days
2. **Second bottleneck:** Tool execution latency for multi-step workflows
   - **Fix:** Enable programmatic tool calling to reduce round-trips
3. **Third bottleneck:** UI responsiveness with large chat history
   - **Fix:** Paginate st.session_state.messages; only load last 50 messages

---

## Anti-Patterns

### Anti-Pattern 1: Mixing pages/ Directory with st.navigation

**What people do:** Create a pages/ folder AND use st.navigation() in app.py.

**Why it's wrong:** Streamlit ignores pages/ directory when st.navigation() is used, causing confusion.

**Do this instead:** Choose one approach:
- Use st.navigation() with explicit st.Page() definitions (recommended for v2.0)
- OR use pages/ directory auto-discovery (not compatible with tile homepage)

**Source:** [Streamlit Multi-page Apps Overview](https://docs.streamlit.io/develop/concepts/multipage-apps/overview)

### Anti-Pattern 2: Deep Column Nesting

**What people do:** Nest st.columns() more than once (e.g., columns inside columns inside columns).

**Why it's wrong:** Creates brittle layouts that break on different screen sizes; harder to read.

**Do this instead:** Use one level of columns for tile rows; use st.container for vertical grouping within tiles.

**Source:** [Streamlit Layouts Best Practices](https://docs.streamlit.io/develop/api-reference/layout)

### Anti-Pattern 3: Treating Session State as Global Cache

**What people do:** Store large datasets (entire ChromaDB index, all todos) in st.session_state.

**Why it's wrong:** Session state is per-user, not shared; duplicates data across sessions; slow serialization.

**Do this instead:** Use st.cache_resource for shared resources (DB connections, QueryEngine); use st.cache_data for large query results; session state for user-specific UI state only.

**Source:** [Streamlit Session State](https://docs.streamlit.io/develop/concepts/architecture/session-state)

### Anti-Pattern 4: Adding All Calendar Events to Vector Store

**What people do:** Chunk and embed every calendar event into ChromaDB.

**Why it's wrong:** Calendar events are structured data (time, attendees, title) best queried via filters, not semantic search; bloats vector store.

**Do this instead:** Store calendar events in SQLite with time-based indexes; use calendar tools to query by date range; only embed meeting notes/descriptions if they contain rich context.

### Anti-Pattern 5: Re-requesting OAuth Scopes on Every Run

**What people do:** Call get_credentials() without checking if token.json exists with correct scopes.

**Why it's wrong:** Causes unnecessary re-authorization; poor UX.

**Do this instead:** Check if token.json has required scopes; only re-authorize if scopes changed or token invalid; document scope changes in migration notes.

---

## Integration Strategy: Build Order

Based on dependencies between new features, recommended implementation order:

### Phase 1: Multi-Page Foundation
1. Refactor app.py to use st.navigation()
2. Move chat UI to pages/chat.py
3. Create components/tiles.py for tile layout
4. Build tile-based homepage in app.py entrypoint
5. Verify session state + st.cache_resource work across pages

**Why first:** Foundation for all other features; validates multi-page architecture works with existing QueryEngine/DB.

### Phase 2: Enhanced Task Management
1. Create pages/tasks.py with list view
2. Add notes field to SQLite todos table
3. Build task detail view (notes, priority, source)
4. Add update_todo and delete_todo tools to QueryEngine
5. Wire up tool calls in tasks.py (e.g., "Mark as done" button calls complete_todo tool)

**Why second:** Builds on Phase 1 multi-page structure; validates enhanced tool use before adding calendar complexity.

### Phase 3: Calendar Integration
1. Add Calendar API scope to auth/oauth.py
2. Create calendar/client.py (build_calendar_service, list_events)
3. Add calendar_events table to SQLite
4. Create calendar/sync.py and integrate with SyncDaemon
5. Add calendar tools to QueryEngine (list_events, create_event)
6. Add calendar widget to homepage tile or settings page

**Why third:** Most complex integration; requires OAuth re-auth; benefits from stable multi-page + tool foundation.

### Phase 4: Visual Polish
1. Create components/widgets.py for reusable elements (task cards, metric tiles)
2. Add custom CSS via st.markdown for theming
3. Add icons to navigation and tiles
4. Refine tile layouts based on user feedback
5. Add loading states and error handling UI

**Why last:** Cosmetic improvements; easiest to iterate on; doesn't block functionality.

---

## Open Questions & Research Flags

### Question 1: Programmatic Tool Calling for Calendar Workflows?

**Context:** Programmatic tool calling would enable workflows like "check my calendar for conflicts with all pending todos" without 10+ round-trips.

**Trade-off:** Adds complexity; requires code execution (not ZDR-eligible); may be overkill for v2.0.

**Recommendation:** Start with standard tool use; add programmatic calling in v2.1 if multi-step calendar workflows are common.

### Question 2: Calendar Event Embedding for RAG?

**Context:** Should calendar event descriptions/notes be embedded in ChromaDB for semantic search?

**Use case:** "What did we discuss in last week's standup?" could search calendar event notes.

**Recommendation:** Phase 3.5 (optional): Embed only events with substantial descriptions (>100 chars); filter out recurring/template events; tag with event_id for linking.

### Question 3: Autonomous Todo Creation from Calendar?

**Context:** More agentic = automatically creating todos from calendar events (e.g., "Prep for X meeting" 1 day before).

**Trade-off:** Users may not want auto-generated todos; requires guardrails.

**Recommendation:** Phase 4 feature: Add opt-in setting; use action_items extraction pattern on calendar event descriptions; tag as source='ai' + source_ref=event_id.

---

## Sources

### Official Documentation (HIGH Confidence)
- [Streamlit Multi-page Apps with st.navigation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation)
- [Streamlit st.navigation API Reference](https://docs.streamlit.io/develop/api-reference/navigation/st.navigation)
- [Streamlit Layouts and Containers](https://docs.streamlit.io/develop/api-reference/layout)
- [Streamlit Session State](https://docs.streamlit.io/develop/concepts/architecture/session-state)
- [Google Calendar API Python Quickstart](https://developers.google.com/workspace/calendar/api/quickstart/python)
- [Google Calendar API Events List](https://developers.google.com/workspace/calendar/api/v3/reference/events/list)
- [Anthropic Tool Use Overview](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview)
- [Anthropic Programmatic Tool Calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling)

### Research & Best Practices (MEDIUM Confidence)
- [Claude Code Auto Mode Architecture](https://www.anthropic.com/engineering/claude-code-auto-mode)
- [Anthropic Measuring Agent Autonomy](https://www.anthropic.com/research/measuring-agent-autonomy)
- [Anthropic Advanced Tool Use](https://www.anthropic.com/engineering/advanced-tool-use)

### Community Patterns (LOW-MEDIUM Confidence)
- [Streamlit Multi-page Session State Discussion](https://discuss.streamlit.io/t/help-with-session-state-multi-page-app/43471)
- [Streamlit Dashboard Layout Examples](https://dev.to/jamesbmour/streamlit-part-6-mastering-layouts-4hci)

---

*Architecture research for: Local Agent v2.0 Agentic UI Redesign*
*Researched: 2026-04-03*
*Confidence: HIGH (official docs for Streamlit/Google APIs/Anthropic tool use)*
