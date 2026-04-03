---
phase: 02-knowledge-base-rag
plan: 01
subsystem: gmail-gdocs-ingestion
tags: [gmail-api, google-docs-api, html-parsing, text-extraction]
dependency_graph:
  requires: [oauth2-credentials, gmail-client, database-schema]
  provides: [gemini-notes-fetcher, gdocs-content-extractor, html-link-parser]
  affects: [knowledge-base-ingestion]
tech_stack:
  added: [beautifulsoup4, lxml]
  patterns: [label-based-querying, recursive-text-extraction, multipart-html-parsing]
key_files:
  created:
    - src/local_agent/gmail/labels.py
    - src/local_agent/gmail/parser.py
    - src/local_agent/gdocs/__init__.py
    - src/local_agent/gdocs/client.py
    - src/local_agent/gdocs/extractor.py
    - tests/test_gmail_labels.py
    - tests/test_gmail_parser.py
    - tests/test_gdocs_client.py
    - tests/test_gdocs_extractor.py
  modified:
    - pyproject.toml
    - tests/conftest.py
decisions:
  - decision: Use BeautifulSoup with lxml parser for HTML extraction
    rationale: Robust handling of nested multipart email structures, better than regex
    alternatives: [regex, html.parser]
  - decision: Return None (not raise) on 403/404 Google Docs errors
    rationale: Permission errors are expected for shared docs, should log and continue
    impact: Downstream code must handle None returns
  - decision: Split on flexible heading patterns (Transcript, Full Transcript, Recording)
    rationale: Gemini uses varied heading styles across meeting notes
    impact: More robust boundary detection for summary/transcript splitting
metrics:
  duration_min: 4
  completed_date: "2026-04-03T19:12:35Z"
  tasks: 2
  tests_added: 26
  files_created: 9
  files_modified: 2
---

# Phase 02 Plan 01: Gemini Meeting Note Detection Summary

**One-liner:** Gmail label querying with HTML link extraction and recursive Google Docs text extraction supporting summary/transcript splitting.

## What Was Built

Implemented complete pipeline for discovering Gemini-generated meeting notes via Gmail labels, extracting Google Docs links from HTML emails, and fetching full document content with automatic summary/transcript separation.

### Core Capabilities

1. **Gmail Label Querying** (`labels.py`)
   - Query messages with 'Gemini' label via Gmail API
   - Handle missing labels gracefully (log warning, return empty list)
   - Pagination support for large result sets
   - Retry logic on 429/5xx errors

2. **HTML Email Parser** (`parser.py`)
   - Extract HTML body from multipart and nested email structures
   - Base64url decoding of Gmail payload data
   - Extract Google Docs links with filtering (documents only, no sheets/slides)
   - Deduplication of URLs while preserving order

3. **Google Docs API Client** (`gdocs/client.py`)
   - Build Docs API service from OAuth credentials
   - Fetch documents with retry on rate limiting
   - Extract document IDs from Google Docs URLs via regex
   - Graceful handling of 403/404 errors (log and return None, no exceptions)

4. **Text Extractor** (`gdocs/extractor.py`)
   - Recursive extraction from paragraphs, tables, and TOC elements
   - Handles deeply nested table cells
   - Summary/transcript splitting on flexible heading patterns
   - Case-insensitive boundary detection ("Transcript", "Full Transcript", "Recording")

## Implementation Details

### Task 1: Gmail Label Querying and HTML Parser
**Duration:** ~2 minutes  
**Commit:** 1ffe17e  
**Tests:** 12 (3 labels, 9 parser)

- Added `beautifulsoup4` and `lxml` dependencies
- Implemented `fetch_gemini_notes()` with label lookup and pagination
- Implemented `extract_html_body()` with recursive multipart support
- Implemented `extract_gdocs_links()` filtering for documents only
- Test fixtures for Gemini emails and sample payloads

### Task 2: Google Docs API Client and Text Extractor
**Duration:** ~2 minutes  
**Commit:** 8f68843  
**Tests:** 14 (5 client, 9 extractor)

- Created `gdocs` package with client and extractor modules
- Implemented `build_docs_service()` and `fetch_document()` with retry
- Implemented `extract_doc_id_from_url()` for URL parsing
- Implemented `extract_text_from_doc()` with recursive structure handling
- Implemented `split_summary_transcript()` with flexible heading detection
- Test fixtures for Google Docs API responses and table structures

## Verification Results

```bash
uv run pytest tests/test_gmail_parser.py tests/test_gmail_labels.py \
             tests/test_gdocs_client.py tests/test_gdocs_extractor.py -x -v
```

**Result:** ✅ 26 passed in 0.50s

All tests use mocked API services - zero real API calls made.

## Deviations from Plan

