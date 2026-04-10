---
phase: 10
slug: settings-foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-04-10
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 8.x |
| **Config file** | `pytest.ini` or `pyproject.toml` |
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
| 10-01-01 | 01 | 1 | SETT-01 | unit | `python -m pytest tests/test_encryption.py -v` | ❌ W0 | ⬜ pending |
| 10-01-02 | 01 | 1 | SETT-02 | unit | `python -m pytest tests/test_credentials.py -v` | ❌ W0 | ⬜ pending |
| 10-02-01 | 02 | 1 | SETT-03 | unit | `python -m pytest tests/test_settings_ui.py -v` | ❌ W0 | ⬜ pending |
| 10-02-02 | 02 | 1 | SETT-04 | integration | `python -m pytest tests/test_connection.py -v` | ❌ W0 | ⬜ pending |
| 10-02-03 | 02 | 1 | SETT-05 | unit | `python -m pytest tests/test_personality.py -v` | ❌ W0 | ⬜ pending |
| 10-02-04 | 02 | 1 | REPO-02 | unit | `python -c "import pathlib; assert pathlib.Path('.gitignore').exists()"` | ✅ | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_encryption.py` — stubs for SETT-01 (Fernet encryption/decryption)
- [ ] `tests/test_credentials.py` — stubs for SETT-02 (credential storage/retrieval)
- [ ] `tests/test_settings_ui.py` — stubs for SETT-03 (settings page navigation)
- [ ] `tests/test_connection.py` — stubs for SETT-04 (test connection endpoints)
- [ ] `tests/test_personality.py` — stubs for SETT-05 (Rosie personality config)
- [ ] `tests/conftest.py` — shared fixtures (temp DB, mock encryption key)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Settings tabs render correctly | SETT-03 | Streamlit UI visual check | Navigate to Settings, verify Jira/GitHub/General tabs visible |
| Toggle immediately affects sync | SETT-03 | Requires running sync daemon | Toggle integration off, verify daemon stops |
| Chat personality change reflected | SETT-05 | Requires Rosie chat interaction | Change personality, send message, verify tone |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
