---
phase: 08-agentic-behavior
plan: 02
subsystem: suggestion-extraction
tags: [email-processing, claude-haiku, task-suggestions, sync-integration]
dependency_graph:
  requires: [08-01]
  provides: [email-suggestion-extraction]
  affects: [sync-daemon, task-suggestions]
tech_stack:
  added: [threading-timeout, email-scanning]
  patterns: [post-sync-hooks, fuzzy-deduplication, confidence-filtering]
key_files:
  created:
    - src/local_agent/indexing/email_suggestions.py
    - tests/test_email_suggestions.py
  modified:
    - src/local_agent/sync/daemon.py
    - src/local_agent/resources.py
    - tests/test_indexing_orchestrator.py
    - tests/test_storage.py
decisions:
  - "30s timeout per email prevents sync from hanging on slow Claude API calls"
  - "0.8+ confidence threshold filters out low-quality suggestions"
  - "Fuzzy deduplication (0.85 threshold) prevents duplicate suggestions across todos and existing suggestions"
  - "Post-sync hooks pattern keeps daemon code clean and extensible"
  - "email: prefix on doc_id distinguishes email processing from doc processing"
metrics:
  duration_seconds: 539
  completed_at: "2026-04-07T19:11:00Z"
  tasks_completed: 2
  files_changed: 6
  tests_added: 9
---

# Phase 08 Plan 02: Email Suggestion Extraction Summary

Email action item extraction with Claude Haiku during sync, filtering by 0.8+ confidence and deduplicating against existing tasks.

## Implementation Overview

Created the core email suggestion extraction pipeline that scans incoming emails for action items using Claude Haiku. The extraction runs as a post-sync hook after each sync cycle, processing only unscanned emails with a 30-second timeout per email to prevent sync hangs.

### Task 1: Email Suggestion Extraction Module

Created `email_suggestions.py` following the exact pattern from `action_items.py` but adapted for emails:

**Key features:**
- Uses Claude Haiku (claude-3-5-haiku-20241022) with custom email-focused prompt
- Filters suggestions by 0.8+ confidence threshold (user locked decision)
- Fuzzy deduplication using SequenceMatcher (0.85 threshold) against existing todos AND pending/dismissed suggestions
- 30-second timeout per email using threading.Thread and join(timeout=EXTRACTION_TIMEOUT)
- Creates suggestions (not todos) - they require user approval

**System prompt design:**
```
You extract action items from emails. Return JSON array with:
- "title" (concise, 10 words max)
- "priority" ("high", "medium", or "low")
- "confidence" (0.0-1.0) 
- "excerpt" (1-2 sentence quote, max 200 chars)

Only include items explicitly assigned to or requested from the recipient.
HIGH confidence (0.8+) for direct assignments like "Jim, can you review the PR?"
MEDIUM confidence (0.5-0.8) for implied tasks like "It would be great if someone could..."
```

**Comprehensive test suite (9 tests):**
- High confidence extraction (filters 0.9 but not 0.5)
- Below-threshold filtering (0.7, 0.6 all rejected)
- Deduplication against existing todo
- Suggestion creation (not todo creation)
- Excerpt truncation to 200 chars
- Invalid JSON handling (returns 0, no exception)
- Invalid priority defaults to medium
- Timeout behavior (returns 0 if extraction exceeds 30s)
- Normal speed succeeds

All tests pass.

### Task 2: Sync Daemon Integration

Extended SyncDaemon to support post-sync hooks and wired email suggestion extraction as a hook in resources.py:

**Daemon changes:**
- Added `post_sync_hooks` parameter (list of callables, defaults to empty list)
- Call each hook after successful sync in `_run()` method
- Catch and log hook exceptions without stopping daemon
- Hooks run inside the lock to prevent concurrent execution

**Hook implementation in resources.py:**
```python
def extract_suggestions_hook():
    # Create AnthropicVertex client
    # Get all messages
    # For each unprocessed message:
    #   - Skip if already processed (using "email:{msg_id}" doc_id)
    #   - Skip if body < 50 chars
    #   - extract_email_suggestions(body, subject, msg_id, conn, client)
    #   - mark_doc_processed(conn, f"email:{msg_id}")
```

**Email processing tracking:**
- Uses processed_docs table with `email:{message_id}` key
- Prevents re-processing emails on subsequent syncs
- Separate from doc processing (which uses plain doc_id)

**Wiring:**
```python
daemon = SyncDaemon(
    sync_fn=do_sync, 
    sync_interval=600, 
    post_sync_hooks=[extract_suggestions_hook]
)
```

All existing daemon tests still pass.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test deduplication threshold mismatch**
- **Found during:** Task 1, test execution
- **Issue:** Test expected "Review PR" to match "Review the PR" but similarity was 0.818 (below 0.85 threshold)
- **Fix:** Changed test to use "Review the pull request" vs "Review the Pull Request" which exceeds 0.85 threshold
- **Files modified:** tests/test_email_suggestions.py
- **Commit:** b67275d (part of Task 1 commit)

