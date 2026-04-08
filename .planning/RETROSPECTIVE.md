# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v2.0 — Agentic UI

**Shipped:** 2026-04-08
**Phases:** 5 | **Plans:** 15

### What Was Built
- Multi-page Streamlit app with tile-based dashboard (Chat, Tasks, Calendar tiles)
- Enhanced task management with side-panel detail view, notes timeline, source provenance
- Google Calendar integration with incremental sync, weekly grid view, 4 chat tools, task-event linking
- Agentic behavior: proactive task suggestions from emails with approve/dismiss workflow
- Distinctive blue-slate visual theme with centralized CSS, custom logo, animated loading states

### What Worked
- Phase dependency chain (5→6→7→8→9) was well-ordered — each phase built cleanly on the previous
- Schema versioning with PRAGMA user_version made migrations idempotent and reliable (v1→v4)
- OAuth scope upgrade pattern gracefully handled existing users without calendar scope
- Research phases before planning caught critical pitfalls (agentic loop limits, calendar sync patterns)
- YOLO mode with parallel agents kept velocity high — 15 plans completed in ~2 days

### What Was Inefficient
- SUMMARY frontmatter tracking gaps across 3 phases (5, 7, 8) — requirements_completed not consistently listed
- Phase 8 Nyquist validation was partial — wave_0 never fully completed
- Some UI test stubs in Phase 6 were too tightly coupled to function structure (3/6 XFAIL)

### Patterns Established
- Schema versioning with PRAGMA user_version for all SQLite migrations
- Deferred imports in tests to prevent ImportError during collection
- Source inspection (inspect.getsource) for UI testing without Streamlit server
- Claude tool confirmation pattern for destructive actions
- Post-sync hooks pattern for daemon extensibility
- CSS-styled HTML logo over PIL generation
- Session state defaults per-page for direct URL navigation

### Key Lessons
1. Research phases pay off: Calendar sync and agentic loop guardrails both had non-obvious pitfalls that research surfaced before implementation
2. UI test patterns need to be structural, not tied to specific function names — use capability checks, not source inspection
3. SUMMARY frontmatter discipline matters for audit — automate or enforce requirements_completed field

### Cost Observations
- Model mix: ~70% sonnet (execution), ~20% opus (planning/review), ~10% haiku (suggestion extraction)
- Notable: 15 plans in ~2 days with consistent 3-4 min/plan velocity

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Phases | Plans | Key Change |
|-----------|--------|-------|------------|
| v1.0 MVP | 4 | 10 | Established GSD workflow, first full pipeline |
| v2.0 Agentic UI | 5 | 15 | Added research phases, parallel agents, YOLO mode |

### Top Lessons (Verified Across Milestones)

1. Schema versioning from day one prevents painful retroactive migrations
2. Research before planning catches pitfalls that save hours of rework
3. Audit before milestone completion catches documentation gaps early
