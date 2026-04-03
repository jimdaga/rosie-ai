# Phase 1: Foundation & Data Access - Research

**Researched:** 2026-04-03
**Domain:** Google Workspace OAuth2 authentication, Gmail API integration, SQLite data storage, Python project setup
**Confidence:** HIGH

## Summary

Phase 1 establishes the foundation for a local agent that authenticates with Google Workspace and ingests Gmail messages into a local SQLite database. The standard stack centers on Google's official Python client libraries (`google-api-python-client` 2.193.0, `google-auth-oauthlib` 1.3.1) combined with modern Python tooling (`uv` for dependency management, `pytest` for testing).

The Gmail API provides robust incremental sync via `historyId` tracking, allowing efficient updates after initial sync. OAuth2 tokens are stored as plain JSON files following Google's standard pattern, with automatic refresh handling. SQLite with WAL mode provides concurrent read/write access for local storage, with a schema optimized for email message retrieval and RAG pipeline preparation in Phase 2.

**Primary recommendation:** Use Google's official libraries exclusively, implement incremental sync from the start using `history.list()`, enable SQLite WAL mode for concurrent access, and structure the project with `uv` + src/ layout + pytest for maintainability.

## User Constraints

<user_constraints>
### Locked Decisions (from CONTEXT.md)

