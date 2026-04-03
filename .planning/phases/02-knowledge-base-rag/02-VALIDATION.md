---
phase: 2
slug: knowledge-base-rag
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-04-03
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 |
| **Config file** | pyproject.toml (tool.pytest.ini_options) |
| **Quick run command** | `pytest tests/ -x` |
| **Full suite command** | `pytest tests/ --cov=src/local_agent --cov-report=term-missing` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `pytest tests/ -x`
- **After every plan wave:** Run `pytest tests/ --cov=src/local_agent --cov-report=term-missing`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 15 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | INGE-02 | unit | `pytest tests/test_gmail_parser.py::test_extract_gdocs_links -x` | TDD (created in task) | ⬜ pending |
| 02-01-02 | 01 | 1 | INGE-02 | unit | `pytest tests/test_gmail_labels.py::test_fetch_gemini_notes -x` | TDD (created in task) | ⬜ pending |
| 02-01-03 | 01 | 1 | INGE-03 | integration | `pytest tests/test_gdocs_client.py::test_fetch_document -x` | TDD (created in task) | ⬜ pending |
| 02-01-04 | 01 | 1 | INGE-03 | unit | `pytest tests/test_gdocs_extractor.py::test_recursive_text_extraction -x` | TDD (created in task) | ⬜ pending |
| 02-01-05 | 02 | 1 | QUER-02 | unit | `pytest tests/test_embeddings_chunker.py::test_recursive_split -x` | TDD (created in task) | ⬜ pending |
| 02-01-06 | 02 | 1 | QUER-04 | unit | `pytest tests/test_embeddings_embedder.py::test_embed_text -x` | TDD (created in task) | ⬜ pending |
| 02-01-07 | 02 | 1 | QUER-02, QUER-04 | integration | `pytest tests/test_embeddings_vectorstore.py -x` | TDD (created in task) | ⬜ pending |
| 02-01-08 | 03 | 2 | INGE-06 | unit | `pytest tests/test_indexing_hasher.py -x` | TDD (created in task) | ⬜ pending |
| 02-01-09 | 03 | 2 | INGE-06 | integration | `pytest tests/test_indexing_orchestrator.py -x` | TDD (created in task) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

All test files are created inline by TDD tasks (tests written first, then implementation). No separate Wave 0 test stub creation needed.

- [x] Framework: pytest 9.0.2 already installed (pyproject.toml)
- [ ] Extend `tests/conftest.py` — shared fixtures: ChromaDB temp client, mock Google Docs responses (created during first TDD task that needs them)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Google Docs API auth flow | INGE-03 | Requires real OAuth credentials | Run `python -m local_agent.gdocs --test-auth` with valid credentials |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 15s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
