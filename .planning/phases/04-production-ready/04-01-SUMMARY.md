---
phase: 04-production-ready
plan: 01
subsystem: sync-daemon
tags: [background-sync, threading, exponential-backoff, daemon, cli]
dependency_graph:
  requires: [gmail-sync, indexing-pipeline, query-engine]
  provides: [continuous-sync, background-daemon]
  affects: [cli]
tech_stack:
  added: [humanize]
  patterns: [threading, exponential-backoff, graceful-shutdown]
key_files:
  created:
    - src/local_agent/sync/__init__.py
    - src/local_agent/sync/daemon.py
    - tests/test_sync_daemon.py
  modified:
    - pyproject.toml
    - src/local_agent/cli.py
    - tests/conftest.py
decisions:
  - "Non-daemon thread (daemon=False) for graceful shutdown on REPL exit"
  - "Exponential backoff: 30s -> 60s -> 120s -> 240s -> 300s cap"
  - "RefreshError stops daemon permanently (auth gate), transient errors retry"
  - "threading.Lock prevents concurrent sync operations"
  - "5-minute default sync interval (300s)"
metrics:
  duration_minutes: 3
  tasks_completed: 2
  files_created: 3
  files_modified: 3
  tests_added: 8
  commits: 2
  completed_at: "2026-04-04T02:00:26Z"
---

# Phase 04 Plan 01: Background Sync Daemon Summary

**One-liner:** Non-daemon background thread with exponential backoff for continuous 5-minute Gmail+indexing sync

## What Was Built

Implemented SyncDaemon with BackoffState for continuous background sync, plus `local-agent run` CLI command that starts the daemon and drops into the interactive chat REPL. The daemon runs the full sync pipeline (Gmail sync + email indexing + Gemini doc indexing) every 5 minutes, handles auth errors by stopping gracefully, and uses exponential backoff (30s->300s) for transient network failures. A threading.Lock prevents concurrent sync operations.

## Tasks Completed

### Task 1: SyncDaemon, BackoffState, and unit tests (TDD)

**Commit:** 8b87d2e

**What was done:**
- Added humanize dependency to pyproject.toml
- Created `src/local_agent/sync/__init__.py` package marker
- Implemented `BackoffState` class with exponential backoff logic
- Implemented `SyncDaemon` class with threading.Lock, threading.Event, non-daemon thread
- Handled RefreshError to stop daemon (auth gate)
- Handled transient errors with backoff and retry
- Wrote 8 unit tests (TDD RED -> GREEN):
  - BackoffState doubles delay correctly (30->60->120->240->300 cap)
  - BackoffState resets on success
  - Daemon creates alive thread on start
  - Daemon terminates thread on stop
  - Lock prevents concurrent sync
  - Auth error stops daemon
  - Transient error triggers backoff
  - Success resets backoff
- Added mock_sync_daemon fixture to conftest.py

**Files created:**
- src/local_agent/sync/__init__.py
- src/local_agent/sync/daemon.py
- tests/test_sync_daemon.py

**Files modified:**
- pyproject.toml (added humanize)
- tests/conftest.py (added mock fixture)

**Verification:** All 8 tests pass. Full test suite (111 tests) passes.

---

### Task 2: CLI 'run' subcommand with background sync + chat REPL

**Commit:** 60e3899

**What was done:**
- Added imports: SyncDaemon, time, update_sync_state
- Implemented `cmd_run(args, input_fn=input)` function:
  - Builds Gmail/Docs services and DB connection
  - Defines `do_sync()` closure that runs full pipeline
  - Starts SyncDaemon with 5-minute interval
  - Drops into chat REPL
  - Stops daemon gracefully in finally block
- Added 'run' subcommand to argparse in main()

**Files modified:**
- src/local_agent/cli.py

**Verification:**
- `uv run local-agent run --help` shows help text
- Full test suite (111 tests) still passes

---

## Deviations from Plan

None - plan executed exactly as written.

## Key Outcomes

1. **Background sync machinery operational:** SyncDaemon starts a non-daemon thread that polls every 5 minutes, running Gmail sync + indexing pipeline automatically.

2. **Robust error handling:** Auth errors (RefreshError) stop the daemon with clear logging. Transient errors (ConnectionError, HttpError 5xx/429) trigger exponential backoff starting at 30s, doubling to 60s, 120s, 240s, capped at 300s (5 minutes).

3. **Concurrency control:** threading.Lock prevents overlapping sync operations. If sync takes longer than interval, the next cycle is skipped.

4. **Graceful shutdown:** Non-daemon thread ensures clean shutdown when user exits REPL. Daemon stops in finally block with 10s timeout.

5. **Production-ready UX:** `local-agent run` provides single command to start continuous sync + interactive chat. User sees "Background sync started (every 5 minutes)" message.

6. **Comprehensive test coverage:** 8 new unit tests cover lifecycle, concurrency, auth error handling, transient error backoff, and backoff reset.

## Testing Results

- 8 new daemon tests: PASS
- Full test suite: 111 tests PASS
- No regressions

## Next Steps

Suggested (not required by plan):
- Phase 04 Plan 02: Production features (logging enhancements, health checks, graceful signal handling)
- Consider monitoring sync cycle duration vs interval to detect slow syncs
- Future: Gmail push notifications via Cloud Pub/Sub (Phase 4 blocker notes this as potential research need)

## Self-Check: PASSED

**Created files verified:**
```
FOUND: src/local_agent/sync/__init__.py
FOUND: src/local_agent/sync/daemon.py
FOUND: tests/test_sync_daemon.py
```

**Commits verified:**
```
FOUND: 8b87d2e (Task 1: SyncDaemon + BackoffState + tests)
FOUND: 60e3899 (Task 2: CLI run command)
```

**Modified files verified:**
```
FOUND: pyproject.toml (humanize added to dependencies)
FOUND: src/local_agent/cli.py (cmd_run function, run subcommand)
FOUND: tests/conftest.py (mock_sync_daemon fixture)
```
