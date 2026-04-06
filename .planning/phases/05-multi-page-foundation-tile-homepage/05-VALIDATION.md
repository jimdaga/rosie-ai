---
phase: 5
slug: multi-page-foundation-tile-homepage
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-06
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 |
| **Config file** | none — Wave 0 installs |
| **Quick run command** | `pytest tests/test_home_page.py -x` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_home_page.py -x`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 05-01-01 | 01 | 0 | UIDN-01 | unit | `pytest tests/test_home_page.py::test_homepage_tiles_rendered -x` | ❌ W0 | ⬜ pending |
| 05-01-02 | 01 | 0 | UIDN-01 | unit | `pytest tests/test_home_page.py::test_tiles_content -x` | ❌ W0 | ⬜ pending |
| 05-01-03 | 01 | 0 | UIDN-02 | unit | `pytest tests/test_home_page.py::test_tiles_use_columns -x` | ❌ W0 | ⬜ pending |
| 05-01-04 | 01 | 0 | UIDN-03 | unit | `pytest tests/test_navigation.py::test_navigation_pages -x` | ❌ W0 | ⬜ pending |
| 05-01-05 | 01 | 0 | UIDN-03 | integration | `pytest tests/test_navigation.py::test_all_page_functions_importable -x` | ❌ W0 | ⬜ pending |
| 05-01-06 | 01 | 0 | UIDN-03 | unit | `pytest tests/test_navigation.py::test_session_state_messages_persist -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_home_page.py` — stubs for UIDN-01, UIDN-02 (tile layout and content); created in Plan 02 Task 1
- [ ] `tests/test_navigation.py` — stubs for UIDN-03 (multi-page navigation setup and session state persistence); created in Plan 01 Task 2
- [ ] `tests/conftest.py` updates — add fixtures for AppTest with mocked DB/vector store; created in Plan 01 Task 2

*Note: Session state persistence testing (UIDN-03) is covered by `tests/test_navigation.py::test_session_state_messages_persist` — no separate `test_session_state.py` needed.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Tiles stack vertically on narrow screens | UIDN-02 | AppTest has no screen width simulation | Resize browser to <768px width, verify Chat tile appears above Tasks tile |
| Page transitions feel instant | UIDN-03 | Subjective latency check | Navigate between all 4 pages, verify no loading spinners or delays |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 5s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved
