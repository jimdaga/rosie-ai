# Phase 5: Multi-Page Foundation + Tile Homepage - Research

**Researched:** 2026-04-06
**Domain:** Streamlit multi-page apps with responsive tile layouts
**Confidence:** HIGH

## Summary

Phase 5 refactors the current single-page Streamlit app into a multi-page application using Streamlit's `st.navigation` and `st.Page` API (introduced in Streamlit 1.36, currently on 1.56). The homepage will feature a two-tile dashboard (Chat and Tasks) with responsive layout using `st.columns`, while maintaining session state persistence across page navigation. The current app already uses recommended patterns (`@st.cache_resource`, `st.session_state`) that work seamlessly with multi-page apps.

**Primary recommendation:** Use `st.navigation` with `st.Page` objects in the entrypoint file, organize pages as callable functions or separate Python files, leverage existing `@st.cache_resource` initialization for shared resources, and use `st.columns` with natural responsive collapse for tile layout.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Tile layout & content
- Homepage has two primary tiles: **Chat** and **Tasks**, arranged side-by-side
- Below tiles: a **quick actions row** with Add Task button, last synced indicator, and KB stats (indexed chunks count)
- **Chat tile** shows status summary (e.g., "5 conversations today") with a "Start chatting" button — clicking navigates to Chat page
- **Tasks tile** shows top 3-5 pending tasks with priority indicators — clicking navigates to Tasks page
- Tiles are **clickable** — they double as large navigation targets to their respective pages
- On narrow screens, tiles **stack vertically** (Chat on top, Tasks below) — use Streamlit's natural column collapse
- No Sync Now button on homepage — moved to Settings page

#### Navigation structure
- **Sidebar navigation** using Streamlit's native `st.navigation` / `st.Page` API
- Four pages: **Home** (tiles dashboard), **Chat**, **Tasks**, **Settings**
- Sidebar contains **nav links only** — no stats, no extra info. Clean and minimal.
- Same sidebar visible on all pages (consistent navigation)
- KB stats and last synced info moved to homepage quick actions row (not sidebar)

#### Chat page behavior
- Clicking Chat tile on homepage **navigates to the chat page** (no inline expand or modal)
- Chat page is full-width content area with the **same global sidebar** as all other pages
- **Stale data warning banner** appears on chat page only (not homepage, not tasks, not settings)
- Rosie mascot placement deferred to Phase 9 (UI redesign) — user leans toward bottom-right but wants design phase to decide

#### Settings page (Phase 5 scope)
- Contains **Sync Now** button (moved from sidebar)
- Contains **placeholder sections** for future settings (API config, sync interval, etc.)
- No KB stats display on settings page (stats are on homepage quick actions row)

#### Session state & transitions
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
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| UIDN-01 | Homepage uses tile-based layout with chat and tasks as primary tiles | st.columns with container height for tile layout pattern |
| UIDN-02 | Tile layout adapts responsively to window size | st.columns naturally stacks on narrow screens (automatic collapse) |
| UIDN-03 | App uses multi-page navigation (homepage, tasks page) | st.navigation + st.Page API for multi-page apps with sidebar navigation |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | 1.56.0 (current) | Web UI framework | Already in use; 1.36+ required for st.navigation API |
| pytest | 9.0.2 (current) | Test framework | Already in use; Streamlit's AppTest integrates with pytest |
| streamlit.testing.v1 | Built-in with Streamlit | Streamlit app testing | Official testing framework for headless app tests |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| N/A | N/A | No additional dependencies needed | All required functionality in Streamlit 1.56 |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| st.navigation | pages/ directory | pages/ directory is simpler but less flexible; st.navigation required for dynamic navigation and consistent sidebar across pages |
| st.columns for tiles | Custom CSS grid | Custom CSS would allow more control but adds complexity; st.columns is native and sufficient for 2-column tile layout |
| AppTest | Selenium/Playwright | Browser automation tools provide full e2e testing but are slower and heavier; AppTest is faster for unit/integration tests |

**Installation:**
```bash
# All dependencies already installed in current environment
uv pip list | grep -E 'streamlit|pytest'
```

**Version verification:**
```bash
# Current versions confirmed 2026-04-06
streamlit==1.56.0
pytest==9.0.2
pytest-cov==7.1.0
pytest-mock==3.15.1
```

