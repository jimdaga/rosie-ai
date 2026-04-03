---
phase: 1
slug: foundation-data-access
status: approved
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-03
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | pyproject.toml |
| **Quick run command** | `uv run pytest tests/ -x --tb=short` |
| **Full suite command** | `uv run pytest tests/ --cov=local_agent --cov-report=term-missing` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `uv run pytest tests/ -x --tb=short`
- **After every plan wave:** Run `uv run pytest tests/ --cov=local_agent --cov-report=term-missing`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 0 | N/A | setup | `uv run pytest tests/ -x` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | AUTH-01 | integration | `uv run pytest tests/test_auth.py::test_oauth_flow -x` | ❌ W0 | ⬜ pending |
| 01-02-02 | 02 | 1 | AUTH-02 | unit | `uv run pytest tests/test_auth.py::test_token_persistence -x` | ❌ W0 | ⬜ pending |
| 01-02-03 | 02 | 1 | AUTH-03 | unit | `uv run pytest tests/test_auth.py::test_token_refresh -x` | ❌ W0 | ⬜ pending |
| 01-03-01 | 03 | 1 | INGE-05 | unit | `uv run pytest tests/test_storage.py::test_message_insert -x` | ❌ W0 | ⬜ pending |
| 01-04-01 | 04 | 2 | INGE-01 | integration | `uv run pytest tests/test_gmail_sync.py::test_full_sync -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/conftest.py` — shared fixtures: mock Gmail service, temporary SQLite DB, mock credentials
- [ ] `tests/test_auth.py` — stubs for AUTH-01, AUTH-02, AUTH-03
- [ ] `tests/test_gmail_sync.py` — stubs for INGE-01
- [ ] `tests/test_storage.py` — stubs for INGE-05
- [ ] `pyproject.toml` — add `[tool.pytest.ini_options]` with `addopts = ["--import-mode=importlib"]`
- [ ] Framework install: `uv add --dev pytest pytest-mock pytest-cov`

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| OAuth2 browser consent flow | AUTH-01 | Requires browser interaction and real Google account | 1. Run `uv run python -m local_agent.auth` 2. Browser opens to Google consent screen 3. Approve access 4. Verify token.json created in ~/.local-agent/ |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
