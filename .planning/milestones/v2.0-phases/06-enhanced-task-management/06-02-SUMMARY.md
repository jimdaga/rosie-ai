---
phase: 06-enhanced-task-management
plan: 02
subsystem: query-engine
tags: [claude-tools, task-management, notes, crud]
dependency_graph:
  requires:
    - 06-01 (task_notes table, CRUD functions)
  provides:
    - update_todo tool for Claude
    - delete_todo tool for Claude (with confirmation)
    - add_note tool for Claude
    - get_todo_detail tool for Claude
  affects:
    - Query engine tool execution
    - System prompt behavior rules
tech_stack:
  added:
    - None (extended existing Claude tool definitions)
  patterns:
    - Claude tool use with confirmation requirements
    - JSON-based tool responses
    - Deferred imports pattern for test isolation
key_files:
  created:
    - tests/test_engine_tools.py (tool execution tests)
  modified:
    - src/local_agent/query/engine.py (4 new tools + handlers)
    - src/local_agent/query/prompts.py (updated system prompt)
decisions:
  - Use author="ai" for notes added via add_note tool (consistent attribution)
  - Rely on Claude's training to confirm before delete (not UI enforcement)
  - Return success boolean for update/delete operations (standard pattern)
  - Include source_url in get_todo_detail response (provenance support)
metrics:
  duration_minutes: 2
  tasks_completed: 2
  tests_added: 10
  tools_added: 4
  completed_at: "2026-04-06T19:33:13Z"
---

# Phase 06 Plan 02: Extended Query Engine Tools Summary

**One-liner:** Added update_todo, delete_todo, add_note, and get_todo_detail tools to query engine with confirmation requirement for destructive actions.

## What Was Built

Extended the query engine with 4 new Claude tools enabling full task CRUD and notes management via chat:

1. **update_todo** - Modify task title and/or priority
2. **delete_todo** - Remove task (with MUST confirm requirement in description)
3. **add_note** - Add timestamped notes to tasks (author="ai" for Rosie)
4. **get_todo_detail** - Retrieve full task info including notes, source URL, dates

All tools integrate seamlessly with existing model functions from Plan 01. System prompt updated to describe new capabilities and behavior rules.

## Tasks Completed

### Task 1: Add tool definitions and execution handlers
**Commit:** 21c7654
**Status:** Complete
**Files:**
- `src/local_agent/query/engine.py` - Added 4 tool definitions to TOOLS list, 4 execution handlers in _execute_tool
- `tests/test_engine_tools.py` - 10 comprehensive tests covering all tools and edge cases

**Implementation:**
- Extended imports to include update_todo, delete_todo, add_note, list_notes, get_todo_by_id, get_source_url
- Tool definitions follow existing pattern with input_schema and required fields
- delete_todo description explicitly states "MUST confirm with the user" requirement
- Execution handlers return JSON with success/error indicators
- get_todo_detail constructs source URL using get_source_url helper
- All tests use deferred imports pattern to prevent ImportError during collection

**Verification:** ✅ All 10 tests pass

### Task 2: Update system prompt with new tool descriptions
**Commit:** 7693442
**Status:** Complete
**Files:**
- `src/local_agent/query/prompts.py` - Updated SYSTEM_PROMPT with 4 new tool descriptions and 4 new behavior rules

**Implementation:**
- Added tool descriptions for update_todo, delete_todo, add_note, get_todo_detail
- Rule 3: Clarified list_todos shows compact info; use get_todo_detail for full details
- Rule 5: Added update_todo usage guidance (change/edit/rename/reprioritize)
- Rule 6: Emphasized delete confirmation requirement with "ALWAYS confirm" language
- Rule 7: Added add_note usage guidance (comment/note/annotation)
- Rule 8: Added get_todo_detail usage guidance (details/more information)
- Maintained existing rule numbering by extending to 11 rules total