## Architecture Patterns

### Recommended Project Structure

Based on st.navigation best practices and user's constraint to centralize resource initialization:

```
src/local_agent/
├── app.py                    # Entrypoint: st.navigation + shared resource init
├── pages/
│   ├── home.py              # Tile dashboard (callable function)
│   ├── chat.py              # Chat interface (callable function)
│   ├── tasks.py             # Tasks page (callable function)
│   └── settings.py          # Settings page (callable function)
├── assets/
│   └── rosie.webp           # Existing mascot image
└── [existing modules...]    # storage/, query/, sync/, etc.
```

**Key architectural decisions:**

1. **Entrypoint as router**: `app.py` becomes the multi-page entrypoint, initializes all shared resources with `@st.cache_resource`, defines pages with `st.Page()`, calls `st.navigation()`, and runs the selected page
2. **Pages as callables**: Using functions (not separate files) keeps code in one repository and makes importing shared resources simpler
3. **Shared resources**: All `@st.cache_resource` decorators stay in `app.py`; pages import the functions directly

### Pattern 1: Multi-Page App with st.navigation

**What:** Define pages using `st.Page()`, pass to `st.navigation()`, and run the returned page

**When to use:** For all multi-page Streamlit apps requiring consistent navigation and shared resources (exactly our use case)

**Example:**
```python
# Source: https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation
import streamlit as st

# Initialize shared resources with @st.cache_resource
@st.cache_resource
def get_vector_store():
    # ... initialization logic
    return vector_store

# Define page functions
def home_page():
    st.title("Home")
    # Tile layout using columns
    col1, col2 = st.columns(2)
    with col1:
        # Chat tile
        pass
    with col2:
        # Tasks tile
        pass

def chat_page():
    st.title("Chat")
    # Chat interface
    pass

def tasks_page():
    st.title("Tasks")
    # Tasks list
    pass

def settings_page():
    st.title("Settings")
    # Settings interface
    pass

# Define pages
pages = [
    st.Page(home_page, title="Home", icon="🏠", default=True),
    st.Page(chat_page, title="Chat", icon="💬"),
    st.Page(tasks_page, title="Tasks", icon="✅"),
    st.Page(settings_page, title="Settings", icon="⚙️"),
]

# Navigation (sidebar by default)
pg = st.navigation(pages, position="sidebar")
pg.run()
```

**Critical constraints:**
- `st.navigation()` can only be called once per app run
- Only the page returned by `st.navigation()` can call `.run()`
- Using `st.navigation` causes Streamlit to ignore any `pages/` directory

### Pattern 2: Responsive Tile Layout with st.columns

**What:** Use `st.columns()` for side-by-side tiles that automatically stack on narrow screens

**When to use:** For dashboard-style layouts with 2-4 major sections (our homepage tiles)

**Example:**
```python
# Source: https://docs.kanaries.net/topics/Streamlit/streamlit-columns
import streamlit as st

# Two-column layout for tiles
col1, col2 = st.columns(2)

with col1:
    # Chat tile (clickable container)
    tile = st.container(height=200, border=True)
    with tile:
        st.subheader("💬 Chat")
        st.write("5 conversations today")
        if st.button("Start chatting", key="chat_nav"):
            st.switch_page("pages/chat.py")

with col2:
    # Tasks tile (clickable container)
    tile = st.container(height=200, border=True)
    with tile:
        st.subheader("✅ Tasks")
        # Show top 3-5 pending tasks
        if st.button("View all tasks", key="tasks_nav"):
            st.switch_page("pages/tasks.py")

# Quick actions row (full width below tiles)
st.write("---")
cols = st.columns([2, 1, 1])
with cols[0]:
    if st.button("➕ Add Task"):
        # Handle add task
        pass
with cols[1]:
    st.caption(f"Last synced: {humanize.naturaltime(last_sync)}")
with cols[2]:
    st.metric("Indexed Chunks", chunk_count)
```

**Responsive behavior:**
- Streamlit's `st.columns()` automatically stacks columns vertically on narrow screens (no configuration needed)
- No explicit breakpoints or media queries available
- Community confirms this is native behavior: columns collapse to single column on mobile

### Pattern 3: Session State Persistence Across Pages

**What:** `st.session_state` automatically persists across pages in a multi-page app

