---
phase: 6
slug: enhanced-task-management
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-06
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2+ |
| **Config file** | pyproject.toml ([tool.pytest.ini_options]) |
| **Quick run command** | `pytest tests/test_storage.py -x` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_storage.py -x`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Wave 0 Plan

**Plan 06-00** creates all test stubs before implementation begins:

- `tests/test_storage.py` -- 19 xfail stubs for schema migration, notes CRUD, update_todo, get_todo_by_id, get_source_url
- `tests/test_tasks_ui.py` -- 6 xfail stubs for side-panel layout, filter tabs, detail view, edit form, notes display, source provenance

All stubs use `@pytest.mark.xfail` so the test suite stays green. Implementation plans (01, 03) remove xfail markers as they implement the production code.

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-00-01 | 00 | 0 | TASK-02,03,04 | stub | `pytest tests/test_storage.py -x` | pending W0 | ⬜ pending |
| 06-00-02 | 00 | 0 | TASK-01,02,03,04 | stub | `pytest tests/test_tasks_ui.py -x` | pending W0 | ⬜ pending |
| 06-01-01 | 01 | 1 | TASK-03 | unit | `pytest tests/test_storage.py::test_add_note -x` | via W0 | ⬜ pending |
| 06-01-02 | 01 | 1 | TASK-03 | unit | `pytest tests/test_storage.py::test_list_notes -x` | via W0 | ⬜ pending |
| 06-01-03 | 01 | 1 | TASK-02 | unit | `pytest tests/test_storage.py::test_update_todo -x` | via W0 | ⬜ pending |
| 06-01-04 | 01 | 1 | TASK-02, TASK-04 | unit | `pytest tests/test_storage.py::test_get_todo_by_id -x` | via W0 | ⬜ pending |
| 06-01-05 | 01 | 1 | TASK-04 | unit | `pytest tests/test_storage.py::test_get_source_url -x` | via W0 | ⬜ pending |
| 06-01-06 | 01 | 1 | — | unit | `pytest tests/test_storage.py::test_schema_migration_v2 -x` | via W0 | ⬜ pending |
| 06-02-01 | 03 | 2 | TASK-01 | unit | `pytest tests/test_tasks_ui.py::test_side_panel_layout -x` | via W0 | ⬜ pending |
| 06-02-02 | 03 | 2 | TASK-01 | unit | `pytest tests/test_tasks_ui.py::test_filter_tabs -x` | via W0 | ⬜ pending |
| 06-02-03 | 03 | 2 | TASK-02 | unit | `pytest tests/test_tasks_ui.py::test_detail_view_display -x` | via W0 | ⬜ pending |
| 06-02-04 | 03 | 2 | TASK-02 | integration | `pytest tests/test_tasks_ui.py::test_edit_task_form -x` | via W0 | ⬜ pending |
| 06-02-05 | 03 | 2 | TASK-03 | unit | `pytest tests/test_tasks_ui.py::test_notes_display -x` | via W0 | ⬜ pending |
| 06-02-06 | 03 | 2 | TASK-04 | unit | `pytest tests/test_tasks_ui.py::test_source_provenance -x` | via W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| New tab opens for source links | TASK-04 | target="_blank" requires browser | Click AI-extracted source link, verify opens in new browser tab |
| Side-panel responsive layout | TASK-01 | Visual layout check | Resize browser window, verify columns adapt proportionally |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 10s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved (Wave 0 plan 06-00 created)
