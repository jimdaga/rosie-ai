---
phase: 01-foundation-data-access
plan: 02
subsystem: auth, gmail
tags: [oauth2, gmail-api, google-workspace, tenacity, structlog, cli, tdd, incremental-sync]

# Dependency graph
requires:
  - phase: 01-foundation-data-access
    provides: "SQLite storage layer with messages and sync_state tables (Plan 01)"
provides:
  - "OAuth2 desktop flow with token persistence and auto-refresh"
  - "Gmail API client with retry logic on rate limiting"
  - "Full sync pipeline fetching last 30 days of messages"
  - "Incremental sync using historyId for efficient updates"
  - "CLI entry point with auth and sync subcommands"
  - "33 passing tests covering auth, Gmail, and storage"
affects: [02-embeddings-rag, 03-cli-chat, 04-production-ready]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "OAuth2 desktop flow: load token -> refresh if expired -> browser flow if new"
    - "Retry with tenacity: exponential backoff on HTTP 429/5xx, max 5 attempts"
    - "Gmail incremental sync: historyId tracking with fallback to full sync on 404"
    - "Gmail message parsing: base64url decode, multipart text/plain extraction"
    - "CLI with argparse subparsers and dotenv configuration"

key-files:
  created:
    - src/local_agent/auth/oauth.py
    - src/local_agent/gmail/client.py
    - src/local_agent/gmail/sync.py
    - src/local_agent/cli.py
    - tests/test_auth.py
    - tests/test_gmail_sync.py
  modified:
    - tests/conftest.py
    - pyproject.toml
    - .gitignore

key-decisions:
  - "Retry only on HTTP 429/5xx using custom predicate (not all HttpError)"
  - "Return -1 from incremental_sync on 404 to signal full_sync fallback"
  - "Parse dates with email.utils.parsedate_to_datetime for RFC 2822 compatibility"
  - "CLI uses dotenv for config: GOOGLE_CLIENT_SECRETS_PATH, LOCAL_AGENT_DATA_DIR"

patterns-established:
  - "Pattern 1: OAuth token lifecycle - load from disk, refresh if expired, browser flow for new auth, save after any successful auth"
  - "Pattern 2: Gmail sync router - sync_messages() checks sync_state for historyId, delegates to incremental or full sync"
  - "Pattern 3: Retry decorator on API calls - tenacity with exponential backoff, custom predicate for retriable errors"
  - "Pattern 4: TDD with separate RED/GREEN commits per task"

requirements-completed: [AUTH-01, AUTH-02, AUTH-03, INGE-01]

# Metrics
duration: 5min
completed: 2026-04-03
---

# Phase 01 Plan 02: OAuth2 Authentication & Gmail Sync Summary

**OAuth2 desktop flow with token persistence/refresh, Gmail full and incremental sync via historyId, CLI entry point with auth and sync commands**

## Performance

- **Duration:** ~5 minutes (automated tasks) + human verification
- **Started:** 2026-04-03T14:52:45Z
- **Completed:** 2026-04-03T17:10:50Z
- **Tasks:** 3 (2 auto + 1 human-verify checkpoint)
- **Files modified:** 9

## Accomplishments
- Implemented OAuth2 authentication with three code paths: load existing token, refresh expired token, browser flow for new auth
- Built Gmail API client with retry logic (exponential backoff on 429/5xx) and message payload parsing (multipart, base64url decode)
- Created full sync pipeline (last 30 days with pagination) and incremental sync (historyId-based with 404 fallback)
- Wired CLI with `local-agent auth` and `local-agent sync --days N` subcommands
- 33 comprehensive tests pass (8 auth + 12 Gmail + 13 storage) without any real Google API calls
- User verified end-to-end flow with real Google Workspace credentials

## Task Commits

Each task was committed atomically:

1. **Task 1: OAuth2 authentication with token persistence** - `eced61f` (test - RED), `cf51210` (feat - GREEN)
2. **Task 2: Gmail client and sync pipeline** - `d282a33` (test - RED), `60abb92` (feat - GREEN)
3. **Task 3: End-to-end verification** - Human-verified (approved)