**When to use:** For maintaining user data (chat history, selections) during page navigation

**Example:**
```python
# Source: https://docs.streamlit.io/develop/concepts/architecture/session-state
# In any page:
import streamlit as st

# Initialize in entrypoint or first access
if "messages" not in st.session_state:
    st.session_state.messages = []

# Use in chat page
st.session_state.messages.append({"role": "user", "content": prompt})

# Access in home page (persisted)
message_count = len(st.session_state.messages)
```

**Important notes:**
- Session state persists across page navigation within a session
- Session state is NOT persisted across browser refreshes or server restarts
- Each user session has isolated state (thread-safe)
- Direct URL navigation resets session state (security consideration)

### Pattern 4: Shared Resources with @st.cache_resource

**What:** Initialize global resources once in entrypoint, share across all pages

**When to use:** For database connections, ML models, vector stores, daemon threads (our exact use case)

**Example:**
```python
# Source: https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource
# In app.py (entrypoint)
import streamlit as st

@st.cache_resource
def get_vector_store():
    """Initialize VectorStore as cached resource."""
    return VectorStore(persist_path=chroma_path)

@st.cache_resource
def get_services():
    """Initialize DB connection, Gmail/Docs services."""
    conn = get_db_connection(db_path)
    init_schema(conn)
    gmail_service = build_gmail_service(creds)
    docs_service = build_docs_service(creds)
    return conn, gmail_service, docs_service

# Initialize once
vector_store = get_vector_store()
conn, gmail_service, docs_service = get_services()

# Pages can access these directly (they're module-level globals)
def chat_page():
    # Use vector_store, conn directly
    engine = QueryEngine(vector_store=vector_store, conn=conn)
    # ...
```

**Critical for multi-page apps:**
- Resources are shared across all pages and all user sessions
- Must be thread-safe (SQLite in WAL mode, ChromaDB are both thread-safe)
- Initialize in entrypoint before `st.navigation()`
- Pages access via import or direct reference

### Anti-Patterns to Avoid

- **Don't re-initialize resources in each page:** Resources initialized with `@st.cache_resource` in the entrypoint should be accessed, not re-initialized, in page functions (causes duplicate connections, daemons)
- **Don't nest columns more than once:** Streamlit documentation explicitly warns against deep column nesting due to layout complexity on different screen sizes
- **Don't mix navigation methods:** Using `st.navigation` disables the `pages/` directory approach; commit to one method
- **Don't rely on scroll position or widget state between pages:** Only session state persists; widget states (scroll position, expanded expanders) reset on navigation

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Multi-page routing | Custom URL routing with query params | `st.navigation` + `st.Page` | Built-in API handles navigation, URL paths, browser history, and page execution; custom routing misses edge cases (direct URL access, browser back button, session state reset) |
| Responsive layout | CSS media queries with custom breakpoints | `st.columns()` natural collapse | Streamlit handles responsive behavior automatically; custom CSS adds complexity and may break with Streamlit updates |
| Tile click navigation | JavaScript onclick with URL manipulation | `st.button` + `st.switch_page` inside container | Streamlit's native navigation maintains session state and works with the routing system; JavaScript bypasses state management |
| Session persistence across refreshes | Browser localStorage, cookies | Accept Streamlit's session-only state | True cross-session persistence requires backend storage (database); localStorage creates security issues and sync complexity |
| App testing with page navigation | Selenium/Playwright for full e2e | `AppTest` for unit/integration, manual session state setup | AppTest is faster, lighter, and sufficient for testing individual pages; full e2e is overkill for most UI logic tests |

**Key insight:** Streamlit provides complete multi-page app primitives (navigation, routing, state, responsive layout) as of 1.36+. Custom solutions add complexity without meaningful benefit and risk breaking with framework updates.

## Common Pitfalls

### Pitfall 1: Session State Resets on Direct URL Navigation
**What goes wrong:** User manually types a URL or shares a link; session state is cleared, causing page to break or redirect unexpectedly

**Why it happens:** Streamlit resets `st.session_state` when a user navigates by URL (not through UI navigation), as a security measure to prevent unauthorized access to protected pages

**How to avoid:**
- Initialize all required session state keys at the top of each page with default values
- Don't assume data from another page exists; check and provide defaults
- For restricted pages, add explicit checks at page entry (even though URL navigation clears state)

