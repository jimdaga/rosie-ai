---
phase: 05-multi-page-foundation-tile-homepage
plan: 01
subsystem: ui/navigation
tags: [streamlit, multi-page, navigation, refactor]
dependency_graph:
  requires: [Phase 04 (sync daemon, stale banner logic)]
  provides: [multi-page foundation, page modules, navigation tests]
  affects: [app.py entrypoint, all future UI pages]
tech_stack:
  added: [st.navigation API, st.Page API, Material icons in navigation]
  patterns: [multi-page app with st.navigation, shared resources via module globals, session state per-page initialization]
key_files:
  created:
    - src/local_agent/pages/__init__.py
    - src/local_agent/pages/home.py
    - src/local_agent/pages/chat.py
    - src/local_agent/pages/tasks.py
    - src/local_agent/pages/settings.py
    - tests/test_navigation.py
  modified:
    - src/local_agent/app.py
    - tests/conftest.py
decisions:
  - title: "Use st.navigation with Material icons"
    rationale: "Streamlit 1.56 supports Material icons (`:material/home:` syntax) for cleaner, more consistent sidebar navigation than emoji"
    alternatives: ["emoji icons (previous approach)", "custom icon images"]
    tradeoffs: "Material icons render more consistently across platforms but require Streamlit 1.36+"
  - title: "Shared resources as module-level globals"
    rationale: "Pages import shared resources (conn, vector_store, daemon) from app module using `from local_agent.app import conn`. Follows Pattern 4 from RESEARCH.md, avoids re-initialization."
    alternatives: ["Pass resources as function parameters", "Re-call @st.cache_resource in each page"]
    tradeoffs: "Module globals are simpler but less explicit than parameter passing. Safe because @st.cache_resource ensures singleton behavior."
  - title: "Session state initialized per-page"
    rationale: "Each page initializes its own session state keys with defaults (e.g., chat_page initializes messages). Follows Pitfall 1 mitigation from RESEARCH.md."
    alternatives: ["Initialize all session state in app.py entrypoint"]
    tradeoffs: "Per-page initialization is more robust against direct URL navigation but requires boilerplate in each page."
metrics:
  duration: 193s
  tasks: 2
  commits: 2
  files_created: 7
  files_modified: 2
  tests_added: 7
  completed_at: "2026-04-06T17:32:02Z"
---

# Phase 05 Plan 01: Multi-Page Navigation Foundation Summary

**One-liner:** Refactored single-page Streamlit app into multi-page architecture using st.navigation API with sidebar navigation, moving chat/tasks/settings to dedicated page modules while maintaining shared resource initialization.

## What Was Built

### 1. Multi-Page Entrypoint (app.py)
- Rewrote `src/local_agent/app.py` as multi-page entrypoint using `st.navigation()` and `st.Page()` API
- Kept all three `@st.cache_resource` functions (`get_vector_store`, `get_services`, `get_sync_daemon`) for singleton resource initialization
- Initialized shared resources at module level (vector_store, conn, gmail_service, docs_service, daemon)
- Defined 4 pages with Material icons: Home (default), Chat, Tasks, Settings
- Removed all UI rendering code from entrypoint (sidebar content, chat interface, task list, stale banner)
- Sidebar now contains only navigation links (managed by `st.navigation`)

### 2. Page Modules
Created `src/local_agent/pages/` package with four page modules:

**home.py** — Homepage placeholder (tiles added in Plan 02)
- Simple welcome message
- Title: "Rosie"
- Content: "Welcome to Rosie" (placeholder text)

**chat.py** — Chat interface with assistant
- Moved chat logic from app.py
- Initialize `st.session_state.messages` with default empty list
- Stale data warning banner (chat page only) with "Go to Settings to sync" text
- Empty knowledge base guard
- Full chat history display
- Chat input and response streaming
- Auto-rerun on todo count change (AI action items)

**tasks.py** — Full task management page
- Title shows pending count (e.g., "5 pending")
- Quick add form at top with "Add Task" button
- Full task list (all todos, not just top 5 like old sidebar)
- Checkboxes to mark tasks done
- Delete buttons (trash icon)
- Priority indicators (color-coded)
- AI source icon (robot emoji for AI-generated tasks)

**settings.py** — Settings page with Sync Now button
- "Data Sync" section with "Sync Now" button (moved from sidebar)
- Sync progress spinner
- Success message with chunk counts
- Error handling
- Placeholder "Configuration" section for future settings

### 3. Test Infrastructure
**tests/test_navigation.py** — 7 tests covering UIDN-03 requirements:
1. `test_navigation_pages` — Verifies app.py defines 4 pages with correct titles, calls st.navigation, and sets Home as default
2. `test_all_page_functions_importable` — All page functions can be imported without error
3. `test_sidebar_is_nav_only` — app.py does not contain `st.sidebar` (navigation managed by st.navigation)
4. `test_session_state_messages_persist` — chat_page initializes messages in session_state
5. `test_chat_page_has_stale_banner` — Chat page shows stale warning with "Go to Settings" text
6. `test_settings_page_has_sync` — Settings page has "Sync Now" button
7. `test_no_ui_in_entrypoint` — app.py has no direct UI rendering (st.chat_input, st.chat_message)

