---
phase: 3
slug: query-interfaces
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-03
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 |
| **Config file** | pyproject.toml (existing `[tool.pytest.ini_options]`) |
| **Quick run command** | `pytest tests/test_query_engine.py -x` |
| **Full suite command** | `pytest --cov=local_agent` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/test_query_engine.py -x`
- **After every plan wave:** Run `pytest tests/test_query_engine.py tests/test_cli_chat.py`
- **Before `/gsd:verify-work`:** Full suite must be green + manual Streamlit UI test
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 1 | QUER-01 | integration | `pytest tests/test_query_engine.py::test_query_with_retrieval -x` | ❌ W0 | ⬜ pending |
| 03-01-02 | 01 | 1 | QUER-03 | unit | `pytest tests/test_query_engine.py::test_claude_api_integration -x` | ❌ W0 | ⬜ pending |
| 03-01-03 | 01 | 1 | QUER-05 | integration | `pytest tests/test_query_engine.py::test_team_question -x` | ❌ W0 | ⬜ pending |
| 03-02-01 | 02 | 1 | INTF-01 | integration | `pytest tests/test_cli_chat.py::test_chat_repl -x` | ❌ W0 | ⬜ pending |
| 03-03-01 | 03 | 1 | INTF-02 | manual-only | Manual: `streamlit run src/local_agent/app.py` + browser test | N/A (UI) | ⬜ pending |
| 03-01-04 | 01 | 1 | INTF-03 | unit | `pytest tests/test_query_engine.py::test_shared_backend -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_query_engine.py` — stubs for QUER-01, QUER-03, QUER-05, INTF-03
- [ ] `tests/test_cli_chat.py` — stubs for INTF-01
- [ ] `tests/conftest.py` — add mock_anthropic_client, mock_query_engine fixtures

*Existing pytest infrastructure covers framework install.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Web UI chat works with streaming | INTF-02 | Streamlit UI requires browser interaction | 1. Run `streamlit run src/local_agent/app.py` 2. Open browser 3. Type question 4. Verify streaming response appears 5. Verify source attribution links |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