**Warning signs:**
- KeyError when accessing session state in tests
- Page shows empty state after sharing a direct link
- Unexpected redirects when refreshing a specific page

**Example:**
```python
# WRONG: Assumes messages exists from another page
def chat_page():
    st.write(st.session_state.messages)  # KeyError if accessed via URL

# RIGHT: Initialize with defaults
def chat_page():
    if "messages" not in st.session_state:
        st.session_state.messages = []
    st.write(st.session_state.messages)
```

### Pitfall 2: Multiple st.navigation() Calls
**What goes wrong:** App crashes with error "st.navigation can only be called once per app run"

**Why it happens:** Developer attempts to call `st.navigation()` in multiple places (entrypoint and pages, or conditionally)

**How to avoid:**
- Call `st.navigation()` exactly once in entrypoint file
- Use dynamic page lists if you need conditional navigation (pass different lists to single `st.navigation()` call)
- Never call `st.navigation()` inside page functions

**Warning signs:**
- Temptation to have "different navigation" on different pages
- Conditional navigation logic that calls `st.navigation()` multiple times

**Example:**
```python
# WRONG: Multiple calls
if user_authenticated:
    pg = st.navigation([home, chat, tasks, settings])
else:
    pg = st.navigation([login])
pg.run()  # This is fine

pg = st.navigation([home, chat])  # ERROR: Second call

# RIGHT: Dynamic page list
pages = [home]
if user_authenticated:
    pages.extend([chat, tasks, settings])
pg = st.navigation(pages)
pg.run()
```

### Pitfall 3: pages/ Directory Ignored After Using st.navigation
**What goes wrong:** Developer creates `pages/` directory expecting auto-discovery, but pages don't appear because `st.navigation()` is called somewhere in the app

**Why it happens:** Streamlit switches to st.navigation mode globally once it's called in any session, disabling the `pages/` directory across all sessions until app restart

**How to avoid:**
- Choose one approach: either `pages/` directory OR `st.navigation`, not both
- If using `st.navigation`, don't create a `pages/` directory (avoids confusion)
- Document in codebase which approach is used

**Warning signs:**
- New page files in `pages/` directory don't appear in navigation
- Existing `pages/` directory stops working after adding `st.navigation()`
- Need to restart app to see `pages/` directory again

### Pitfall 4: Re-initializing Cached Resources in Pages
**What goes wrong:** Pages call `get_vector_store()` or similar `@st.cache_resource` functions repeatedly, expecting to get a fresh resource, but get the same cached instance

**Why it happens:** `@st.cache_resource` returns a singleton across all pages and sessions; developer expects per-page initialization

**How to avoid:**
- Initialize all shared resources in entrypoint before `st.navigation()`
- Pass resources as module-level variables or import the cached function in pages
- Understand that `@st.cache_resource` is global, not per-page

**Warning signs:**
- Confusion about why changes to resource initialization don't take effect
- Multiple pages importing and calling the same `@st.cache_resource` function
- Expecting fresh DB connection per page (not how it works)

**Example:**
```python
# ACCEPTABLE: Pages import and call cached function
# In app.py
@st.cache_resource
def get_db():
    return get_db_connection(db_path)

# In pages/chat.py
from app import get_db
conn = get_db()  # Gets same cached instance

# PREFERRED: Initialize once in entrypoint, access directly
# In app.py
conn = get_db()

def chat_page():
    # Access conn from outer scope
    engine = QueryEngine(conn=conn)
```

### Pitfall 5: Expecting st.columns to Support Complex Responsive Behavior
**What goes wrong:** Developer tries to configure breakpoints or different column counts for mobile vs desktop, but `st.columns()` doesn't support this

**Why it happens:** Streamlit's responsive behavior is automatic and limited; columns stack on narrow screens but there's no API for custom breakpoints

**How to avoid:**
- Design layouts that work with natural column collapse (stack vertically on mobile)
- Don't try to change column counts based on screen size (not supported)
- Avoid complex grid layouts; keep to 2-3 columns maximum
- Accept that responsive behavior is "stack or don't stack" (no middle ground)

**Warning signs:**
- Attempting to detect screen width with JavaScript
- Trying to conditionally change column count based on device
- Expecting CSS media query control over Streamlit columns

