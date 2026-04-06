---
phase: 06-enhanced-task-management
plan: 01
subsystem: storage
tags: [schema-migration, task-notes, crud, testing, tdd]
dependencies:
  requires: [06-00]
  provides: [task_notes_table, note_crud, task_update, task_detail, source_url]
  affects: [database, models, tests]
tech_stack:
  added: []
  patterns: [schema_versioning, foreign_key_cascade, dynamic_sql_update]
key_files:
  created: []
  modified:
    - src/local_agent/storage/database.py
    - src/local_agent/storage/models.py
    - tests/test_storage.py
decisions:
  - title: "Schema Migration Pattern"
    choice: "PRAGMA user_version with conditional migrations"
    rationale: "Enables idempotent schema upgrades, safe for existing databases"
    alternatives: ["Alembic migrations (overkill)", "DROP/CREATE (data loss)"]
  - title: "Foreign Key Cascade"
    choice: "ON DELETE CASCADE for task_notes"
    rationale: "Automatically clean up notes when tasks are deleted, maintains referential integrity"
    alternatives: ["Manual cleanup (error-prone)", "Soft delete (complexity)"]
  - title: "Dynamic UPDATE query"
    choice: "Build SET clause from non-None parameters"
    rationale: "Allows partial updates without overwriting unchanged fields"
    alternatives: ["Separate update functions per field (verbose)", "Always update all fields (loses data)"]
metrics:
  duration_seconds: 197
  duration_minutes: 3.3
  tasks_completed: 1
  files_modified: 3
  tests_added: 19
  tests_passing: 32
  lines_added: 481
  lines_removed: 49
  commits: 1
  completed_at: "2026-04-06T19:24:55Z"
---

# Phase 06 Plan 01: Backend Storage for Task Management Summary

**One-liner:** Schema migration to v2 with task_notes table, CRUD operations for notes/updates/detail, and source URL construction with 100% test coverage.

## What Was Built

### Schema Migration (database.py)
- Refactored `init_schema()` to use PRAGMA user_version pattern (v0 -> v1 -> v2)
- Version 1: Existing tables (messages, sync_state, todos, processed_docs)
- Version 2: New task_notes table with foreign key cascade
- Enabled `PRAGMA foreign_keys=ON` in `get_db_connection()`
- Idempotent migrations - safe to run multiple times

### Task Notes Table
```sql
CREATE TABLE task_notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    todo_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    author TEXT NOT NULL CHECK (author IN ('user', 'ai')),
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    FOREIGN KEY (todo_id) REFERENCES todos(id) ON DELETE CASCADE
);
CREATE INDEX idx_task_notes_todo ON task_notes(todo_id, created_at DESC);
```

### New Model Functions (models.py)

1. **add_note(conn, todo_id, content, author) -> int**
   - Insert note, commit, return lastrowid
   - Author constraint: 'user' or 'ai'

2. **list_notes(conn, todo_id) -> list[dict]**
   - Return notes for a task, ordered newest-first (created_at DESC)
   - Empty list if no notes

3. **update_todo(conn, todo_id, title=None, priority=None) -> bool**
   - Dynamic SET clause from non-None params
   - Returns True if updated, False if not found
   - Allows partial updates without overwriting unchanged fields

4. **get_todo_by_id(conn, todo_id) -> dict | None**
   - Fetch single task by ID
   - Returns None if not found

5. **get_source_url(task: dict) -> str | None**
   - Construct URL from task metadata
   - Gmail: source_ref='msg:*' -> `https://mail.google.com/mail/u/0/#inbox/{source_doc_id}`
   - Google Docs: source_ref='doc:*' -> `https://docs.google.com/document/d/{source_doc_id}/edit`
   - Returns None for user tasks or missing doc_id

### Test Coverage (test_storage.py)

**19 new tests, all passing:**

Schema Migration (6 tests):
- `test_schema_migration_sets_user_version` - Verifies PRAGMA user_version = 2
- `test_schema_migration_creates_task_notes_table` - Table and columns exist
- `test_schema_migration_creates_task_notes_index` - Index created
- `test_schema_migration_idempotent` - No error on multiple calls
- `test_schema_migration_foreign_key_cascade` - Delete todo deletes notes

