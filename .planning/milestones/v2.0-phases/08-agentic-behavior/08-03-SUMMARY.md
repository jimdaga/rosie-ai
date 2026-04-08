---
phase: 08-agentic-behavior
plan: 03
subsystem: ui
tags: [streamlit, suggestions, task-management, user-interface]

# Dependency graph
requires:
  - phase: 08-01
    provides: Database schema with task_suggestions table and CRUD operations
provides:
  - Suggestions UI section on tasks page with approve/dismiss buttons
  - Suggestion count badge on homepage Tasks tile
  - Multi-source provenance display in task detail panel
affects: [08-04, task-management, agentic-ui]

# Tech tracking
tech-stack:
  added: []
  patterns: [Conditional UI sections, Badge notifications, Multi-source provenance display]

key-files:
  created: []
  modified: 
    - src/local_agent/pages/tasks.py
    - src/local_agent/pages/home.py

key-decisions:
  - "Badge uses custom HTML styling instead of st.badge() for visual consistency"
  - "Suggestions section completely hidden when count = 0 (cleaner UX)"
  - "Multi-source provenance uses comma-separated source_doc_id values"

patterns-established:
  - "Conditional UI sections pattern: return early when no data, hide entire section rather than showing empty state"
  - "Badge notification pattern: small count indicators on navigation tiles to draw attention"
  - "Multi-source provenance: primary source in main badge, secondary sources in 'Also mentioned in' caption"

requirements-completed: [AGNT-01, AGNT-03]

# Metrics
duration: 2.1min
completed: 2026-04-07
---

# Phase 08 Plan 03: Suggestion UI Summary

**Suggestions section on tasks page with approve/dismiss flow, homepage badge notifications, and multi-source provenance display**

## Performance

- **Duration:** 2.1 min (128 seconds)
- **Started:** 2026-04-07T19:08:44Z
- **Completed:** 2026-04-07T19:10:52Z
- **Tasks:** 2 completed (Task 3 is checkpoint - awaiting verification)
- **Files modified:** 2

## Accomplishments
- Tasks page shows pending suggestions above task list with priority badges, titles, and source excerpts
- Accept button creates todo and marks suggestion approved
- Dismiss button permanently hides suggestion
- Homepage Tasks tile shows "{count} new" badge when pending suggestions exist
- Task detail panel displays multi-source provenance for tasks mentioned in multiple places

## Task Commits

Each task was committed atomically:

1. **Task 1: Suggestions section on tasks page with approve/dismiss** - `deea726` (feat)
2. **Task 2: Suggestion count badge on homepage Tasks tile** - `513540b` (feat)
3. **Task 3: Visual verification of suggestion flow** - CHECKPOINT (awaiting user verification)

**Plan metadata:** (pending after checkpoint completion)

## Files Created/Modified
- `src/local_agent/pages/tasks.py` - Added _render_suggestions_section() function, integrated suggestions display above filter tabs, added multi-source provenance display in detail panel
- `src/local_agent/pages/home.py` - Added suggestion count badge to Tasks tile header

## Decisions Made

1. **Badge styling:** Used custom HTML badge (`<span style='...'>{count} new</span>`) instead of st.badge() for better visual control and consistency with existing design system
2. **Section visibility:** Suggestions section completely hidden when count = 0 rather than showing empty state (cleaner UX per UI-SPEC.md decisions)
3. **Multi-source implementation:** Used comma-separated source_doc_id values approach (simple implementation without new table)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - all tasks executed smoothly with no blocking issues.

## User Setup Required

None - no external service configuration required.

## Checkpoint Status

**Task 3 (Visual verification):** Awaiting user verification of suggestion flow after test data seeded.

Test suggestions inserted:
- "Review PR by Friday" (high priority, from Bob's email)
- "Update sprint board" (medium priority, from Sprint Planning doc)

User needs to verify:
1. Homepage Tasks tile shows "2 new" badge
2. Tasks page shows "Suggestions (2)" section above filter tabs
3. Each suggestion shows priority badge, title, and source excerpt
4. Accept creates todo and hides suggestion
5. Dismiss permanently hides suggestion
6. Badge count updates after actions
7. Suggestions section disappears when all suggestions are handled

## Next Phase Readiness

- Suggestion UI complete and ready for verification
- After verification passes, ready to proceed to Plan 08-04 (background task extraction)
- No blockers identified

---
*Phase: 08-agentic-behavior*
*Completed: 2026-04-07 (pending checkpoint verification)*