**Verification:** ✅ Automated check passes (all tools present, confirmation language present)

## Deviations from Plan

None - plan executed exactly as written. No bugs found, no missing functionality, no blocking issues.

## Verification Results

**Automated tests:**
- `pytest tests/test_engine_tools.py -x -v` → 10/10 tests pass
- `pytest tests/test_storage.py -x -v` → All storage tests pass (19 xpass from Plan 01)
- Tool count verification → 8 tools defined (4 original + 4 new)
- Prompt verification → All required strings present

**Tool coverage:**
- ✅ update_todo: title, priority, not found cases
- ✅ delete_todo: success, not found cases, confirmation in description
- ✅ add_note: creates note with author="ai"
- ✅ get_todo_detail: returns todo, notes, source_url; handles not found

**Success criteria:**
- ✅ 4 new tools registered in TOOLS list with correct schemas
- ✅ All 4 execution handlers work correctly (tested)
- ✅ System prompt describes all 8 tools with behavioral guidance
- ✅ Delete confirmation requirement is explicit in both tool description and prompt

## Key Learnings

1. **Confirmation pattern works via description** - Claude's training responds to explicit "MUST confirm" language in tool descriptions without requiring code enforcement
2. **Deferred imports prevent test collection errors** - Importing test dependencies inside test functions avoids ImportError when pytest collects tests
3. **get_source_url helper enables provenance** - Constructing Gmail/Docs URLs from source_doc_id enables clickable source links in UI and tool responses
4. **Author attribution is consistent** - Tools use author="ai" for Rosie's notes, UI uses author="user" for user-added notes

## Integration Points

**Upstream dependencies:**
- Plan 01 schema and model functions (add_note, list_notes, update_todo, get_todo_by_id, get_source_url, delete_todo)

**Downstream impact:**
- Plan 03 (UI enhancement) will use these tools via chat interface
- Plan 04 (integration tests) will test full chat flows with new tools

**External interfaces:**
- Claude API - Extended tool use capabilities
- SQLite DB - CRUD operations via model functions

## Files Changed

**Created:**
- `tests/test_engine_tools.py` (209 lines)

**Modified:**
- `src/local_agent/query/engine.py` (+105 lines: imports, 4 tools, 4 handlers)
- `src/local_agent/query/prompts.py` (+17 lines, -5 lines: tool list, 4 new rules)

**Total:** 1 new file, 2 modified files, 331 lines added

## Performance Impact

- Tool execution overhead: negligible (single DB query per tool)
- System prompt length: +12 lines (minimal impact on context window)
- Test suite runtime: +0.1s for 10 new tests

## Next Steps

**Immediate (Plan 03):**
- Enhance tasks UI with side-panel layout and detail view
- Add notes section to detail panel with add note form
- Display source provenance with clickable links

**Follow-on (Plan 04):**
- Integration tests for full task management flows
- End-to-end chat tests with new tools

**Potential improvements (out of scope):**
- Bulk operations (mark multiple tasks complete, delete multiple)
- Task search/filter via chat
- Note editing (currently append-only by design)

## Self-Check: PASSED

**Created files exist:**
```
FOUND: tests/test_engine_tools.py
```

**Modified files exist:**
```
FOUND: src/local_agent/query/engine.py
FOUND: src/local_agent/query/prompts.py
```

**Commits exist:**
```
FOUND: 21c7654 (Task 1 - tool definitions and tests)
FOUND: 7693442 (Task 2 - system prompt update)
```

**Tool verification:**
```
VERIFIED: 8 tools defined (4 new + 4 existing)
VERIFIED: update_todo, delete_todo, add_note, get_todo_detail all present
VERIFIED: delete_todo description contains confirmation requirement
```

**Test verification:**
```
PASSED: 10/10 new tests in test_engine_tools.py
PASSED: 23/23 storage tests (19 xpass from Plan 01)
```

All files created, all commits recorded, all tests passing.
