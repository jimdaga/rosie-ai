---
phase: 07-calendar-integration
plan: 01
subsystem: calendar-foundation
tags: [calendar-api, oauth-scope, schema-migration, testing]
dependencies:
  requires: []
  provides: [calendar-client, calendar-scope-detection, event-id-schema]
  affects: [oauth-flow, database-schema, task-model]
tech_stack:
  added: [google-calendar-api-v3]
  patterns: [oauth-scope-upgrade, schema-versioning, event-linking]
key_files:
  created:
    - src/local_agent/calendar/__init__.py
    - src/local_agent/calendar/client.py
    - tests/test_calendar_client.py
  modified:
    - src/local_agent/auth/oauth.py
    - src/local_agent/storage/database.py
    - src/local_agent/storage/models.py
    - tests/conftest.py
    - tests/test_storage.py
decisions:
  - title: OAuth scope upgrade without breaking existing users
    rationale: Added check_calendar_scope() to detect missing scope after token load, enabling graceful degradation
    alternatives: [Force re-auth on startup, Separate calendar token]
    chosen: Scope detection function
  - title: Schema v3 event_id as TEXT column
    rationale: Calendar event IDs are opaque strings from Google API, NULL allowed for tasks without events
    alternatives: [JSON event metadata, Separate linking table]
    chosen: Single TEXT column with NULL support
  - title: Helper functions for event time parsing
    rationale: Calendar API has two date formats (dateTime vs date for all-day), helpers abstract this complexity
    alternatives: [Parse inline everywhere, Pydantic models]
    chosen: Standalone helper functions (get_event_start, get_event_end, format_event_time)
metrics:
  duration_minutes: 2
  tasks_completed: 2
  tests_added: 13
  files_created: 2
  files_modified: 5
  completed_at: "2026-04-07T02:41:47Z"
---

# Phase 07 Plan 01: Calendar Foundation Summary

**One-liner:** Calendar API client with live event queries, OAuth scope upgrade with detection, and schema v3 migration for task-event linking.

## What Was Built

Created the foundational calendar infrastructure required by all subsequent Phase 07 plans:

1. **Calendar API Client** (`src/local_agent/calendar/client.py`):
   - `build_calendar_service()` - Build Calendar API v3 service
   - `fetch_today_events()` - Fetch remaining events for today (homepage tile)
   - `fetch_upcoming_events()` - Fetch 7-day lookahead (calendar page, linking dropdown)
   - `get_event_by_id()` - Fetch single event with 404 handling
   - `get_event_start()`, `get_event_end()` - Parse timed and all-day events
   - `get_event_duration_minutes()` - Calculate duration
   - `format_event_time()` - Display formatting ("2:00 PM" or "All day")

2. **OAuth Scope Upgrade** (`src/local_agent/auth/oauth.py`):
   - Added `calendar.readonly` to SCOPES list (3rd entry)
   - Added `CALENDAR_SCOPE` constant
   - Added `check_calendar_scope(credentials)` for scope detection
   - Existing tokens without calendar scope will be detected, enabling non-blocking re-auth prompts

3. **Schema Migration v2->v3** (`src/local_agent/storage/database.py`):
   - Added `event_id TEXT` column to todos table
   - Idempotent migration using PRAGMA user_version
   - NULL allowed for tasks without calendar links

4. **Model Updates** (`src/local_agent/storage/models.py`):
   - `create_todo()` accepts optional `event_id` parameter
   - `update_todo()` accepts optional `event_id` parameter
   - `clear_event_link(todo_id)` removes event link (sets NULL)

5. **Test Coverage** (13 new tests, all passing):
   - `test_calendar_client.py`: 8 tests for event parsing and time helpers
   - `test_storage.py`: 5 tests for event_id schema and CRUD operations
   - `conftest.py`: Added `sample_calendar_event` and `sample_allday_event` fixtures

## Deviations from Plan

None - plan executed exactly as written.

## Dependencies Satisfied

**Provides:**
- `calendar-client` - Live API queries for display and linking
- `calendar-scope-detection` - Graceful handling of missing scope
- `event-id-schema` - Database support for task-event links

**Enables:**
- Plan 02: Homepage calendar tile (uses `fetch_today_events`)
- Plan 03: Calendar page (uses `fetch_upcoming_events`)
- Plan 04: Task-event linking UI (uses `event_id` schema and `get_event_by_id`)

## Verification Results

**Automated tests:** 13/13 passing
- `pytest tests/test_calendar_client.py -x`: 8 passed
- `pytest tests/test_storage.py::test_schema_v3_adds_event_id_column -x`: 1 passed
- `pytest tests/test_storage.py::test_create_todo_with_event_id -x`: 1 passed
- `pytest tests/test_storage.py::test_update_todo_with_event_id -x`: 1 passed
- `pytest tests/test_storage.py::test_clear_event_link -x`: 1 passed
- `pytest tests/test_storage.py::test_clear_event_link_not_found -x`: 1 passed

**Import verification:**
- `from local_agent.calendar.client import ...` - OK
- `from local_agent.auth.oauth import check_calendar_scope` - OK
- `SCOPES[2]` contains `calendar.readonly` - OK

**Schema verification:**
- PRAGMA user_version = 3 ✓
- todos table has event_id column ✓
- Migration idempotent (runs without error) ✓

## Technical Notes

**All-day event handling:**
Calendar API uses two different date formats:
- Timed events: `start.dateTime = "2026-04-07T14:00:00-04:00"`
- All-day events: `start.date = "2026-04-07"`

Helper functions (`get_event_start`, `get_event_end`) check for `dateTime` first, fall back to `date`, and convert all-day events to midnight UTC for consistent datetime handling.

**OAuth scope detection pattern:**
The `check_calendar_scope()` function checks `credentials.scopes or []` to handle None case. This enables Plans 02-04 to detect missing scope and show re-auth prompts without breaking the app.

**Schema migration safety:**
Migration v2->v3 uses `ALTER TABLE ADD COLUMN` (safe for existing data) rather than recreating the table. Version check (`if current_version < 3`) ensures idempotency.

## Self-Check: PASSED

**Files created:**
- [x] src/local_agent/calendar/__init__.py exists
- [x] src/local_agent/calendar/client.py exists
- [x] tests/test_calendar_client.py exists

**Commits verified:**
- [x] f51a1a7 - Task 1: Calendar API client and OAuth scope upgrade
- [x] 1b767df - Task 2: Schema v3 migration for event_id and calendar tests

**Functionality verified:**
- [x] Calendar client functions importable
- [x] OAuth SCOPES includes calendar.readonly
- [x] check_calendar_scope() function exists
- [x] Schema v3 migration runs successfully
- [x] event_id column added to todos
- [x] create_todo, update_todo, clear_event_link accept/use event_id
- [x] All 13 tests pass

## Next Steps

**For Plan 02 (Homepage Calendar Tile):**
- Import `fetch_today_events` from `calendar.client`
- Use `check_calendar_scope` to detect missing scope
- Show re-auth banner if scope missing
- Display events in 2/3 width tile with time + title + duration

**For Plan 03 (Calendar Page):**
- Import `fetch_upcoming_events` for 7-day lookahead
- Render weekly grid view
- Link events to task creation flow

**For Plan 04 (Task-Event Linking):**
- Use `event_id` schema for storing links
- Display linked event details in task panel
- Provide dropdown of `fetch_upcoming_events` for manual linking
- Implement AI-suggested linking heuristic