**Plan metadata:** [to be committed after state updates]

_Note: TDD tasks have multiple commits (RED -> GREEN phases)_

## Files Created/Modified

**Created:**
- `src/local_agent/auth/oauth.py` - OAuth2 flow with token persistence, refresh, and browser fallback
- `src/local_agent/gmail/client.py` - Gmail API wrapper with retry, message parsing, base64 decoding
- `src/local_agent/gmail/sync.py` - Full sync, incremental sync, and sync router logic
- `src/local_agent/cli.py` - CLI entry point with auth and sync subcommands
- `tests/test_auth.py` - 8 tests covering all OAuth code paths
- `tests/test_gmail_sync.py` - 12 tests covering Gmail client, sync, and retry

**Modified:**
- `tests/conftest.py` - Added auth fixtures (mock_credentials, tmp_token_path, tmp_secrets_path) and Gmail fixtures (mock_gmail_service, sample_message_payload)
- `pyproject.toml` - Updated CLI entry point to `local_agent.cli:main`
- `.gitignore` - Added README.md stub exclusion

## Decisions Made

**1. Custom retry predicate for tenacity**
- Only retry on HTTP 429 (rate limit) and 5xx (server errors), not on 4xx auth/client errors
- Prevents masking real errors (expired tokens, invalid requests)

**2. Return -1 sentinel from incremental_sync on 404**
- Simple signal to sync_messages() to fall back to full_sync
- Avoids exceptions for expected flow control

**3. Email date parsing with email.utils.parsedate_to_datetime**
- Handles RFC 2822 date format natively (timezone-aware)
- Converts to Unix timestamp for SQLite storage

**4. dotenv-based configuration**
- GOOGLE_CLIENT_SECRETS_PATH defaults to `credentials.json` in project root
- LOCAL_AGENT_DATA_DIR defaults to `~/.local-agent/data`

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed mock to_json return type in test_get_credentials_refreshes_expired_token**
- **Found during:** Task 1 GREEN phase
- **Issue:** MagicMock's `to_json()` returned a MagicMock instead of a string, causing TypeError on `write_text()`
- **Fix:** Added explicit `to_json.return_value = json.dumps({...})` to the expired_creds mock
- **Files modified:** tests/test_auth.py
- **Committed in:** cf51210

---

**Total deviations:** 1 auto-fixed (1 bug in test)
**Impact on plan:** Minor test fixture correction. No scope creep.

## Issues Encountered

None - implementation followed the plan closely with detailed code examples provided.

## User Setup Required

**External services require manual configuration:**
- **GCP Project:** Create a project and enable the Gmail API
- **OAuth Credentials:** Create OAuth 2.0 Desktop App credentials, download client secrets JSON
- **Configuration:** Place `credentials.json` in project root or set `GOOGLE_CLIENT_SECRETS_PATH` in `.env`

## Next Phase Readiness

**Phase 01 complete!** Ready for Phase 02 (Knowledge Base & RAG):
- OAuth authentication working with token persistence
- Gmail messages fetched and stored in SQLite with full and incremental sync
- Storage layer provides message retrieval by ID and thread
- CLI entry point established for adding future commands

**Blockers:** None
**Concerns:** None - foundation is solid with comprehensive test coverage

## Self-Check: PASSED

All created files verified to exist:
- src/local_agent/auth/oauth.py
- src/local_agent/gmail/client.py
- src/local_agent/gmail/sync.py
- src/local_agent/cli.py
- tests/test_auth.py
- tests/test_gmail_sync.py
- tests/conftest.py
- pyproject.toml

All commits verified:
- eced61f (Task 1 RED)
- cf51210 (Task 1 GREEN)
- d282a33 (Task 2 RED)
- 60abb92 (Task 2 GREEN)
- f7025c9 (chore: gitignore)

---
*Phase: 01-foundation-data-access*
*Completed: 2026-04-03*
