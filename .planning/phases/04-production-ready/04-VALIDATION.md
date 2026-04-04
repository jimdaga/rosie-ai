---
phase: 4
slug: production-ready
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-03
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pyproject.toml |
| **Quick run command** | `python -m pytest tests/ -x -q` |
| **Full suite command** | `python -m pytest tests/ -v` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/ -x -q`
- **After every plan wave:** Run `python -m pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 04-01-01 | 01 | 1 | INGE-04 | unit | `python -m pytest tests/test_sync_daemon.py -x -q` | ❌ W0 | ⬜ pending |
| 04-01-02 | 01 | 1 | INGE-04 | unit | `python -m pytest tests/test_sync_daemon.py -x -q` | ❌ W0 | ⬜ pending |
| 04-01-03 | 01 | 1 | INGE-04 | unit | `python -m pytest tests/test_sync_daemon.py -x -q` | ❌ W0 | ⬜ pending |
| 04-02-01 | 02 | 2 | INGE-04 | manual | N/A — UI verification | N/A | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_sync_daemon.py` — stubs for INGE-04 (background sync, backoff, thread safety)
- [ ] `tests/conftest.py` — shared fixtures (mock Gmail/Docs API clients, test DB)

*Existing pytest infrastructure from prior phases covers framework install.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Data freshness indicator shows "Last synced: X ago" | INGE-04 | Streamlit UI rendering | 1. Start app 2. Wait for sync cycle 3. Verify sidebar shows relative time |
| Warning banner appears when data > 10min stale | INGE-04 | Visual UI state | 1. Start app 2. Stop background sync 3. Wait 10min 4. Verify warning banner |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
