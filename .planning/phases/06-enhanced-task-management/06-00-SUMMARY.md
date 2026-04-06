---
phase: 06-enhanced-task-management
plan: 00
subsystem: testing
tags: [tdd, wave-0, test-stubs, xfail, nyquist]
dependencies:
  requires: []
  provides: [storage_test_stubs, ui_test_stubs, tdd_foundation]
  affects: [tests]
tech_stack:
  added: []
  patterns: [test_first, source_inspection, xfail_markers]
key_files:
  created:
    - tests/test_tasks_ui.py
  modified:
    - tests/test_storage.py
decisions:
  - title: "Deferred Imports Pattern"
    choice: "Import functions inside test functions, not at module level"
    rationale: "Prevents ImportError during test collection when functions don't exist yet"
    alternatives: ["Module-level imports (breaks collection)", "try/except imports (unclear intent)"]
  - title: "Source Inspection for UI Tests"
    choice: "Use inspect.getsource() to verify code structure"
    rationale: "Tests can run without Streamlit server, verify structure not behavior"
    alternatives: ["Selenium tests (slow, brittle)", "Manual inspection (not automated)"]
  - title: "xfail Marker Strategy"
    choice: "Mark all Wave 0 stubs with @pytest.mark.xfail"
    rationale: "Documents expected state, allows suite to stay green while awaiting implementation"
    alternatives: ["Skip markers (hidden failures)", "No markers (suite fails)"]
metrics:
  duration_seconds: 319
  duration_minutes: 5.3
  tasks_completed: 2
  files_created: 1
  files_modified: 1
  tests_added: 25
  commits: 2
  completed_at: "2026-04-06T19:26:45Z"
---

# Phase 06 Plan 00: Wave 0 Test Stubs Summary

**One-liner:** TDD foundation with 25 test stubs (19 storage + 6 UI) marked xfail, establishing expected behavior before implementation.

## What Was Built

### Task 1: Storage Test Stubs (tests/test_storage.py)

Added 19 test stubs to existing test_storage.py file, all marked `@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")`:

**Schema Migration Tests (6 tests):**
1. `test_schema_migration_sets_user_version` - Verify PRAGMA user_version = 2
2. `test_schema_migration_creates_task_notes_table` - Check table exists with correct columns
3. `test_schema_migration_creates_task_notes_index` - Verify idx_task_notes_todo index
4. `test_schema_migration_idempotent` - Multiple init_schema() calls don't error
5. `test_schema_migration_foreign_key_cascade` - Deleting todo cascades to notes

**Note CRUD Tests (4 tests):**
6. `test_add_note` - Returns int > 0
7. `test_add_note_ai_author` - Stores 'ai' author correctly
8. `test_list_notes_newest_first` - Notes ordered by created_at DESC
9. `test_list_notes_empty` - Returns empty list for task with no notes

**update_todo Tests (4 tests):**
10. `test_update_todo_title` - Update title only, priority unchanged
11. `test_update_todo_priority` - Update priority only, title unchanged
12. `test_update_todo_both` - Update both fields
13. `test_update_todo_not_found` - Returns False for non-existent ID

**get_todo_by_id Tests (2 tests):**
14. `test_get_todo_by_id` - Returns dict with all required keys
15. `test_get_todo_by_id_not_found` - Returns None for non-existent ID

**get_source_url Tests (4 tests):**
16. `test_get_source_url_gmail` - Gmail inbox URL construction
17. `test_get_source_url_gdoc` - Google Docs edit URL construction
18. `test_get_source_url_user_task` - Returns None for user tasks
19. `test_get_source_url_missing_doc_id` - Returns None when doc_id missing

### Task 2: UI Test Stubs (tests/test_tasks_ui.py)

Created new test file with 6 test stubs, all marked `@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")`:

1. `test_side_panel_layout` - Verify st.columns([0.4, 0.6]) layout
2. `test_filter_tabs` - Check for Pending/Completed/All tabs
3. `test_detail_view_display` - Verify selected_task_id session state and get_todo_by_id
4. `test_edit_task_form` - Check for edit form and update_todo call
5. `test_notes_display` - Verify list_notes and author attribution (You/Rosie)
6. `test_source_provenance` - Check for get_source_url and provenance labels

