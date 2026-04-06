---
phase: 6
slug: enhanced-task-management
status: draft
nyquist_compliant: false
wave_0_complete: false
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

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 0 | TASK-03 | unit | `pytest tests/test_storage.py::test_add_note -x` | ❌ W0 | ⬜ pending |
| 06-01-02 | 01 | 0 | TASK-03 | unit | `pytest tests/test_storage.py::test_list_notes -x` | ❌ W0 | ⬜ pending |
| 06-01-03 | 01 | 0 | TASK-02 | unit | `pytest tests/test_storage.py::test_update_todo -x` | ❌ W0 | ⬜ pending |
| 06-01-04 | 01 | 0 | TASK-02, TASK-04 | unit | `pytest tests/test_storage.py::test_get_todo_by_id -x` | ❌ W0 | ⬜ pending |
| 06-01-05 | 01 | 0 | TASK-04 | unit | `pytest tests/test_storage.py::test_get_source_url -x` | ❌ W0 | ⬜ pending |
| 06-01-06 | 01 | 0 | — | unit | `pytest tests/test_storage.py::test_schema_migration_v2 -x` | ❌ W0 | ⬜ pending |
| 06-02-01 | 02 | 1 | TASK-01 | unit | `pytest tests/test_tasks_ui.py::test_side_panel_layout -x` | ❌ W0 | ⬜ pending |
| 06-02-02 | 02 | 1 | TASK-01 | unit | `pytest tests/test_tasks_ui.py::test_filter_tabs -x` | ❌ W0 | ⬜ pending |
| 06-02-03 | 02 | 1 | TASK-02 | unit | `pytest tests/test_tasks_ui.py::test_detail_view_display -x` | ❌ W0 | ⬜ pending |
| 06-02-04 | 02 | 1 | TASK-02 | integration | `pytest tests/test_tasks_ui.py::test_edit_task_form -x` | ❌ W0 | ⬜ pending |
| 06-02-05 | 02 | 1 | TASK-03 | unit | `pytest tests/test_tasks_ui.py::test_notes_display -x` | ❌ W0 | ⬜ pending |
| 06-02-06 | 02 | 1 | TASK-04 | unit | `pytest tests/test_tasks_ui.py::test_source_provenance -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_storage.py` — add stubs for note CRUD, update_todo, get_todo_by_id, get_source_url, schema migration
- [ ] `tests/test_tasks_ui.py` — NEW FILE: stubs for side-panel layout, filter tabs, detail view, edit form, notes display, source provenance
- [ ] Extend `tests/conftest.py` — add note fixtures if needed
- [ ] Framework already present: pytest in pyproject.toml

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| New tab opens for source links | TASK-04 | target="_blank" requires browser | Click AI-extracted source link, verify opens in new browser tab |
| Side-panel responsive layout | TASK-01 | Visual layout check | Resize browser window, verify columns adapt proportionally |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