Note CRUD (4 tests):
- `test_add_note` - Returns int > 0
- `test_add_note_ai_author` - Stores 'ai' author correctly
- `test_list_notes_newest_first` - DESC ordering by created_at
- `test_list_notes_empty` - Empty list for task with no notes

Task Update (4 tests):
- `test_update_todo_title` - Update title only
- `test_update_todo_priority` - Update priority only
- `test_update_todo_both` - Update both fields
- `test_update_todo_not_found` - Returns False for non-existent ID

Task Detail (2 tests):
- `test_get_todo_by_id` - Returns dict with all columns
- `test_get_todo_by_id_not_found` - Returns None

Source URL (4 tests):
- `test_get_source_url_gmail` - Gmail inbox URL
- `test_get_source_url_gdoc` - Google Docs edit URL
- `test_get_source_url_user_task` - Returns None
- `test_get_source_url_missing_doc_id` - Returns None

**Total: 32/32 tests passing (13 existing + 19 new)**

## Deviations from Plan

None - plan executed exactly as written. All 19 tests from Wave 0 stubs were successfully implemented.

## Verification Results

```
uv run pytest tests/test_storage.py -x -v
======================== 32 passed in 0.11s ========================
```

```
uv run python -c "from local_agent.storage.models import add_note, list_notes, update_todo, get_todo_by_id, get_source_url; print('imports ok')"
imports ok
```

## Integration Points

**Used by (downstream):**
- Plan 06-02: Agent tools will call add_note, update_todo, get_todo_by_id
- Plan 06-03: Detail page will use get_todo_by_id, list_notes, get_source_url

**Depends on (upstream):**
- Plan 06-00: Foundation phase that created test infrastructure

## Files Changed

### Modified
- `src/local_agent/storage/database.py` (+62/-49 lines)
  - Schema versioning with PRAGMA user_version
  - Foreign key enablement
  - task_notes table creation in v2 migration

- `src/local_agent/storage/models.py` (+138 lines)
  - 5 new functions: add_note, list_notes, update_todo, get_todo_by_id, get_source_url
  - Dynamic SQL UPDATE for flexible task updates

- `tests/test_storage.py` (+281 lines)
  - 19 new tests covering all functionality
  - Removed xfail markers from Wave 0 stubs
  - Added function-level imports for new model functions

## Technical Highlights

### Schema Versioning Pattern
```python
current_version = conn.execute("PRAGMA user_version").fetchone()[0]
if current_version < 1:
    # Version 1 migrations
    conn.execute("PRAGMA user_version = 1")
if current_version < 2:
    # Version 2 migrations
    conn.execute("PRAGMA user_version = 2")
```

This pattern:
- Allows incremental schema evolution
- Safe for both new and existing databases
- Idempotent (can run multiple times)
- No external migration tool needed

### Foreign Key Cascade
Deleting a task automatically deletes its notes:
```sql
FOREIGN KEY (todo_id) REFERENCES todos(id) ON DELETE CASCADE
```

Verified by test: `test_schema_migration_foreign_key_cascade`

### Dynamic SQL UPDATE
```python
def update_todo(conn, todo_id, title=None, priority=None) -> bool:
    updates = []
    params = []
    if title is not None:
        updates.append("title = ?")
        params.append(title)
    if priority is not None:
        updates.append("priority = ?")
        params.append(priority)
    query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"
```

Allows partial updates: `update_todo(conn, 5, priority="high")` only changes priority.

## Self-Check: PASSED

### Files Created
(None - this plan modifies existing files)

### Files Modified
- [FOUND] src/local_agent/storage/database.py
- [FOUND] src/local_agent/storage/models.py
- [FOUND] tests/test_storage.py

### Commits
- [FOUND] 81b2922: feat(06-01): implement task notes, update, detail retrieval, and source URL construction

### Tests
- [PASSED] 32/32 tests passing
- [PASSED] All new functions importable

## Next Steps

1. **Plan 06-02 (Agent Tools)**: Use these model functions in LLM tools
   - `add_note_to_task` tool -> `add_note()`
   - `update_task` tool -> `update_todo()`
   - `get_task_by_id` tool -> `get_todo_by_id()`

2. **Plan 06-03 (Detail Page)**: Build UI using these functions
   - Task detail view -> `get_todo_by_id()`
   - Notes display -> `list_notes()`
   - Source link -> `get_source_url()`