### Pitfall 6: Testing Multi-Page Navigation with AppTest
**What goes wrong:** Developer tries to test navigation flow (page A → page B) in a single test, but `AppTest` can only test one page at a time

**Why it happens:** `AppTest` is designed for testing individual pages in isolation, not navigation flows

**How to avoid:**
- Test each page independently with `AppTest.from_file()` or `AppTest.from_function()`
- Manually set session state to simulate data from previous pages
- Acceptance test multi-page flows manually or with browser automation (if critical)
- Focus unit tests on individual page logic, not navigation

**Warning signs:**
- Trying to call `st.switch_page()` in AppTest and expecting navigation
- Attempting to test "user clicks tile, lands on chat page" flow
- Frustrated that AppTest doesn't support `.navigate()` method

**Example:**
```python
# WRONG: Can't test navigation flow
def test_navigation_flow():
    at = AppTest.from_function(home_page).run()
    at.button("chat_nav").click().run()
    # Doesn't actually navigate to chat page
    assert "Chat" in at.title  # FAILS

# RIGHT: Test pages independently with session state
def test_chat_page_with_messages():
    at = AppTest.from_function(chat_page)
    at.session_state["messages"] = [{"role": "user", "content": "Hi"}]
    at.run()
    assert len(at.chat_message) == 1
```

## Code Examples

Verified patterns from official sources:

### Example 1: Multi-Page App Entrypoint
```python
# Source: https://docs.streamlit.io/develop/api-reference/navigation/st.navigation
# app.py - Entrypoint file
import streamlit as st
from pathlib import Path

# Page config must be first
st.set_page_config(
    page_title="Rosie",
    page_icon=str(Path(__file__).parent / "assets" / "rosie.webp"),
    layout="centered",
    initial_sidebar_state="expanded"
)

# Initialize shared resources with @st.cache_resource
@st.cache_resource
def get_vector_store():
    # ... initialization
    return vector_store

@st.cache_resource
def get_services():
    # ... initialization
    return conn, gmail_service, docs_service

# Initialize once
vector_store = get_vector_store()
conn, gmail_service, docs_service = get_services()

# Define page functions (or import from pages module)
def home_page():
    st.title("Rosie")
    # Tile layout
    col1, col2 = st.columns(2)
    # ... tiles

def chat_page():
    st.title("Chat")
    # ... chat interface

def tasks_page():
    st.title("Tasks")
    # ... tasks list

def settings_page():
    st.title("Settings")
    # ... settings

# Define pages
pages = [
    st.Page(home_page, title="Home", icon="🏠", default=True),
    st.Page(chat_page, title="Chat", icon="💬"),
    st.Page(tasks_page, title="Tasks", icon="✅"),
    st.Page(settings_page, title="Settings", icon="⚙️"),
]

# Navigation
pg = st.navigation(pages, position="sidebar")
pg.run()
```

### Example 2: Homepage Tile Layout
```python
# Source: https://docs.kanaries.net/topics/Streamlit/streamlit-columns
# Inside home_page() function
import streamlit as st
import humanize
from datetime import datetime

# Two-tile layout
col1, col2 = st.columns(2, gap="medium")

with col1:
    # Chat tile - clickable container
    with st.container(height=200, border=True):
        st.subheader("💬 Chat")
        message_count = len(st.session_state.get("messages", []))
        st.write(f"{message_count} conversations today")
        if st.button("Start chatting", key="nav_chat", use_container_width=True):
            st.switch_page(chat_page)

with col2:
    # Tasks tile - clickable container
    with st.container(height=200, border=True):
        st.subheader("✅ Tasks")
        # Show top 3-5 pending tasks
        from local_agent.storage.models import list_todos, get_todo_counts
        pending = list_todos(conn, status="pending")[:5]
        for todo in pending:
            priority_icon = {"high": "🔴", "medium": "🟠", "low": "⚪"}
            st.caption(f"{priority_icon.get(todo['priority'], '⚪')} {todo['title']}")
        if st.button("View all tasks", key="nav_tasks", use_container_width=True):
            st.switch_page(tasks_page)

# Quick actions row below tiles
st.divider()
action_cols = st.columns([2, 1, 1])

with action_cols[0]:
    if st.button("➕ Add Task", key="quick_add"):
        # Show form or modal
        pass

with action_cols[1]:
    sync_state = get_sync_state(conn)
    if sync_state['last_synced_at']:
        last_sync = datetime.fromtimestamp(sync_state['last_synced_at'])
        st.caption(f"Last synced: {humanize.naturaltime(last_sync)}")
    else:
        st.caption("Last synced: Never")

with action_cols[2]:
    chunk_count = vector_store.count()
    st.metric("Indexed Chunks", chunk_count, label_visibility="collapsed")
```