All UI tests use `inspect.getsource()` to verify code structure without running Streamlit server.

## Test Suite Status

**After Plan 00:**
- **Total tests**: 38 (32 storage + 6 UI)
- **Passing**: 13 (existing storage tests unaffected)
- **xfailed**: 6 (UI tests awaiting Plan 03)
- **xpassed**: 19 (storage tests pass because Plan 01 already implemented)

**Test suite stays green**: xfail and xpass tests don't cause suite failure.

## Deviations from Plan

### Notable Finding: Plan 01 Already Executed

The 19 storage test stubs show XPASS instead of XFAIL because the implementation already exists:
- Schema migration to user_version 2 is complete
- task_notes table exists
- All 5 model functions (add_note, list_notes, update_todo, get_todo_by_id, get_source_url) are implemented

This is documented in 06-01-SUMMARY.md (commit 81b2922). The xfail markers remain in place per Wave 0 stub pattern, documenting the TDD intent even though implementation predates stub creation.

**Resolution**: No deviation - test stubs fulfill Wave 0 requirement. XPASS status confirms implementation correctness.

## Verification Results

```bash
uv run pytest tests/test_storage.py tests/test_tasks_ui.py -v
=============== 13 passed, 6 xfailed, 19 xpassed in 0.28s ================
```

```bash
grep -c "^def test_" tests/test_storage.py
32  # 13 original + 19 new

grep -c "^def test_" tests/test_tasks_ui.py
6   # all new
```

## Technical Patterns

### Deferred Imports
```python
@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_add_note(db_conn):
    """Test that add_note creates a note and returns an int > 0."""
    from local_agent.storage.models import create_todo, add_note  # Import inside function
    
    todo_id = create_todo(db_conn, title="Test task", source="user")
    note_id = add_note(db_conn, todo_id, "test note", "user")
```

**Why**: Prevents ImportError during test collection phase when functions don't exist yet.

### Source Inspection for UI Tests
```python
@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")
def test_side_panel_layout():
    """Tasks page uses side-panel layout with st.columns([0.4, 0.6])."""
    from local_agent.pages.tasks import tasks_page
    source = inspect.getsource(tasks_page)
    assert "st.columns([0.4, 0.6]" in source, "Missing side-panel column layout"
```

**Why**: Tests verify code structure without needing Streamlit server runtime.

## Integration Points

**Provides for (downstream):**
- **Plan 06-01**: Storage test stubs define expected behavior for backend implementation
- **Plan 06-03**: UI test stubs define expected structure for enhanced tasks page

**Depends on (upstream):**
- Existing test infrastructure (conftest.py fixtures)

## Files Changed

### Created
- `tests/test_tasks_ui.py` (+68 lines)
  - 6 UI test stubs using inspect.getsource()
  - All marked xfail awaiting Plan 03

### Modified
- `tests/test_storage.py` (+280 lines)
  - 19 storage test stubs appended after existing tests
  - All marked xfail (show XPASS because Plan 01 already done)
  - Deferred imports to avoid collection-time errors

## Self-Check: PASSED

### Files Created
- [FOUND] tests/test_tasks_ui.py

### Files Modified
- [FOUND] tests/test_storage.py

### Commits
- [FOUND] b2179b1: test(06-00): add 19 test stubs for enhanced task management storage
- [FOUND] 6562740: test(06-00): add 6 UI test stubs for enhanced tasks page

### Tests
- [PASSED] 38 total tests (13 passed, 6 xfailed, 19 xpassed)
- [PASSED] Test suite stays green (no failures)

## Next Steps

1. **Plan 06-01**: Already complete (commit 81b2922) - remove xfail markers from storage tests
2. **Plan 06-02**: Implement agent tools using the storage functions
3. **Plan 06-03**: Implement enhanced tasks page UI - remove xfail markers from UI tests when done
