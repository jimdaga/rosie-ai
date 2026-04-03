---
phase: 2
slug: knowledge-base-rag
status: draft
nyquist_compliant: false
wave_0_complete: false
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
| 02-01-01 | 01 | 0 | INGE-02 | unit | `pytest tests/test_gmail_parser.py::test_extract_gdocs_links -x` | ❌ W0 | ⬜ pending |
| 02-01-02 | 01 | 0 | INGE-02 | unit | `pytest tests/test_gmail_labels.py::test_fetch_gemini_notes -x` | ❌ W0 | ⬜ pending |
| 02-01-03 | 01 | 0 | INGE-03 | integration | `pytest tests/test_gdocs_client.py::test_fetch_document -x` | ❌ W0 | ⬜ pending |
| 02-01-04 | 01 | 0 | INGE-03 | unit | `pytest tests/test_gdocs_extractor.py::test_recursive_text_extraction -x` | ❌ W0 | ⬜ pending |
| 02-01-05 | 01 | 0 | INGE-06 | unit | `pytest tests/test_indexing_hasher.py::test_hash_content -x` | ❌ W0 | ⬜ pending |
| 02-01-06 | 01 | 0 | INGE-06 | unit | `pytest tests/test_indexing_hasher.py::test_filter_new_content -x` | ❌ W0 | ⬜ pending |
| 02-01-07 | 01 | 0 | QUER-02 | unit | `pytest tests/test_embeddings_chunker.py::test_recursive_split -x` | ❌ W0 | ⬜ pending |
| 02-01-08 | 01 | 0 | QUER-02 | integration | `pytest tests/test_embeddings_vectorstore.py::test_query_topn -x` | ❌ W0 | ⬜ pending |
| 02-01-09 | 01 | 0 | QUER-04 | unit | `pytest tests/test_embeddings_embedder.py::test_embed_text -x` | ❌ W0 | ⬜ pending |
| 02-01-10 | 01 | 0 | QUER-04 | integration | `pytest tests/test_embeddings_vectorstore.py::test_add_chunks -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_gmail_parser.py` — stubs for INGE-02 (link extraction, HTML parsing)
- [ ] `tests/test_gmail_labels.py` — stubs for INGE-02 (label-based queries)
- [ ] `tests/test_gdocs_client.py` — stubs for INGE-03 (Google Docs API fetching)
- [ ] `tests/test_gdocs_extractor.py` — stubs for INGE-03 (recursive text extraction)
- [ ] `tests/test_indexing_hasher.py` — stubs for INGE-06 (content hashing, deduplication)
- [ ] `tests/test_embeddings_chunker.py` — stubs for QUER-02 (text chunking)
- [ ] `tests/test_embeddings_embedder.py` — stubs for QUER-04 (embedding generation)
- [ ] `tests/test_embeddings_vectorstore.py` — stubs for QUER-02, QUER-04 (ChromaDB operations)
- [ ] Extend `tests/conftest.py` — shared fixtures: ChromaDB temp client, mock Google Docs responses

*Framework already installed (pytest 9.0.2 in pyproject.toml).*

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
