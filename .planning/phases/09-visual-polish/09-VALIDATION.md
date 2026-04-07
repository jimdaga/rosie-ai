---
phase: 9
slug: visual-polish
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-07
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 7.x |
| **Config file** | pyproject.toml |
| **Quick run command** | `python -m pytest tests/ -x -q --timeout=10` |
| **Full suite command** | `python -m pytest tests/ -v --timeout=30` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/ -x -q --timeout=10`
- **After every plan wave:** Run `python -m pytest tests/ -v --timeout=30`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 09-01-01 | 01 | 1 | UIDN-04 | unit | `python -m pytest tests/test_theme.py -x -q` | ❌ W0 | ⬜ pending |
| 09-01-02 | 01 | 1 | UIDN-04 | unit | `python -m pytest tests/test_theme.py -x -q` | ❌ W0 | ⬜ pending |
| 09-02-01 | 02 | 2 | UIDN-04 | unit | `python -m pytest tests/ -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_theme.py` — stubs for theme module CSS output, variable presence, function signatures
- [ ] Verify existing test infrastructure handles CSS string assertions

*Existing pytest infrastructure covers test execution; only theme-specific test file needed.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Visual appearance matches blue-slate palette | UIDN-04 | CSS renders in browser, not testable in pytest | Run `streamlit run src/local_agent/app.py`, verify colors match palette spec |
| Skeleton shimmer animation smoothness | UIDN-04 | Animation quality is visual | Trigger loading state, verify shimmer sweep is smooth (no jank) |
| Dark/light theme both polished | UIDN-04 | Theme switching is visual | Toggle Streamlit theme in settings, verify both modes look correct |
| Rosie mascot hover treatment | UIDN-04 | Hover interaction is visual | Hover over mascot, verify opacity transition |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
