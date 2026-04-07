---
phase: 7
slug: calendar-integration
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-06
---

# Phase 7 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pytest.ini or pyproject.toml |
| **Quick run command** | `python -m pytest tests/ -x -q --tb=short` |
| **Full suite command** | `python -m pytest tests/ -v --tb=long` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/ -x -q --tb=short`
- **After every plan wave:** Run `python -m pytest tests/ -v --tb=long`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 07-01-01 | 01 | 1 | CALC-01 | unit | `python -m pytest tests/test_calendar_sync.py -x` | ❌ W0 | ⬜ pending |
| 07-01-02 | 01 | 1 | CALC-01 | unit | `python -m pytest tests/test_calendar_sync.py -x` | ❌ W0 | ⬜ pending |
| 07-02-01 | 02 | 2 | CALC-02 | unit | `python -m pytest tests/test_calendar_tile.py -x` | ❌ W0 | ⬜ pending |
| 07-02-02 | 02 | 2 | CALC-03 | unit | `python -m pytest tests/test_calendar_linking.py -x` | ❌ W0 | ⬜ pending |
| 07-02-03 | 02 | 2 | CALC-04 | unit | `python -m pytest tests/test_calendar_chat.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_calendar_sync.py` — stubs for CALC-01 (sync, token invalidation, full re-sync)
- [ ] `tests/test_calendar_tile.py` — stubs for CALC-02 (upcoming events display)
- [ ] `tests/test_calendar_linking.py` — stubs for CALC-03 (task-event linking)
- [ ] `tests/test_calendar_chat.py` — stubs for CALC-04 (calendar chat queries)
- [ ] `tests/conftest.py` — shared fixtures (mock calendar API, test events)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| OAuth re-auth banner display | CALC-01 | Requires browser interaction for OAuth flow | 1. Revoke calendar scope 2. Load app 3. Verify banner appears |
| Weekly grid visual layout | CALC-02 | CSS visual rendering | 1. Load homepage 2. Verify calendar tile shows 7-column grid |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
