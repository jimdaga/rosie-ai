---
phase: 07-calendar-integration
plan: 02
subsystem: calendar-rag-chat-tools
tags: [calendar-sync, rag-embedding, chat-tools, incremental-sync]
dependencies:
  requires: [calendar-client, calendar-scope-detection, event-id-schema]
  provides: [calendar-rag-sync, calendar-chat-tools, syncToken-pattern]
  affects: [sync-daemon, query-engine, system-prompt]
tech_stack:
  added: []
  patterns: [syncToken-incremental-sync, 410-error-recovery, calendar-rag-embedding, calendar-tool-dispatch]
key_files:
  created:
    - src/local_agent/calendar/formatter.py
    - src/local_agent/calendar/sync.py
    - tests/test_calendar_formatter.py
    - tests/test_calendar_sync.py
  modified:
    - src/local_agent/query/engine.py
    - src/local_agent/query/prompts.py
    - src/local_agent/pages/chat.py
decisions:
  - title: syncToken incremental sync for RAG embedding
    rationale: Minimizes API calls by fetching only changed events since last sync, stores token in SQLite for persistence
    alternatives: [Full sync every cycle, updatedMin time-based sync]
    chosen: syncToken pattern with 410 error recovery
  - title: 410 Gone error triggers automatic full re-sync
    rationale: Sync tokens expire after weeks or ACL changes - recursive retry with full sync handles this gracefully
    alternatives: [Manual intervention, Error logging only]
    chosen: Automatic full re-sync on 410
  - title: Skipping cancelled events in RAG embedding
    rationale: Cancelled events have status='cancelled' and shouldn't appear in search results
    alternatives: [Include all events, Soft-delete pattern]
    chosen: Filter during sync before embedding
  - title: 4 calendar tools following existing tool pattern
    rationale: Consistent with search_knowledge and todo tools - JSON responses, tool_use dispatch in _execute_tool
    alternatives: [Separate calendar query engine, Direct API calls in UI]
    chosen: Tools integrated into existing QueryEngine
metrics:
  duration_minutes: 4
  tasks_completed: 2
  tests_added: 10
  files_created: 4
  files_modified: 3
  completed_at: "2026-04-07T02:48:42Z"
---

# Phase 07 Plan 02: Calendar RAG Sync and Chat Tools Summary

**One-liner:** Incremental calendar sync with syncToken for RAG embedding, plus 4 chat tools (query_calendar, link_task_to_event, daily_summary, meeting_prep) for natural language calendar interaction.

## What Was Built

Created the calendar RAG embedding pipeline and 4 new chat tools for calendar queries:

1. **Calendar RAG Sync** (`src/local_agent/calendar/sync.py`):
   - `sync_calendar_events()` - Incremental sync with syncToken pattern
   - `_fetch_events_incremental()` - Handles pagination and 410 error recovery
   - Stores syncToken in SQLite `calendar_sync` table for persistence
   - Skips cancelled events (status='cancelled')
   - Integrated into daemon sync cycle (runs after email/doc sync)

2. **Event Formatter** (`src/local_agent/calendar/formatter.py`):
   - `format_event_for_rag()` - Converts Calendar API event to (text, metadata) tuple
   - Text format: summary + description + attendees (for semantic search)
   - Metadata: source_type, event_id, summary, start_time, end_time, attendees, event_url, content_hash
   - SHA256 content_hash for deduplication

3. **Calendar Chat Tools** (`src/local_agent/query/engine.py`):
   - **query_calendar** - Live API events (7 days) + RAG semantic search
   - **link_task_to_event** - Links task to event by IDs (updates todos.event_id)
   - **daily_summary** - Today's events + pending tasks as morning briefing
   - **meeting_prep** - Event details + attendee emails from RAG + linked tasks
   - All tools return JSON responses following existing pattern

4. **System Prompt Updates** (`src/local_agent/query/prompts.py`):
   - Added 4 calendar tool descriptions to tool list
   - Added 4 new behavior rules (12-15):
     - Rule 12: Calendar queries use query_calendar
     - Rule 13: Daily briefing uses daily_summary
     - Rule 14: Meeting prep uses query_calendar then meeting_prep
     - Rule 15: Task linking uses query_calendar then link_task_to_event

5. **QueryEngine Updates**:
   - `__init__` accepts optional `calendar_service` parameter
   - 4 new elif branches in `_execute_tool()` for calendar tools
   - Calendar service None-checks with error messages

6. **Chat Page Integration** (`src/local_agent/pages/chat.py`):
   - Unpacks calendar_service from get_services()
   - Passes calendar_service to QueryEngine constructor

7. **Test Coverage** (10 new tests, all passing):
   - `test_calendar_formatter.py`: 5 tests for event formatting, content hashing, all-day events
   - `test_calendar_sync.py`: 5 tests for incremental sync, syncToken handling, 410 error recovery, cancelled event filtering

## Deviations from Plan

None - plan executed exactly as written.

## Dependencies Satisfied

**Requires:**
- `calendar-client` - fetch_upcoming_events, get_event_by_id (from Plan 01)
- `calendar-scope-detection` - check_calendar_scope (from Plan 01)
- `event-id-schema` - event_id column in todos (from Plan 01)

**Provides:**
- `calendar-rag-sync` - Events embedded into ChromaDB for semantic search
- `calendar-chat-tools` - 4 tools for calendar queries via chat
- `syncToken-pattern` - Incremental sync minimizes API calls

**Enables:**
- Natural language calendar queries: "What meetings do I have this week?"
- Daily briefings: "What's my day look like?"
- Meeting prep: "Prep me for my 2pm meeting"
- Task-event linking: "Link task 5 to my standup meeting"

## Verification Results

**Automated tests:** 10/10 passing
- `uv run pytest tests/test_calendar_formatter.py tests/test_calendar_sync.py -x -v` - all passed

**Import verification:**
- `from local_agent.query.engine import TOOLS` - 12 tools total (8 existing + 4 calendar)
- `from local_agent.query.prompts import SYSTEM_PROMPT` - contains calendar tool descriptions
- `from local_agent.calendar.sync import sync_calendar_events` - OK

**Tool verification:**
- query_calendar in TOOLS list ✓
- link_task_to_event in TOOLS list ✓
- daily_summary in TOOLS list ✓
- meeting_prep in TOOLS list ✓

## Technical Notes

**syncToken pattern:**
Google Calendar API provides `nextSyncToken` in the final page of `events().list()` response. Subsequent calls pass this token as `syncToken` parameter to fetch only changed/added/deleted events since last sync. On first run (no token), performs full sync with `singleEvents=true` to expand recurring events.

**410 Gone error handling:**
When sync token expires (after weeks or ACL changes), API returns HTTP 410. The pattern is to catch this, clear the stored token, and recursively retry with full sync. This is handled in `_fetch_events_incremental()` with automatic recovery.

**Calendar service None-checks:**
QueryEngine calendar tools check `self.calendar_service is None` and return error JSON if calendar not available. This enables graceful degradation when user hasn't re-authorized with calendar scope.

**RAG search for attendees in meeting_prep:**
The meeting_prep tool searches the vector store with query `f"from:{email_addr}"` to find recent emails from each attendee. This relies on email chunks having 'sender' metadata field. Results provide context for meeting preparation.

**Daemon integration:**
Calendar sync runs inside the existing daemon `do_sync()` function after email/doc sync. This ensures calendar events are indexed during regular sync cycles (every 600 seconds by default).

## Self-Check: PASSED

**Files created:**
- [x] src/local_agent/calendar/formatter.py exists
- [x] src/local_agent/calendar/sync.py exists
- [x] tests/test_calendar_formatter.py exists
- [x] tests/test_calendar_sync.py exists

**Commits verified:**
- [x] 4d120e9 - Task 1: Calendar RAG sync with syncToken and formatter
- [x] db51bc8 - Task 2: 4 calendar chat tools and system prompt updates

**Functionality verified:**
- [x] format_event_for_rag() returns (text, metadata) tuple
- [x] sync_calendar_events() stores syncToken in DB
- [x] _fetch_events_incremental() handles 410 error with full re-sync
- [x] Cancelled events filtered during sync
- [x] 4 calendar tools in TOOLS list
- [x] _execute_tool() has 4 new elif branches
- [x] SYSTEM_PROMPT contains calendar tool descriptions and behavior rules
- [x] QueryEngine accepts calendar_service parameter
- [x] chat.py passes calendar_service to QueryEngine
- [x] All 10 tests pass

## Next Steps

**For Plan 03 (Homepage Calendar Tile + Calendar Page):**
- Import fetch_today_events from calendar.client for homepage tile
- Create pages/calendar.py with weekly grid view
- Use fetch_upcoming_events for 7-day calendar display
- Update app.py navigation to include Calendar page

**For Plan 04 (Task-Event Linking UI - if separate plan exists):**
- Add "Link to event" dropdown in tasks.py detail panel
- Use fetch_upcoming_events for event selection
- Display linked event with clickable htmlLink
- Implement AI-suggested event matching heuristic (optional)

**Testing calendar tools end-to-end:**
- Start app: `uv run streamlit run src/app.py`
- In chat: "What meetings do I have this week?"
- In chat: "What's my day look like?"
- In chat: "Prep me for my next meeting"
- Verify tools execute and return calendar data
