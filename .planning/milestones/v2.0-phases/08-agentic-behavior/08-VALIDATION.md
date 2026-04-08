---
phase: 8
slug: agentic-behavior
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-07
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2+ |
| **Config file** | pyproject.toml (testpaths = ["tests"]) |
| **Quick run command** | `pytest tests/test_suggestions.py tests/test_email_suggestions.py tests/test_engine_guardrails.py -x` |
| **Full suite command** | `pytest tests/ -v` |
| **Estimated runtime** | ~30 seconds (quick), ~2 minutes (full) |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_suggestions.py tests/test_email_suggestions.py tests/test_engine_guardrails.py -x`
- **After every plan wave:** Run `pytest tests/ -v`
- **Before `/gsd:verify-work`:** Full suite must be green + manual UI check
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 08-01-01 | 01 | 0 | AGNT-01 | unit | `pytest tests/test_email_suggestions.py -x` | ❌ W0 | ⬜ pending |
| 08-01-02 | 01 | 0 | AGNT-01 | unit | `pytest tests/test_deduplication.py -x` | ❌ W0 | ⬜ pending |
| 08-01-03 | 01 | 0 | AGNT-01 | unit | `pytest tests/test_suggestions.py -x` | ❌ W0 | ⬜ pending |
| 08-01-04 | 01 | 0 | Safety | unit | `pytest tests/test_engine_guardrails.py -x` | ❌ W0 | ⬜ pending |
| 08-xx-xx | xx | 1 | AGNT-01 | unit | `pytest tests/test_email_suggestions.py::test_extract_high_confidence -x` | ❌ W0 | ⬜ pending |
| 08-xx-xx | xx | 1 | AGNT-01 | unit | `pytest tests/test_deduplication.py::test_duplicate_detection -x` | ❌ W0 | ⬜ pending |
| 08-xx-xx | xx | 2 | AGNT-02 | unit | `pytest tests/test_query_engine.py::test_calendar_tools -x` | ✅ | ⬜ pending |
| 08-xx-xx | xx | 2 | AGNT-03 | unit | `pytest tests/test_storage.py::test_provenance_columns -x` | ✅ | ⬜ pending |
| 08-xx-xx | xx | 2 | AGNT-03 | UI | Manual: Check tasks page for badge rendering | ❌ W0 | ⬜ pending |
| 08-xx-xx | xx | 1 | Safety | unit | `pytest tests/test_engine_guardrails.py::test_max_turns_limit -x` | ❌ W0 | ⬜ pending |
| 08-xx-xx | xx | 1 | Safety | unit | `pytest tests/test_engine_guardrails.py::test_token_budget -x` | ❌ W0 | ⬜ pending |
| 08-xx-xx | xx | 1 | Safety | unit | `pytest tests/test_email_suggestions.py::test_extraction_timeout -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_email_suggestions.py` — stubs for AGNT-01 (email extraction, confidence threshold, timeout)
- [ ] `tests/test_deduplication.py` — stubs for AGNT-01 (fuzzy matching with difflib, threshold validation)
- [ ] `tests/test_suggestions.py` — stubs for AGNT-01 (CRUD lifecycle, approve/dismiss flow)
- [ ] `tests/test_engine_guardrails.py` — stubs for Safety (max turns, token budget, graceful stop)
- [ ] Manual test plan for AGNT-03 UI verification (badge rendering, multi-source display)
- [ ] Verify existing `tests/test_query_engine.py` covers calendar tools (AGNT-02)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Suggestion badges render on homepage tiles | AGNT-01 | Streamlit visual rendering | Navigate to homepage, verify "New suggestions" badge appears on Tasks tile |
| Source excerpt displays in suggestion card | AGNT-01 | Visual layout verification | Create suggestion from email, verify source quote shown |
| Approve/dismiss buttons work inline | AGNT-01 | Streamlit widget interaction | Click Approve on a suggestion, verify task created; click Dismiss, verify suggestion hidden |
| Multi-source badges on tasks | AGNT-03 | Visual badge rendering | Create task linked to email + calendar event, verify primary + secondary badges |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