### Example 3: Testing a Page with AppTest
```python
# Source: https://docs.streamlit.io/develop/concepts/app-testing/get-started
# tests/test_home_page.py
from streamlit.testing.v1 import AppTest
import pytest

def test_home_page_shows_tiles():
    """Home page renders chat and tasks tiles."""
    at = AppTest.from_function(home_page)
    # Set up session state
    at.session_state["messages"] = []
    at.run()
    
    # Check tiles are rendered
    assert "Chat" in at.subheader[0].value
    assert "Tasks" in at.subheader[1].value
    
def test_home_page_chat_navigation():
    """Clicking chat tile button triggers navigation."""
    at = AppTest.from_function(home_page)
    at.session_state["messages"] = [{"role": "user", "content": "Hello"}]
    at.run()
    
    # Check message count displayed
    assert "1 conversations today" in str(at.markdown.values)
    
    # Verify navigation button exists
    assert at.button(key="nav_chat").label == "Start chatting"

def test_home_page_tasks_tile_shows_pending():
    """Tasks tile shows top 5 pending tasks."""
    # Mock database would be set up in conftest.py
    at = AppTest.from_function(home_page)
    at.run()
    
    # Verify tasks shown (implementation depends on mocking)
    captions = [c.value for c in at.caption]
    assert len([c for c in captions if "🔴" in c or "🟠" in c or "⚪" in c]) <= 5
```

### Example 4: Session State Initialization Pattern
```python
# Source: https://docs.streamlit.io/develop/concepts/architecture/session-state
# At top of any page that uses session state

# Initialize messages for chat
if "messages" not in st.session_state:
    st.session_state.messages = []

# Use safely
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| pages/ directory (auto-discovery) | st.navigation + st.Page | Streamlit 1.36 (2024) | More control over navigation UI, dynamic pages, consistent sidebar; recommended for new apps |
| st.experimental_singleton | @st.cache_resource | Streamlit 1.18 (2023) | Stable caching API; experimental prefix removed |
| Manual responsive CSS | st.columns natural collapse | Always supported | No change; native behavior preferred over custom CSS |
| Selenium for app testing | streamlit.testing.v1.AppTest | Streamlit 1.28 (2023) | Faster headless testing; browser automation still valid for e2e |

**Deprecated/outdated:**
- **pages/ directory as only option**: Still works but st.navigation is more flexible; user locked into st.navigation per CONTEXT.md
- **st.experimental_singleton**: Replaced by `@st.cache_resource` (still works but deprecated)
- **Per-page `st.set_page_config()`**: When using st.navigation, set config in entrypoint once; per-page config only applies with pages/ directory approach

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | none — see Wave 0 |
| Quick run command | `pytest tests/test_home_page.py -x` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| UIDN-01 | Homepage shows two tiles (Chat, Tasks) | unit | `pytest tests/test_home_page.py::test_homepage_tiles_rendered -x` | ❌ Wave 0 |
| UIDN-01 | Tiles show correct content (chat status, task list) | unit | `pytest tests/test_home_page.py::test_tiles_content -x` | ❌ Wave 0 |
| UIDN-02 | Tiles use st.columns for responsive layout | unit | `pytest tests/test_home_page.py::test_tiles_use_columns -x` | ❌ Wave 0 |
| UIDN-02 | Columns defined with 2-column spec | unit | `pytest tests/test_home_page.py::test_column_count -x` | ❌ Wave 0 |
| UIDN-03 | st.navigation called with 4 pages (Home, Chat, Tasks, Settings) | unit | `pytest tests/test_navigation.py::test_navigation_pages -x` | ❌ Wave 0 |
| UIDN-03 | Each page renders without error | integration | `pytest tests/test_navigation.py::test_all_pages_render -x` | ❌ Wave 0 |
| UIDN-03 | Session state persists across page loads | unit | `pytest tests/test_session_state.py::test_messages_persist -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_home_page.py -x` (quick smoke test for tile layout)
- **Per wave merge:** `pytest tests/ -v --cov=src/local_agent` (full suite with coverage)
- **Phase gate:** Full suite green + manual UI check (verify responsive behavior on narrow screen) before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_home_page.py` — covers UIDN-01, UIDN-02 (tile layout and content)
- [ ] `tests/test_navigation.py` — covers UIDN-03 (multi-page navigation setup)
- [ ] `tests/test_session_state.py` — covers UIDN-03 (session state persistence)
- [ ] `tests/conftest.py` updates — add fixtures for AppTest with mocked DB/vector store if not already present