**tests/conftest.py** — Added `mock_app_resources` fixture:
- Mocks shared resources (conn, vector_store, daemon, gmail_service, docs_service) that pages import from app module
- Uses monkeypatch to inject mocks into `local_agent.app` module
- Enables testing page functions in isolation

## Deviations from Plan

None — plan executed exactly as written.

## Verification

**Automated tests:**
- ✅ All 7 navigation tests pass (`pytest tests/test_navigation.py -x -v`)
- ✅ All page modules importable (`uv run python -c "from local_agent.pages.home import home_page; ..."`)
- ✅ Existing test suite passes (except 1 pre-existing failure in test_indexing_orchestrator.py unrelated to this plan)

**Acceptance criteria met:**
- ✅ app.py contains `st.navigation(` and `pg.run()`
- ✅ app.py contains `st.Page(home_page`, `st.Page(chat_page`, `st.Page(tasks_page`, `st.Page(settings_page`
- ✅ app.py contains 3 `@st.cache_resource` functions
- ✅ app.py does NOT contain `st.chat_input` (moved to chat.py)
- ✅ app.py does NOT contain `st.sidebar` (managed by st.navigation)
- ✅ pages/__init__.py exists
- ✅ All 4 page modules exist with correct function names and content
- ✅ Chat page stale banner says "Go to Settings to sync"

## Technical Decisions

### Material Icons for Navigation
Used Material icons (`:material/home:`, `:material/chat:`, etc.) instead of emoji for sidebar navigation. Material icons render more consistently across platforms and look more professional. Requires Streamlit 1.36+ (current version is 1.56).

### Shared Resources via Module Globals
Pages import shared resources from app module using `from local_agent.app import conn, vector_store, daemon`. This follows Pattern 4 from RESEARCH.md and avoids re-initialization. Resources are singletons managed by `@st.cache_resource` in app.py.

### Session State Per-Page Initialization
Each page initializes its own session state keys with defaults (e.g., `if "messages" not in st.session_state: st.session_state.messages = []`). This follows Pitfall 1 mitigation from RESEARCH.md and ensures pages work correctly even with direct URL navigation.

## Implementation Notes

- Stale banner text updated from "Click Sync Now in the sidebar" to "Go to Settings to sync" (Sync Now moved to Settings page)
- Chat history persists across page navigation within a session (st.session_state.messages)
- Sidebar is now fully managed by st.navigation (no custom sidebar content)
- Homepage is a simple placeholder — tiles and quick actions row will be added in Plan 02

## Next Steps (Plan 02)

Plan 02 will build the tile dashboard on the homepage:
- Two primary tiles (Chat and Tasks) arranged side-by-side using st.columns
- Chat tile shows conversation count and "Start chatting" button
- Tasks tile shows top 3-5 pending tasks with priority indicators
- Quick actions row below tiles (Add Task button, last synced indicator, KB stats)
- Tiles are clickable (navigate to respective pages)
- Responsive layout (tiles stack vertically on narrow screens)

## Self-Check

### Created files exist:
```bash
[ -f "src/local_agent/pages/__init__.py" ] && echo "FOUND: src/local_agent/pages/__init__.py"
[ -f "src/local_agent/pages/home.py" ] && echo "FOUND: src/local_agent/pages/home.py"
[ -f "src/local_agent/pages/chat.py" ] && echo "FOUND: src/local_agent/pages/chat.py"
[ -f "src/local_agent/pages/tasks.py" ] && echo "FOUND: src/local_agent/pages/tasks.py"
[ -f "src/local_agent/pages/settings.py" ] && echo "FOUND: src/local_agent/pages/settings.py"
[ -f "tests/test_navigation.py" ] && echo "FOUND: tests/test_navigation.py"
```

### Commits exist:
```bash
git log --oneline --all | grep -q "7adc8fd" && echo "FOUND: 7adc8fd"
git log --oneline --all | grep -q "5d7cb52" && echo "FOUND: 5d7cb52"
```

**Self-check result:**

✅ All created files exist:
- FOUND: src/local_agent/pages/__init__.py
- FOUND: src/local_agent/pages/home.py
- FOUND: src/local_agent/pages/chat.py
- FOUND: src/local_agent/pages/tasks.py
- FOUND: src/local_agent/pages/settings.py
- FOUND: tests/test_navigation.py

✅ All commits exist:
- FOUND: 7adc8fd (Task 1: refactor app into multi-page navigation)
- FOUND: 5d7cb52 (Task 2: add navigation and session state tests)

## Self-Check: PASSED