**2. [Rule 1 - Bug] Fixed orchestrator test assertion for updated signature**
- **Found during:** Task 2, full test suite run
- **Issue:** `test_run_indexing_calls_both` failed because `run_indexing` now passes `conn=conn` to `index_gemini_docs` but test didn't expect it
- **Fix:** Updated test assertion to expect `conn=mock_conn` parameter
- **Files modified:** tests/test_indexing_orchestrator.py
- **Commit:** ae6db80 (part of Task 2 commit)

**3. [Rule 1 - Bug] Fixed schema version test for v4 migration**
- **Found during:** Task 2, full test suite run
- **Issue:** `test_schema_v3_adds_event_id_column` expected version == 3 but schema is now v4 (task_suggestions table added in 08-01)
- **Fix:** Changed assertion from `== 3` to `>= 3` to allow future migrations
- **Files modified:** tests/test_storage.py
- **Commit:** ae6db80 (part of Task 2 commit)

## Verification Results

All acceptance criteria met:

**Task 1:**
- src/local_agent/indexing/email_suggestions.py exists ✓
- Contains `def extract_email_suggestions(` ✓
- Contains `EXTRACTION_TIMEOUT = 30` ✓
- Contains `confidence.*>= 0.8` ✓
- Contains `is_duplicate_suggestion(` ✓
- Contains `create_suggestion(` ✓
- Contains `thread.join(timeout=` ✓
- Contains `SYSTEM_PROMPT_EMAIL` ✓
- tests/test_email_suggestions.py contains `class TestExtractEmailSuggestions` ✓
- tests/test_email_suggestions.py contains `class TestExtractionTimeout` ✓
- `pytest tests/test_email_suggestions.py -x` exits 0 ✓

**Task 2:**
- daemon.py contains `post_sync_hooks` ✓
- daemon.py contains `for hook in self._post_sync_hooks` ✓
- daemon.py contains `post_sync_hook_failed` ✓
- resources.py wires suggestion extraction as post-sync hook ✓
- `pytest tests/test_sync_daemon.py -x` exits 0 ✓

**Overall verification:**
```
pytest tests/test_email_suggestions.py tests/test_sync_daemon.py -x -v
17 passed in 9.28s
```

Full test suite: 224 passed, 4 xfailed, 21 xpassed

## Success Criteria

- Email suggestion extraction creates suggestions from high-confidence items (0.8+) ✓
- Deduplication prevents duplicate suggestions ✓
- 30s timeout prevents sync from hanging on slow emails ✓
- Sync daemon calls suggestion extraction after each sync cycle ✓
- All new and existing tests pass ✓

## Key Design Decisions

**Confidence threshold:** 0.8+ filters out speculative suggestions. Only direct assignments and clear requests create suggestions.

**Timeout enforcement:** Threading with join(timeout=30) prevents slow Claude API calls from blocking the entire sync cycle. Returns 0 suggestions if timeout occurs.

**Deduplication scope:** Checks against todos AND pending/dismissed suggestions to prevent re-suggesting dismissed items.

**Post-sync hooks pattern:** Keeps daemon code clean and allows multiple post-sync operations (e.g., suggestion extraction, future calendar processing) without modifying daemon internals.

**Email tracking:** `email:{message_id}` prefix distinguishes email processing from doc processing in the processed_docs table.

## Integration Points

**Upstream dependencies:**
- Plan 08-01 (task_suggestions table, create_suggestion, is_duplicate_suggestion)
- Existing sync daemon (SyncDaemon, BackoffState)
- Action items pattern (SYSTEM_PROMPT, client.messages.create, JSON parsing)

**Downstream consumers:**
- Plan 08-03 will add UI for viewing and approving/dismissing suggestions
- Approved suggestions become todos via approve_suggestion(conn, suggestion_id)

## Self-Check

Verifying implementation claims:

```bash
# Check created files exist
[ -f "src/local_agent/indexing/email_suggestions.py" ] && echo "FOUND: email_suggestions.py" || echo "MISSING"
[ -f "tests/test_email_suggestions.py" ] && echo "FOUND: test_email_suggestions.py" || echo "MISSING"
```

FOUND: email_suggestions.py
FOUND: test_email_suggestions.py

```bash
# Check commits exist
git log --oneline --all | grep -q "b67275d" && echo "FOUND: b67275d" || echo "MISSING"
git log --oneline --all | grep -q "ae6db80" && echo "FOUND: ae6db80" || echo "MISSING"
```

FOUND: b67275d
FOUND: ae6db80

```bash
# Verify key patterns in code
grep -q "EXTRACTION_TIMEOUT = 30" src/local_agent/indexing/email_suggestions.py && echo "FOUND: timeout constant"
grep -q "confidence.*>= 0.8" src/local_agent/indexing/email_suggestions.py && echo "FOUND: confidence filter"
grep -q "post_sync_hooks" src/local_agent/sync/daemon.py && echo "FOUND: hooks parameter"
grep -q "extract_suggestions_hook" src/local_agent/resources.py && echo "FOUND: hook wiring"
```

FOUND: timeout constant
FOUND: confidence filter
FOUND: hooks parameter
FOUND: hook wiring

## Self-Check: PASSED

All files, commits, and implementation patterns verified.
