---
phase: 05-multi-page-foundation-tile-homepage
plan: 02
subsystem: ui/homepage
tags: [streamlit, tiles, homepage, responsive]
dependency_graph:
  requires: [Plan 05-01 (multi-page navigation)]
  provides: [tile homepage, quick actions row, homepage tests]
  affects: [pages/home.py, user landing experience]
tech_stack:
  - streamlit (columns, container, switch_page)
  - humanize (time formatting)
---

## What Was Built

Tile-based homepage with two-column layout (Chat and Tasks tiles side-by-side) plus a quick actions row below. The homepage serves as the user's landing page and navigation hub.

### Key Features
- **Chat tile**: Shows conversation count from session state, "Start chatting" navigation button
- **Tasks tile**: Shows top 5 pending tasks with priority emoji indicators (red/orange/white), "View all tasks" navigation button
- **Quick actions row**: Add Task button, last synced time (humanized), indexed chunks metric
- **Responsive layout**: Uses `st.columns(2)` which naturally stacks on narrow screens

### Bug Fixes During Verification
- **Circular import**: Extracted shared cached resources to `resources.py` — pages import from there instead of `app.py` to avoid re-executing `pg.run()`
- **Null sync_state**: Fixed `get_sync_state()` to return defaults when no row exists
- **switch_page paths**: Changed from file path strings to `st.Page` object references via session_state (required for callable-based pages)

## key-files

### created
- tests/test_home_page.py

### modified
- src/local_agent/pages/home.py
- src/local_agent/resources.py (new - shared cached resources)
- src/local_agent/app.py (simplified - delegates to resources.py)
- src/local_agent/pages/chat.py (imports from resources)
- src/local_agent/pages/tasks.py (imports from resources)
- src/local_agent/pages/settings.py (imports from resources)
- src/local_agent/storage/models.py (null safety fix)

## Self-Check: PASSED

- [x] Homepage renders two tiles side-by-side
- [x] Chat tile has conversation count and navigation
- [x] Tasks tile shows pending tasks with priority indicators
- [x] Quick actions row has Add Task, sync time, indexed chunks
- [x] Navigation via tile buttons works (st.switch_page)
- [x] No circular imports
- [x] All 14 tests pass (7 navigation + 7 homepage)
- [x] Visual verification approved by user

## Deviations

1. **Resources module**: Added `src/local_agent/resources.py` (not in original plan) to resolve circular imports between `app.py` and page modules
2. **switch_page approach**: Used `st.Page` object references via session_state instead of string paths (Streamlit requires this for callable-based pages)
3. **get_sync_state fix**: Added null safety to `storage/models.py` (not in plan scope but required for homepage to work)