None - plan executed exactly as written. All acceptance criteria met.

## Key Decisions

1. **HTML Parser Library Selection**
   - Chose BeautifulSoup with lxml parser over regex for HTML link extraction
   - Provides robust handling of nested multipart structures
   - More maintainable than complex regex patterns

2. **Error Handling Strategy**
   - Return None (not raise exceptions) on 403/404 Google Docs errors
   - Permission errors are expected for shared documents
   - Allows downstream code to continue processing other documents
   - All errors logged with structlog for observability

3. **Heading Boundary Detection**
   - Support multiple heading patterns: "Transcript", "Full Transcript", "Recording"
   - Case-insensitive matching with regex multiline mode
   - Gemini uses varied heading styles across different meeting types
   - More robust than exact string matching

## Integration Points

### Inputs (Depends On)
- OAuth2 credentials from `auth/oauth.py`
- Gmail API service from `gmail/client.py`
- Existing retry predicate `should_retry_http_error`

### Outputs (Provides)
- `fetch_gemini_notes(service)` → List of message dicts with Gemini label
- `extract_html_body(message)` → HTML content from email payload
- `extract_gdocs_links(html)` → List of Google Docs URLs
- `fetch_document(service, doc_id)` → Document dict or None
- `extract_text_from_doc(doc)` → Full document text
- `split_summary_transcript(text)` → (summary, transcript) tuple

### Downstream Consumers
- Knowledge base ingestion pipeline (Phase 02 Plan 02)
- Document chunking for embeddings
- RAG query context retrieval

## Test Coverage

### Gmail Label Tests (3)
- ✅ Returns messages when Gemini label exists
- ✅ Returns empty list when label not found
- ✅ Handles pagination with nextPageToken

### Gmail Parser Tests (9)
- ✅ Extracts HTML from multipart messages
- ✅ Extracts HTML from simple (non-multipart) messages
- ✅ Handles nested multipart structures
- ✅ Returns None when no HTML part found
- ✅ Finds Google Docs document URLs
- ✅ Ignores spreadsheets and presentations
- ✅ Returns empty list for HTML with no links
- ✅ Deduplicates URLs

### Google Docs Client Tests (5)
- ✅ Builds Docs API service from credentials
- ✅ Fetches document for valid doc ID
- ✅ Returns None on 403 permission errors
- ✅ Returns None on 404 not found errors
- ✅ Extracts document ID from various URL formats

### Google Docs Extractor Tests (9)
- ✅ Extracts text from paragraphs
- ✅ Extracts text from nested table cells
- ✅ Handles mixed paragraph and table structures
- ✅ Returns empty string for empty documents
- ✅ Splits on "Transcript" heading
- ✅ Splits on "Full Transcript" heading
- ✅ Splits on "Recording" heading
- ✅ Case-insensitive heading matching
- ✅ Returns full text as summary when no boundary found

## Files Created

### Production Code
1. `src/local_agent/gmail/labels.py` - Gmail label querying with pagination
2. `src/local_agent/gmail/parser.py` - HTML parsing and link extraction
3. `src/local_agent/gdocs/__init__.py` - Package marker
4. `src/local_agent/gdocs/client.py` - Google Docs API client with retry
5. `src/local_agent/gdocs/extractor.py` - Recursive text extraction

### Test Code
6. `tests/test_gmail_labels.py` - Label querying tests
7. `tests/test_gmail_parser.py` - HTML parser tests
8. `tests/test_gdocs_client.py` - Docs client tests
9. `tests/test_gdocs_extractor.py` - Text extractor tests

### Modified Files
- `pyproject.toml` - Added beautifulsoup4 and lxml dependencies
- `tests/conftest.py` - Added fixtures for Gemini emails and Google Docs responses

## Next Steps

**Phase 02 Plan 02:** Document chunking and embedding generation
- Use `fetch_gemini_notes()` to get message IDs
- Use `extract_html_body()` and `extract_gdocs_links()` to find documents
- Use `fetch_document()` and `extract_text_from_doc()` to get content
- Chunk summary and transcript separately
- Generate embeddings and store in ChromaDB

## Self-Check: PASSED

✅ All created files exist:
- src/local_agent/gmail/labels.py
- src/local_agent/gmail/parser.py
- src/local_agent/gdocs/__init__.py
- src/local_agent/gdocs/client.py
- src/local_agent/gdocs/extractor.py
- tests/test_gmail_labels.py
- tests/test_gmail_parser.py
- tests/test_gdocs_client.py
- tests/test_gdocs_extractor.py

✅ All commits exist:
- 1ffe17e (Task 1: Gmail label querying and HTML parser)
- 8f68843 (Task 2: Google Docs API client and text extractor)

✅ All tests pass: 26/26