**Note on responsive testing:** Streamlit's column collapse behavior is automatic and not easily testable with AppTest (no screen width simulation). Manual verification required for UIDN-02 responsive behavior on narrow screens.

## Open Questions

1. **How to make tiles themselves clickable (not just buttons inside)?**
   - What we know: `st.container()` doesn't support click handlers; buttons inside containers work
   - What's unclear: Whether we should wrap entire tile in a button (affects styling) or keep button at bottom
   - Recommendation: Keep button at bottom of tile (current best practice); entire-tile click would require custom JavaScript (anti-pattern per "Don't Hand-Roll")

2. **Should page functions be in separate files or all in app.py?**
   - What we know: `st.Page()` accepts both file paths and callables
   - What's unclear: User's preference (marked as "Claude's Discretion" in CONTEXT.md)
   - Recommendation: Start with functions in app.py (simpler, easier to share resources), refactor to separate files if app.py gets too large (>500 lines)

3. **How to show task count in Tasks tile without duplicating query logic?**
   - What we know: `list_todos()` and `get_todo_counts()` already exist in storage.models
   - What's unclear: Whether to show count or actual task preview in tile
   - Recommendation: Show top 3-5 task titles (user specified "top 3-5 pending tasks with priority indicators" in CONTEXT.md), not just count

## Sources

### Primary (HIGH confidence)
- [Streamlit Multi-page Apps with st.Page and st.navigation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) - Complete API guide
- [st.navigation API Reference](https://docs.streamlit.io/develop/api-reference/navigation/st.navigation) - Function signature, parameters, examples
- [st.Page API Reference](https://docs.streamlit.io/develop/api-reference/navigation/st.page) - Page definition details
- [st.columns API Reference](https://docs.streamlit.io/develop/api-reference/layout/st.columns) - Column layout documentation
- [Streamlit Session State](https://docs.streamlit.io/develop/concepts/architecture/session-state) - Session state persistence
- [st.cache_resource API Reference](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource) - Resource caching
- [Streamlit App Testing Guide](https://docs.streamlit.io/develop/concepts/app-testing/get-started) - AppTest tutorial
- [Testing Multi-page Apps](https://docs.streamlit.io/develop/concepts/app-testing/beyond-the-basics) - Multi-page testing patterns

### Secondary (MEDIUM confidence)
- [St.Columns Responsive Behavior Discussion](https://discuss.streamlit.io/t/st-columns-responsive-behavior/87279) - Community confirmation of automatic column collapse
- [Grid Layout Pattern with st.columns](https://docs.kanaries.net/topics/Streamlit/streamlit-columns) - Tile dashboard examples
- [Multi-page App Common Mistakes](https://docs.streamlit.io/develop/concepts/multipage-apps) - Pitfalls documentation
- [st.cache_resource Multi-page Usage](https://discuss.streamlit.io/t/use-cache-resource-to-cache-database-across-multiple-pages/50654) - Community pattern verification

### Tertiary (LOW confidence)
- None — all findings verified with official docs or multiple credible sources

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - Streamlit 1.56 confirmed installed, st.navigation API stable since 1.36, pytest confirmed installed
- Architecture: HIGH - Official docs provide complete patterns, existing app already uses recommended patterns (@st.cache_resource, st.session_state)
- Pitfalls: HIGH - Documented in official Streamlit docs and verified with community discussions
- Responsive behavior: MEDIUM - Natural collapse is confirmed but no explicit breakpoint documentation; manual testing required
- Testing multi-page nav: MEDIUM - AppTest limitation (one page per test) documented but workaround (manual session state) is clear

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (30 days — Streamlit is stable, multi-page API is mature)