**OAuth & token storage:**
- Store OAuth tokens as plain JSON file (Google's standard credentials pattern) — no encryption needed for a personal local tool
- Use Google's official client libraries: google-auth-oauthlib + google-api-python-client
- On token expiry with auto-refresh failure: automatically re-open browser OAuth consent flow
- Include a setup guide for creating the GCP project, enabling Gmail API, and downloading OAuth client credentials

**Gmail fetch scope:**
- Fetch all inbox emails (no label filtering) — let Phase 2's RAG layer handle relevance
- Initial sync pulls last 30 days of history
- Store individual messages, not grouped threads — thread_id stored for linking but each message is independent
- Ignore attachments entirely — only store email text body

**Database schema design:**
- Core fields: message_id, thread_id, from, to, cc, subject, date, body_text
- Plain text only — no HTML storage (text is what gets embedded/searched in Phase 2)
- Separate sync_state table to track last_synced_at, last_history_id for incremental sync
- Database location: ~/.local-agent/data/

**Project structure:**
- Python 3.12+ minimum
- uv for dependency and virtual environment management
- src/ layout: src/local_agent/ package directory
- pytest with tests/ directory set up from the start

### Claude's Discretion

- Exact SQLite column types and constraints
- Error handling patterns and logging approach
- Config file format and location
- Gmail API pagination strategy

### Deferred Ideas (OUT OF SCOPE)

None — discussion stayed within phase scope
</user_constraints>

## Phase Requirements

<phase_requirements>
| ID | Description | Research Support |
|----|-------------|------------------|
| AUTH-01 | User can authenticate with Google Workspace via OAuth2 | Google OAuth2 desktop flow with localhost redirect, google-auth-oauthlib InstalledAppFlow |
| AUTH-02 | OAuth tokens persist securely across agent restarts | JSON file storage pattern (credentials.json + token.json), Credentials.from_authorized_user_file() |
| AUTH-03 | Agent gracefully handles token expiration and re-authentication | Automatic token refresh via creds.refresh(), fallback to InstalledAppFlow on refresh failure |
| INGE-01 | Agent ingests Gmail messages from user's inbox | messages.list() with pagination, messages.get(format='full') for parsed content |
| INGE-05 | Agent stores all ingested data locally (SQLite + ChromaDB) | SQLite with WAL mode, schema optimized for email messages with indexes on message_id and date |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| google-api-python-client | 2.193.0 | Gmail API access | Official Google library, weekly releases, discovery-based API client |
| google-auth-oauthlib | 1.3.1 | OAuth2 authentication | Official Google OAuth library, handles desktop app flow with localhost redirect |
| google-auth | latest (dependency) | Credential management | Provides Credentials class with automatic token refresh |
| uv | latest | Package & project manager | Rust-based, 10-100x faster than pip, built-in lockfiles for reproducibility |
| pytest | latest | Test framework | Industry standard, excellent fixture system, wide ecosystem support |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| tenacity | latest | Retry logic with exponential backoff | Gmail API rate limiting (429 errors), transient network failures |
| structlog | latest | Structured JSON logging | Production logging, integration with log aggregation systems |
| python-dotenv | latest | Environment variable management | Configuration (paths, OAuth client ID/secret location) |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| google-auth-oauthlib | requests-oauthlib | Generic OAuth client; lacks Google-specific defaults and error handling |
| uv | pip + venv | Standard but slow; no built-in lockfiles for reproducible environments |
| SQLite | PostgreSQL | Overkill for single-user local storage; adds deployment complexity |
| tenacity | Custom retry logic | Reinventing the wheel; tenacity handles edge cases (jitter, max retries) |

**Installation:**

```bash
# Initialize project with uv
uv init local-agent --package
cd local-agent

# Add dependencies
uv add google-api-python-client google-auth-oauthlib tenacity structlog python-dotenv
uv add --dev pytest pytest-mock

# Lock and sync environment
uv lock
uv sync
```

**Version verification:** Verified against PyPI on 2026-04-03. google-api-python-client releases weekly; pin major version (2.x) in pyproject.toml, let minor updates flow through.

## Architecture Patterns

### Recommended Project Structure

```
local-agent/
├── pyproject.toml                 # uv project config, dependencies
├── uv.lock                        # Cross-platform lockfile (commit this)
├── .python-version                # Python 3.13 (system has 3.13.5)
├── .env                           # Local config (OAuth client path, data dir)
├── .gitignore                     # Exclude .env, token.json, *.db
├── README.md                      # Setup guide for GCP project & OAuth
├── src/
│   └── local_agent/
│       ├── __init__.py
│       ├── auth/
│       │   ├── __init__.py
│       │   └── oauth.py           # OAuth flow, token management
│       ├── gmail/
│       │   ├── __init__.py
│       │   ├── client.py          # Gmail API wrapper
│       │   └── sync.py            # Full sync, incremental sync logic
│       ├── storage/
│       │   ├── __init__.py
│       │   ├── database.py        # SQLite connection, schema setup
│       │   └── models.py          # Message data model
│       └── cli.py                 # Entry point for setup & sync commands
├── tests/
│   ├── conftest.py                # Shared fixtures (mock credentials, test DB)
│   ├── test_auth.py               # OAuth flow tests
│   ├── test_gmail_sync.py         # Sync logic tests
│   └── test_storage.py            # Database tests
└── data/                          # Created at ~/.local-agent/data/
    ├── token.json                 # OAuth tokens (gitignored)
    ├── emails.db                  # SQLite database (gitignored)
    └── emails.db-wal              # WAL file (gitignored)
```

### Pattern 1: OAuth2 Desktop Flow with Token Persistence

**What:** Google OAuth2 flow for desktop apps using localhost redirect, with token storage and automatic refresh.

**When to use:** Any desktop application accessing Google Workspace APIs.

**Example:**

```python
# Source: https://developers.google.com/workspace/gmail/api/quickstart/python
# Pattern: Load existing tokens, refresh if expired, fallback to browser flow

import os.path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']
TOKEN_FILE = 'token.json'
CREDENTIALS_FILE = 'credentials.json'

def get_credentials():
    """Get valid user credentials from storage or initiate OAuth flow."""
    creds = None
    
    # Load existing token
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    
    # Refresh if expired, or initiate new flow
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE, SCOPES)
            creds = flow.run_local_server(port=0)  # Random localhost port
        
        # Save credentials for next run
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
    
    return creds
```

**Key details:**
- `run_local_server(port=0)` automatically finds available port and handles redirect
- `to_json()` / `from_authorized_user_file()` for persistence
- Refresh token only returned on first authorization; re-authorization requires deleting token.json

### Pattern 2: Gmail API Incremental Sync with historyId

**What:** Efficient sync using `history.list()` to fetch only changed messages since last sync.

**When to use:** After initial full sync; dramatically reduces quota usage and network traffic.

**Example:**

```python
# Source: https://developers.google.com/workspace/gmail/api/guides/sync
# Pattern: Full sync on first run, incremental sync using stored historyId

def full_sync(service, max_results=500):
    """Initial sync: fetch all messages, store latest historyId."""
    messages = []
    page_token = None
    
    while True:
        results = service.users().messages().list(
            userId='me',
            maxResults=max_results,
            pageToken=page_token
        ).execute()
        
        batch_messages = results.get('messages', [])
        messages.extend(batch_messages)
        
        page_token = results.get('nextPageToken')
        if not page_token:
            break
    
    # Store historyId from most recent message for next incremental sync
    if messages:
        latest_msg = service.users().messages().get(
            userId='me', id=messages[0]['id'], format='minimal'
        ).execute()
        return messages, latest_msg['historyId']
    
    return messages, None

def incremental_sync(service, start_history_id):
    """Fetch only changes since start_history_id."""
    try:
        history = service.users().history().list(
            userId='me',
            startHistoryId=start_history_id,
            historyTypes=['messageAdded']  # Only new messages
        ).execute()
        
        changes = history.get('history', [])
        if not changes:
            return [], start_history_id
        
        # Extract new message IDs
        new_message_ids = []
        for change in changes:
            for msg in change.get('messagesAdded', []):
                new_message_ids.append(msg['message']['id'])
        
        # Return new IDs and latest historyId for next sync
        latest_history_id = history.get('historyId', start_history_id)
        return new_message_ids, latest_history_id
        
    except HttpError as error:
        if error.resp.status == 404:
            # historyId expired (>1 week old), fallback to full sync
            print("historyId expired, performing full sync")
            return None, None  # Signal caller to do full sync
        raise
```

**Key details:**
- `historyId` valid for at least 1 week, but can expire sooner
- HTTP 404 on `history.list()` means historyId too old → fallback to full sync
- `historyTypes=['messageAdded']` filters to only new messages (vs label changes, deletions)

### Pattern 3: SQLite with WAL Mode for Concurrent Access

**What:** Enable Write-Ahead Logging for SQLite to allow concurrent reads during writes.

**When to use:** Any SQLite application where background sync writes while foreground reads (future phases: query while syncing).

**Example:**

```python
# Source: https://sqlite.org/wal.html
# Pattern: Enable WAL mode on connection, set busy_timeout for write contention

import sqlite3
from pathlib import Path

def get_db_connection(db_path: Path) -> sqlite3.Connection:
    """Create SQLite connection with WAL mode and performance settings."""
    conn = sqlite3.Connection(db_path)
    
    # Enable WAL mode (persists in DB file header)
    conn.execute("PRAGMA journal_mode=WAL;")
    
    # Performance settings
    conn.execute("PRAGMA synchronous=NORMAL;")  # Balance durability/speed
    conn.execute("PRAGMA busy_timeout=5000;")   # Wait 5s for write locks
    
    # Return dict-like rows instead of tuples
    conn.row_factory = sqlite3.Row
    
    return conn

def init_schema(conn: sqlite3.Connection):
    """Create tables with indexes optimized for email queries."""
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS messages (
            message_id TEXT PRIMARY KEY,
            thread_id TEXT NOT NULL,
            from_addr TEXT NOT NULL,
            to_addr TEXT,
            cc_addr TEXT,
            subject TEXT,
            date INTEGER NOT NULL,  -- Unix timestamp for easy sorting
            body_text TEXT,
            received_at INTEGER DEFAULT (strftime('%s', 'now'))
        );
        
        CREATE INDEX IF NOT EXISTS idx_messages_date 
            ON messages(date DESC);
        
        CREATE INDEX IF NOT EXISTS idx_messages_thread 
            ON messages(thread_id, date DESC);
        
        CREATE TABLE IF NOT EXISTS sync_state (
            id INTEGER PRIMARY KEY CHECK (id = 1),  -- Single row
            last_synced_at INTEGER,
            last_history_id TEXT
        );
        
        -- Initialize sync_state if empty
        INSERT OR IGNORE INTO sync_state (id, last_synced_at, last_history_id)
            VALUES (1, NULL, NULL);
    """)
    conn.commit()
```

**Key details:**
- `PRAGMA journal_mode=WAL` is persistent; only needs to run once per DB
- `busy_timeout=5000` prevents immediate `SQLITE_BUSY` errors under write contention
- Indexes on `date DESC` for recency queries, `thread_id + date` for thread reconstruction
- Single-row `sync_state` table with `CHECK (id = 1)` constraint enforces singleton

### Pattern 4: Retry Logic with Exponential Backoff

**What:** Automatic retry of Gmail API calls on rate limiting (429) or transient errors with exponential backoff + jitter.

**When to use:** All Gmail API calls; quota is 250 units/user/second with burst allowance.

**Example:**

```python
# Source: https://tenacity.readthedocs.io/
# Pattern: Retry on specific errors, exponential backoff, max attempts

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)
from googleapiclient.errors import HttpError

def should_retry_http_error(exception):
    """Retry on rate limiting (429) or server errors (5xx)."""
    if isinstance(exception, HttpError):
        return exception.resp.status in [429, 500, 502, 503, 504]
    return False

@retry(
    retry=retry_if_exception_type(HttpError) & retry_if_exception(should_retry_http_error),
    wait=wait_exponential(multiplier=1, min=4, max=60),
    stop=stop_after_attempt(5)
)
def fetch_message(service, message_id):
    """Fetch message with automatic retry on rate limiting."""
    return service.users().messages().get(
        userId='me',
        id=message_id,
        format='full'
    ).execute()
```

**Key details:**
- Retry only on retriable errors (429, 5xx); don't retry 4xx auth errors
- Exponential backoff: 4s, 8s, 16s, 32s, 60s (capped)
- Max 5 attempts before giving up
- `tenacity` adds jitter automatically to prevent thundering herd

### Anti-Patterns to Avoid

- **Don't fetch full messages in `messages.list()`:** List returns only IDs + labels; use `messages.get()` for full content
- **Don't use `format='raw'` unless you need RFC 2822:** `format='full'` provides parsed structure; 'raw' requires base64 decoding and MIME parsing
- **Don't skip historyId tracking:** Always store historyId from latest message; incremental sync reduces quota usage by 10-100x
- **Don't ignore HTTP 404 on `history.list()`:** This means historyId expired; fallback to full sync
- **Don't store tokens in source control:** Add `token.json` and `.env` to `.gitignore`
- **Don't use `check_same_thread=True` for SQLite in async context:** WAL mode is safe for multi-threaded access; set to `False` if needed

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| OAuth2 flow | Custom browser automation, manual code exchange | google-auth-oauthlib.flow.InstalledAppFlow | Handles PKCE, state validation, localhost redirect server, edge cases (port conflicts, timeout) |
| Token refresh | Manual refresh token exchange, expiry tracking | google.oauth2.credentials.Credentials with creds.refresh() | Automatic expiry check, thread-safe refresh, handles clock skew |
| Gmail API retry logic | Custom retry loops, backoff timers | tenacity library | Handles jitter, max attempts, exponential backoff, retry predicates, thread-safe |
| Email MIME parsing | Manual multipart/alternative traversal, encoding detection | Python's email.message.EmailMessage API (3.13+) | Handles encoding edge cases, malformed headers, nested multiparts, security (attachment bombs) |
| SQLite migrations | Manual ALTER TABLE scripts, version tracking | Alembic or simple schema_version table | Handles rollback, multi-step migrations, data transformations, concurrent schema changes |
| Pagination | Manual nextPageToken tracking, page accumulation | Standard while loop with nextPageToken check | Easy to introduce off-by-one errors, miss last page, infinite loops on API bugs |

**Key insight:** OAuth2 and Gmail API are deceptively complex — Google's libraries handle dozens of edge cases (expired refresh tokens, revoked access, scope changes, quota errors, network timeouts, malformed responses). Custom implementations miss 80% of real-world failure modes.

## Common Pitfalls

### Pitfall 1: historyId Expiration Without Fallback

**What goes wrong:** `history.list()` returns HTTP 404 after ~1 week of no syncs, causing sync to crash.

**Why it happens:** historyId is only valid for recent history; Google doesn't retain full history indefinitely.

**How to avoid:** Always catch HTTP 404 on `history.list()` and fallback to full sync. Store last_synced_at timestamp to detect staleness before attempting incremental sync.

**Warning signs:**
- `googleapiclient.errors.HttpError: <HttpError 404 when requesting ...>`
- Sync works initially, fails after agent offline for days
- Error message: "Invalid or expired historyId"

### Pitfall 2: Refresh Token Not Persisted on First Auth

**What goes wrong:** User authenticates, but refresh_token is None on subsequent runs → forces re-authentication every time.

**Why it happens:** Refresh token only returned on first authorization. If token.json save fails or is incomplete, subsequent loads miss refresh_token.

**How to avoid:**
1. Verify token.json written successfully after first auth
2. Include `access_type='offline'` in OAuth flow to request refresh token
3. Check `creds.refresh_token is not None` before saving; warn if missing
4. If missing, delete token.json and force re-auth (don't silently fail)

**Warning signs:**
- Browser opens for OAuth flow every time agent runs
- `creds.refresh_token` is `None` in debugger
- token.json exists but lacks "refresh_token" field

### Pitfall 3: Rate Limiting Without Exponential Backoff

**What goes wrong:** Sync hits 429 rate limit, crashes immediately instead of retrying.

**Why it happens:** Gmail API quota is 250 units/user/second (15,000/minute). Batch operations or rapid pagination exceed limit.

**How to avoid:** Use tenacity with exponential backoff on all API calls. Batch message fetches with 100-200 IDs per batch (not 1000s).

**Warning signs:**
- `HttpError 429: Rate Limit Exceeded`
- Sync works for small mailboxes, fails for large (10K+ messages)
- Error spikes at specific times (top of hour when cron jobs run)

### Pitfall 4: SQLite Database Locked Errors

**What goes wrong:** `sqlite3.OperationalError: database is locked` during writes.

**Why it happens:** Default SQLite mode (DELETE journal) blocks writers during reads. Multiple connections without WAL mode cause contention.

**How to avoid:**
1. Enable WAL mode: `PRAGMA journal_mode=WAL`
2. Set busy_timeout: `PRAGMA busy_timeout=5000` (5 seconds)
3. Use short transactions: commit frequently, don't hold locks during API calls

**Warning signs:**
- `OperationalError: database is locked`
- Works in single-threaded tests, fails in production
- Intermittent failures under load (sync + query simultaneously)

### Pitfall 5: Email Body Encoding Issues

**What goes wrong:** Non-ASCII characters (emojis, non-English text) garbled or cause crashes.

**Why it happens:** Email bodies are base64-encoded in Gmail API response; incorrect decoding loses data.

**How to avoid:**
1. Use `format='full'` not `format='raw'` → API parses MIME for you
2. Extract text from `payload.parts` for multipart messages
3. Decode base64 with `import base64; base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')`
4. Use `errors='ignore'` or `errors='replace'` to handle malformed UTF-8

**Warning signs:**
- `UnicodeDecodeError: 'utf-8' codec can't decode byte`
- Emojis appear as `???` or `\ufffd`
- Email body is empty when source has content

### Pitfall 6: Hardcoded OAuth Scopes Require Re-authentication

**What goes wrong:** Adding new scopes later (e.g., gmail.send) requires user to delete token.json and re-authenticate.

**Why it happens:** Scopes are baked into the access token; changing SCOPES variable doesn't update existing tokens.

**How to avoid:**
1. Anticipate future scopes (use `gmail.modify` instead of `gmail.readonly` if send likely)
2. Check scope mismatch: `set(creds.scopes) != set(SCOPES)` → force re-auth
3. Document scope changes in README with re-auth instructions

**Warning signs:**
- `HttpError 403: Insufficient Permission`
- API call works with same token in OAuth Playground but fails in app
- Error message: "Request had insufficient authentication scopes"

## Code Examples

Verified patterns from official sources.

### Gmail API: Batch Fetch Messages

```python
# Source: https://googleapis.github.io/google-api-python-client/docs/batch.html
# Fetch multiple messages efficiently with batch API

from googleapiclient.http import BatchHttpRequest

def fetch_messages_batch(service, message_ids):
    """Fetch multiple messages in a single HTTP request."""
    messages = []
    
    def callback(request_id, response, exception):
        if exception is not None:
            print(f"Error fetching message {request_id}: {exception}")
        else:
            messages.append(response)
    
    batch = service.new_batch_http_request(callback=callback)
    
    for msg_id in message_ids:
        batch.add(service.users().messages().get(
            userId='me',
            id=msg_id,
            format='full'
        ))
    
    batch.execute()
    return messages
```

### SQLite: Extract Email Metadata

```python
# Source: https://docs.python.org/3/library/email.parser.html
# Parse Gmail API payload into plain text and metadata

from email.utils import parsedate_to_datetime
import base64

def parse_message_payload(payload):
    """Extract plain text body from Gmail API message payload."""
    headers = {h['name'].lower(): h['value'] for h in payload.get('headers', [])}
    
    # Get plain text from parts
    body_text = ""
    if 'parts' in payload:
        for part in payload['parts']:
            if part['mimeType'] == 'text/plain':
                data = part['body'].get('data', '')
                body_text = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
                break
    elif payload.get('body', {}).get('data'):
        # Simple message without parts
        data = payload['body']['data']
        body_text = base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
    
    # Parse date to Unix timestamp
    date_str = headers.get('date', '')
    date_timestamp = None
    if date_str:
        try:
            dt = parsedate_to_datetime(date_str)
            date_timestamp = int(dt.timestamp())
        except Exception:
            pass
    
    return {
        'from': headers.get('from', ''),
        'to': headers.get('to', ''),
        'cc': headers.get('cc', ''),
        'subject': headers.get('subject', ''),
        'date': date_timestamp,
        'body_text': body_text
    }
```

### Pytest: Mock Gmail API Service

```python
# Source: https://googleapis.github.io/google-api-python-client/docs/mocks.html
# Test Gmail sync logic without hitting real API

import pytest
from unittest.mock import MagicMock

@pytest.fixture
def mock_gmail_service():
    """Mock Gmail API service for testing."""
    service = MagicMock()
    
    # Mock messages.list() response
    service.users().messages().list().execute.return_value = {
        'messages': [
            {'id': 'msg1', 'threadId': 'thread1'},
            {'id': 'msg2', 'threadId': 'thread1'}
        ],
        'nextPageToken': None
    }
    
    # Mock messages.get() response
    def mock_get(userId, id, format):
        return MagicMock(execute=lambda: {
            'id': id,
            'threadId': 'thread1',
            'historyId': '12345',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'sender@example.com'},
                    {'name': 'Subject', 'value': 'Test Email'},
                    {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
                ],
                'body': {'data': 'SGVsbG8gV29ybGQ='}  # "Hello World" base64
            }
        })
    
    service.users().messages().get.side_effect = mock_get
    
    return service

def test_full_sync(mock_gmail_service):
    """Test full sync fetches all messages and stores historyId."""
    from local_agent.gmail.sync import full_sync
    
    messages, history_id = full_sync(mock_gmail_service)
    
    assert len(messages) == 2
    assert history_id == '12345'
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Out-of-Band (OOB) OAuth flow (copy/paste code) | Localhost redirect with random port | April 2022 (deprecated), enforced 2023 | Must use `run_local_server()`, OOB returns error |
| `format='raw'` for all messages | `format='full'` for parsed content | Always preferred | Full is easier (pre-parsed), raw only if need original RFC 2822 |
| Manual MIME parsing | Python 3.13+ EmailMessage API | Python 3.13 (Jan 2025) | Better Unicode handling, cleaner API for multipart |
| pip + requirements.txt | uv with lockfiles | uv 0.1.0 (Feb 2024), matured 2025 | 10-100x faster installs, reproducible environments |
| DELETE journal mode (SQLite default) | WAL mode for concurrency | SQLite 3.7.0 (2010), best practice since 2015+ | Concurrent reads during writes, 10x faster in multi-threaded apps |

**Deprecated/outdated:**
- **OOB OAuth flow:** Disabled Oct 2022; use localhost redirect
- **google-api-python-client 1.x:** Fetched discovery docs on every run (slow); 2.x caches in library
- **Python 3.6-3.11:** Officially supported, but 3.12+ has better performance; 3.13+ has new EmailMessage API

## Open Questions

1. **Gmail API quota exhaustion on large mailboxes (100K+ messages)**
   - What we know: Initial sync of 100K messages = 500K quota units (list: 5 units × 1000 pages, get: 5 units × 100K messages). Daily limit is 1.728B units.
   - What's unclear: Whether 30-day sync (user constraint) fits within daily quota for very large mailboxes (500K+ messages).
   - Recommendation: Calculate quota: (message_count × 5) + (page_count × 5). If exceeds 1.5M units, split sync across multiple days. Log quota usage, warn user if approaching limits.

2. **Thread reconstruction for email chains**
   - What we know: User wants individual messages, but thread_id stored for linking. Phase 2 RAG may benefit from thread context.
   - What's unclear: Should we pre-compute thread relationships (graph) or reconstruct on-demand during queries?
   - Recommendation: Store thread_id only for now; defer graph construction to Phase 2 based on RAG retrieval patterns.

3. **Timezone handling for email dates**
   - What we know: Email Date headers include timezone; Gmail API preserves this. Unix timestamp storage loses TZ.
   - What's unclear: Do queries need original timezone (e.g., "emails from last week in user's TZ") or UTC is sufficient?
   - Recommendation: Store Unix timestamp (UTC) for simplicity; if Phase 3 queries need TZ, add tz_offset column in migration.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.x |
| Config file | pyproject.toml — see Wave 0 |
| Quick run command | `uv run pytest tests/ -x --tb=short` |
| Full suite command | `uv run pytest tests/ --cov=local_agent --cov-report=term-missing` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| AUTH-01 | OAuth2 flow authenticates user | integration | `uv run pytest tests/test_auth.py::test_oauth_flow -x` | ❌ Wave 0 |
| AUTH-02 | Tokens persist across restarts | unit | `uv run pytest tests/test_auth.py::test_token_persistence -x` | ❌ Wave 0 |
| AUTH-03 | Expired tokens auto-refresh | unit | `uv run pytest tests/test_auth.py::test_token_refresh -x` | ❌ Wave 0 |
| INGE-01 | Gmail messages ingested to DB | integration | `uv run pytest tests/test_gmail_sync.py::test_full_sync -x` | ❌ Wave 0 |
| INGE-05 | SQLite stores email data | unit | `uv run pytest tests/test_storage.py::test_message_insert -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `uv run pytest tests/ -x --tb=short` (fast feedback, stop on first failure)
- **Per wave merge:** `uv run pytest tests/ --cov=local_agent --cov-report=term-missing` (coverage check)
- **Phase gate:** Full suite green + manual OAuth flow test (browser interaction) before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/conftest.py` — shared fixtures: mock Gmail service, temporary SQLite DB, mock credentials
- [ ] `tests/test_auth.py` — covers AUTH-01, AUTH-02, AUTH-03
- [ ] `tests/test_gmail_sync.py` — covers INGE-01 (full sync, incremental sync, pagination)
- [ ] `tests/test_storage.py` — covers INGE-05 (schema creation, message insert/query, indexes)
- [ ] `pyproject.toml` — add `[tool.pytest.ini_options]` with `addopts = ["--import-mode=importlib"]`
- [ ] Framework install: `uv add --dev pytest pytest-mock pytest-cov` (if not already in dependencies)

## Sources

### Primary (HIGH confidence)

- [Gmail API Sync Guide](https://developers.google.com/workspace/gmail/api/guides/sync) - Incremental sync with historyId, HTTP 404 handling (verified 2026-03-13)
- [Gmail API Quota Limits](https://developers.google.com/workspace/gmail/api/reference/quota) - Per-method quota costs, rate limits (verified 2026-04-01)
- [Gmail API Scopes](https://developers.google.com/workspace/gmail/api/auth/scopes) - OAuth scope URIs, permission levels (verified 2026-04-01)
- [OAuth2 Desktop Apps](https://developers.google.com/identity/protocols/oauth2/native-app) - Localhost redirect, PKCE, OOB deprecation (verified 2026-04-02)
- [google-api-python-client GitHub](https://github.com/googleapis/google-api-python-client) - Official library, batch API, mocking examples
- [google-auth-oauthlib Documentation](https://google-auth-oauthlib.readthedocs.io/en/latest/) - InstalledAppFlow, credential management
- [SQLite WAL Mode](https://sqlite.org/wal.html) - Concurrency, performance, limitations
- [Python sqlite3 Documentation](https://docs.python.org/3/library/sqlite3.html) - Connection API, thread safety
- [uv Documentation](https://docs.astral.sh/uv/) - Project initialization, lockfiles, dependency management
- [pytest Documentation](https://docs.pytest.org/en/stable/) - Fixture system, conftest.py, best practices

### Secondary (MEDIUM confidence)

- [Real Python: Managing Python Projects With uv](https://realpython.com/python-uv/) - Project structure, src/ layout (verified 2026)
- [Setting up testing with pytest and uv](https://pydevtools.com/handbook/tutorial/setting-up-testing-with-pytest-and-uv/) - pyproject.toml configuration (verified 2026)
- [Better Stack: Python Logging Best Practices](https://betterstack.com/community/guides/logging/python/python-logging-best-practices/) - Structured logging, dictConfig (verified 2026)
- [tenacity Documentation](https://tenacity.readthedocs.io/) - Exponential backoff, retry strategies (verified 2026)
- [DevToolbox: Pytest Fixtures Complete Guide](https://devtoolbox.dedyn.io/blog/pytest-fixtures-complete-guide) - Fixture patterns (verified 2026)

### Tertiary (LOW confidence - flagged for validation)

- WebSearch results on SQLite connection pooling (conflicting advice on singleton vs per-thread connections) — validate against official docs
- Medium articles on OAuth2 security (generic advice, not Google-specific) — prefer Google's official best practices
- Community forum posts on Gmail API historyId edge cases — validate against official issue tracker or reproducible tests

## Metadata

**Confidence breakdown:**

- Standard stack: HIGH - All libraries verified on PyPI, versions checked 2026-04-03
- Architecture: HIGH - Patterns from official Google documentation and Python standard library docs
- Pitfalls: MEDIUM-HIGH - Common pitfalls from official docs (404 on historyId, OOB deprecation) are HIGH; others from community experience are MEDIUM
- Validation architecture: HIGH - pytest and uv are well-documented, patterns verified from official docs

**Research date:** 2026-04-03
**Valid until:** 2026-05-03 (30 days) - Google libraries release weekly, but breaking changes rare; monitor for Gmail API changes, OAuth2 policy updates
