# Phase 10: Settings & Foundation - Research

**Researched:** 2026-04-10
**Domain:** Settings UI, credential encryption, schema migrations, repository cleanup
**Confidence:** HIGH

## Summary

Phase 10 establishes the foundation for all v3.0 integrations by building a tabbed settings interface with encrypted credential storage, connection testing, and repository cleanup. This phase enables users to securely configure Jira, GitHub, and Google integrations while ensuring the repository is clean and professional.

**Primary recommendation:** Use Streamlit's native `st.tabs` for the 5-tab layout (User, General, Jira, GitHub, Google), Python's `cryptography` library with Fernet for symmetric encryption of API tokens in SQLite, and extend the existing PRAGMA user_version migration chain from v4 to v5 for the credentials table. Store the Fernet encryption key in an environment variable (not in code or database). Implement save+test as a single action to simplify UX.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

**Settings page layout:**
- Restructure from single scrolling page to 5 horizontal tabs using `st.tabs`: User, General, Jira, GitHub, Google
- User tab: timezone picker, dark mode toggle, chat personality text box
- General tab: Rosie MCP server status, Knowledge Base stats (chunk count), system-level info
- Jira tab: enable/disable toggle at top, credential form (email + API token), board/project config, "Test Connection" result area
- GitHub tab: enable/disable toggle at top, PAT credential form, repo list config, "Test Connection" result area
- Google tab: OAuth status display, Gmail MCP server status, Calendar MCP server status
- Each integration tab shows status badge at top: "Connected", "Not configured", or "Disabled"
- MCP server status moves from current single settings view to respective integration tabs
- When integration is disabled, form is grayed out but still visible

**Credential flow:**
- Inline forms directly on each integration tab (no modals or wizards)
- Saved tokens display masked (e.g., `ghp_****xYz3`)
- Save button auto-tests the connection in one step (no separate "Test Connection" button)
- If test fails, credential is still saved with warning banner: "Saved, but connection failed: [reason]"
- On success: green banner with identity confirmation (e.g., "Connected as user@company.com" or GitHub username)
- On failure: red banner with specific error (401 unauthorized, network error, etc.)
- Credentials encrypted with Fernet in SQLite (SETT-03) — never stored in plaintext

**Chat personality config:**
- Freeform text area on User tab — user types personality instructions
- Pre-filled default text (e.g., "Friendly and helpful. Keep responses concise but thorough.")
- Personality text injected into system prompt for chat responses
- No preview feature — user saves and sees effect in next chat message

**Repo cleanup:**
- Delete all Playwright MCP artifacts (~53 files in `.playwright-mcp/`)
- Delete all root screenshot PNGs (~28 files like `sidebar-emoji-*.png`, `tasks-page-*.png`)
- Full .gitignore audit — scan repo for anything that shouldn't be committed (IDE files, OS files, data dirs, etc.) and propose comprehensive .gitignore
- Keep `.planning/` directory committed — planning docs are part of project history
- Ensure no secrets (tokens, credentials) are committed

### Claude's Discretion

- Exact Fernet key derivation and storage approach
- SQLite schema for encrypted credentials (migration v4 → v5)
- How to gray out disabled integration forms in Streamlit
- .gitignore specific patterns beyond what's discussed
- Exact wording of pre-filled personality default
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| SETT-01 | User can navigate to a settings section with per-integration config pages (Jira, GitHub, Google) | Streamlit `st.tabs` API provides tab navigation with 5 tabs |
| SETT-02 | User can enable/disable each integration via toggle on its settings page | Streamlit `st.toggle` with `disabled` parameter for form grayout, config.json stores toggle state |
| SETT-03 | API tokens are stored encrypted in SQLite (Fernet), never in plaintext | `cryptography` v46.0.7 with Fernet, SQLite migration v5 adds credentials table |
| SETT-04 | User can click "Test Connection" on any integration page and see success/failure feedback | Jira: `/rest/api/3/myself` endpoint, GitHub: `/user` endpoint, `st.success`/`st.error` for feedback |
| SETT-05 | User can customize Rosie's chat personality via settings field (tone, style injected into system prompt) | config.json stores personality text, QueryEngine appends to system_prompt before user context |
| REPO-02 | Repository has .gitignore, LICENSE, and no committed secrets or temp files | Python .gitignore patterns from GitHub's official template, audit existing repo, delete Playwright artifacts and screenshots |
</phase_requirements>

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | 1.56.0 | Settings UI with tabs, forms, status messages | Already in use, latest stable (Mar 2026), `st.tabs` supports 5-tab layout with `default` param |
| cryptography | 46.0.7 | Fernet symmetric encryption for API tokens | Production-stable, Apr 2026 release, official Python Cryptographic Authority library, AES-128-CBC + HMAC-SHA256 |
| sqlite3 | stdlib | Encrypted credentials storage with migrations | Already in use, PRAGMA user_version migration chain at v4, row_factory for dict-like rows |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 9.0.3 | Unit tests for encryption, migrations, connection testing | All phase tests (nyquist_validation enabled in config) |
| pytest-asyncio | latest | Async tests for API connection testing | GitHub/Jira test connection calls are async-capable |
| toml | stdlib (tomllib in 3.11+) | Theme config read/write (existing pattern) | Dark mode toggle already uses this for `.streamlit/config.toml` |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Fernet | NaCl/libsodium (PyNaCl) | NaCl is faster but Fernet is simpler and sufficient for token encryption at rest |
| Environment variable for key | AWS KMS / HashiCorp Vault | Key management service is overkill for single-user local app, env var is standard for local-first |
| SQLite for credentials | JSON config file (encrypted) | SQLite supports atomic updates, migrations, and is already infrastructure; JSON adds file management complexity |

**Installation:**

No new packages needed — `cryptography` is already installed (v46.0.5 detected locally), `streamlit` is in pyproject.toml.

**Version verification:**
```bash
# cryptography: 46.0.7 (latest, released Apr 8, 2026)
# streamlit: 1.56.0 (latest, released Mar 31, 2026)
```

Both packages are current and actively maintained as of April 2026.

## Architecture Patterns

### Recommended Project Structure

```
src/local_agent/
├── pages/
│   └── settings.py         # Complete rewrite to tabbed layout
├── config.py               # Extend for personality text, integration toggles
├── storage/
│   ├── database.py         # Add v5 migration for credentials table
│   ├── models.py           # Add credential CRUD functions
│   └── encryption.py       # NEW: Fernet key management, encrypt/decrypt helpers
├── integrations/           # NEW directory
│   ├── jira.py             # Jira connection testing
│   └── github.py           # GitHub connection testing
└── query/
    └── engine.py           # Personality injection into system_prompt
```

### Pattern 1: Streamlit Tabs with Disabled Form Grayout

**What:** Create 5 horizontal tabs with conditional form disabling when integration toggle is off

**When to use:** Multi-section settings pages with enable/disable per section

**Example:**
```python
# Source: https://docs.streamlit.io/develop/api-reference/layout/st.tabs
import streamlit as st

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["👤 User", "⚙️ General", "🎫 Jira", "🐙 GitHub", "🔵 Google"]
)

with tab3:  # Jira tab
    st.subheader("Jira Integration")
    
    # Enable/disable toggle (state stored in config.json)
    jira_enabled = st.toggle(
        "Enable Jira integration",
        value=get_integration_enabled("jira"),  # from config.json
        key="jira_toggle"
    )
    if st.session_state.jira_toggle != jira_enabled:
        set_integration_enabled("jira", jira_enabled)  # save to config.json
    
    # Form inputs with disabled parameter
    st.text_input(
        "Jira Email",
        value=get_jira_email(),  # masked if saved
        disabled=not jira_enabled,  # grays out when disabled
        key="jira_email"
    )
    st.text_input(
        "API Token",
        type="password",  # masks input
        disabled=not jira_enabled,
        key="jira_token"
    )
```

### Pattern 2: Fernet Encryption with Environment Variable Key

**What:** Encrypt/decrypt API tokens using Fernet with key stored in environment variable

**When to use:** Storing sensitive credentials in SQLite database

**Example:**
```python
# Source: https://cryptography.io/en/latest/fernet/
from cryptography.fernet import Fernet
import os

def get_fernet_key() -> bytes:
    """Get Fernet key from environment variable.
    
    If not set, generate one and warn user to save it.
    Key must persist across app restarts to decrypt stored credentials.
    """
    key = os.getenv("LOCAL_AGENT_ENCRYPTION_KEY")
    if not key:
        # Generate new key and provide instructions
        new_key = Fernet.generate_key().decode()
        raise ValueError(
            f"Encryption key not found. Set environment variable:\n"
            f"export LOCAL_AGENT_ENCRYPTION_KEY='{new_key}'"
        )
    return key.encode()

def encrypt_token(plaintext: str) -> str:
    """Encrypt API token for database storage."""
    f = Fernet(get_fernet_key())
    return f.encrypt(plaintext.encode()).decode()

def decrypt_token(ciphertext: str) -> str:
    """Decrypt API token from database."""
    f = Fernet(get_fernet_key())
    return f.decrypt(ciphertext.encode()).decode()
```

### Pattern 3: SQLite Schema Migration with PRAGMA user_version

**What:** Extend existing migration chain from v4 to v5 for credentials table

**When to use:** Adding new tables to SQLite schema (already established pattern in database.py)

**Example:**
```python
# Source: Existing pattern in src/local_agent/storage/database.py
def init_schema(conn: sqlite3.Connection) -> None:
    """Create database tables and indexes using version-based migrations."""
    current_version = conn.execute("PRAGMA user_version").fetchone()[0]
    
    # ... existing migrations v1-v4 ...
    
    # Version 4 -> 5: Add credentials table
    if current_version < 5:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service TEXT NOT NULL UNIQUE CHECK (service IN ('jira', 'github')),
                encrypted_data TEXT NOT NULL,
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                updated_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
            );
            
            CREATE INDEX IF NOT EXISTS idx_credentials_service
                ON credentials(service);
        """)
        conn.execute("PRAGMA user_version = 5")
        conn.commit()
```

### Pattern 4: Save + Test Connection Combined Action

**What:** Single button saves credentials AND tests connection, providing immediate feedback

**When to use:** Credential input forms where validation is essential

**Example:**
```python
# Jira tab save + test
if st.button("Save & Test Connection", key="jira_save"):
    email = st.session_state.jira_email
    token = st.session_state.jira_token
    
    # Save encrypted (even if test fails)
    encrypted = encrypt_token(token)
    save_credential(conn, "jira", {"email": email, "token": encrypted})
    
    # Test connection
    try:
        from integrations.jira import test_connection
        username = test_connection(email, token)  # calls /rest/api/3/myself
        st.success(f"✓ Connected as {username}")
    except Exception as e:
        st.error(f"⚠ Saved, but connection failed: {str(e)}")
```

### Pattern 5: Personality Text Injection into System Prompt

**What:** Append user's personality text to system prompt before user context in QueryEngine

**When to use:** Customizing AI behavior per user preferences

**Example:**
```python
# In src/local_agent/query/engine.py __init__
from local_agent.config import get_personality_text

# Load base system prompt
self.system_prompt = SYSTEM_PROMPT

# Inject personality customization BEFORE user context
personality = get_personality_text()  # from config.json
if personality:
    self.system_prompt = f"{personality}\n\n{SYSTEM_PROMPT}"

# Then append user context (existing pattern)
user_context = []
if user_name:
    user_context.append(f"The current user is {user_name}.")
if user_email:
    user_context.append(f"Their Google email is {user_email}...")
if user_context:
    self.system_prompt = " ".join(user_context) + "\n\n" + self.system_prompt
```

### Anti-Patterns to Avoid

- **Storing Fernet key in database or code** — Key must be external (env var) to provide actual security
- **Using separate "Test" button** — Combining save+test provides immediate validation feedback, no orphaned invalid credentials
- **Cleartext token storage "for convenience"** — Even in single-user local app, encrypted at rest is security hygiene
- **Complex modal/wizard flows** — Inline forms in tabs are simpler and match existing Streamlit patterns in app

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Symmetric encryption | Custom AES implementation, XOR cipher, base64 encoding | `cryptography.fernet.Fernet` | Fernet is authenticated encryption (AES-128-CBC + HMAC-SHA256), prevents tampering, handles padding/IV/nonce automatically |
| Schema migrations | Manual version tracking in metadata table, ad-hoc ALTER TABLE scripts | SQLite `PRAGMA user_version` with idempotent if-checks | Already established pattern in codebase, atomic version updates, idempotent by design |
| Token masking in UI | String slicing with asterisks, custom masking logic | Streamlit `st.text_input(type="password")` for input, display as `token[:8] + '****' + token[-4:]` | Built-in browser password input masking, standard UX pattern |
| Connection testing | Custom HTTP clients, manual auth headers | Jira: `jira-python` library with `basic_auth`, GitHub: `requests` with `Authorization: Bearer` header | Libraries handle auth edge cases (token refresh, retry logic), official API client patterns |

**Key insight:** Encryption libraries have decades of expert scrutiny — custom crypto almost always has subtle vulnerabilities. Use battle-tested libraries.

## Common Pitfalls

### Pitfall 1: Fernet Key Loss = Data Loss

**What goes wrong:** User loses encryption key (deleted env var, forgot to save), all stored credentials become permanently unrecoverable

**Why it happens:** Fernet has no key recovery mechanism — encryption is designed to be irreversible without the key

**How to avoid:** 
- On first launch, generate key and display prominent instructions: "Save this key in your environment variables. You cannot decrypt credentials without it."
- Document in README: `export LOCAL_AGENT_ENCRYPTION_KEY='<your-key>'` in shell profile
- Consider storing key in `~/.local-agent/encryption.key` with file permissions 600 (readable only by user) as fallback to env var

**Warning signs:** User reports "credentials disappeared" after restarting app, decryption errors on credential load

### Pitfall 2: Streamlit Session State Lifecycle with Forms

**What goes wrong:** Form widgets don't update session_state until after form submission, causing save+test to use stale values

**Why it happens:** Streamlit form widgets are buffered — values only commit to session_state when form is submitted

**How to avoid:**
- Don't use `st.form` — use individual widgets with `key=` parameter for integration forms
- Read widget values directly from `st.session_state` after user interaction
- Alternative: Use form but read from `st.session_state` only inside `if st.form_submit_button()` block

**Warning signs:** Save button uses old input values, test connection fails with wrong credentials even though user typed new ones

### Pitfall 3: Jira Cloud Authentication Method Confusion

**What goes wrong:** Attempting to use Personal Access Tokens (PATs) or password auth with Jira Cloud, getting 401 Unauthorized

**Why it happens:** Jira Cloud deprecated password auth and doesn't support PATs — requires email + API token with Basic Auth

**How to avoid:**
- Document clearly: "Jira Cloud requires API Token (not password, not PAT)"
- Link to Atlassian API token generation: https://id.atlassian.com/manage-profile/security/api-tokens
- Use Basic Auth with `email:token` base64-encoded header (jira-python library handles this)

**Warning signs:** 401 errors with valid-looking credentials, user says "I'm using my Jira password"

### Pitfall 4: GitHub API Rate Limiting on Connection Test

**What goes wrong:** Repeated connection tests (user clicking "Save & Test" multiple times) hit GitHub's rate limit (60 requests/hour unauthenticated, 5000/hour authenticated)

**Why it happens:** Each test calls `/user` endpoint, counts toward rate limit

**How to avoid:**
- Cache successful connection test result in session_state with timestamp
- Display "Last tested: 2 minutes ago ✓ Connected" instead of re-testing on every save
- Only re-test if credentials changed or >5 minutes elapsed

**Warning signs:** User reports "403 Forbidden" errors after testing connection several times, `X-RateLimit-Remaining: 0` in response headers

### Pitfall 5: SQLite Migration Rollback Complexity

**What goes wrong:** Migration v4→v5 fails partway through (e.g., syntax error), leaves database in inconsistent state

**Why it happens:** SQLite doesn't support transactional DDL rollback for all statements

**How to avoid:**
- Keep migrations simple and tested
- Use `conn.executescript()` which runs in implicit transaction
- Test migration against copy of production database before deploying
- Idempotent checks: `CREATE TABLE IF NOT EXISTS`, version check `if current_version < 5`

**Warning signs:** App crashes on startup with "table already exists" or "PRAGMA user_version" mismatch, database file appears corrupted

### Pitfall 6: .gitignore Not Applied to Already-Committed Files

**What goes wrong:** Adding `*.png` to .gitignore doesn't remove already-committed screenshot files

**Why it happens:** .gitignore only affects untracked files, not files already in git history

**How to avoid:**
- After updating .gitignore, explicitly remove committed files: `git rm --cached sidebar-emoji-*.png`
- Run `git status --ignored` to verify ignored files aren't tracked
- BFG Repo-Cleaner or `git filter-branch` for sensitive data already committed (nuclear option)

**Warning signs:** Files still appear in `git log` and GitHub even after adding to .gitignore, repository size doesn't decrease

## Code Examples

Verified patterns from official sources:

### Jira Connection Test

```python
# Source: https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/
from jira import JIRA

def test_jira_connection(email: str, api_token: str) -> str:
    """Test Jira Cloud connection with email + API token.
    
    Args:
        email: Atlassian account email
        api_token: API token from https://id.atlassian.com/manage-profile/security/api-tokens
    
    Returns:
        Display name of authenticated user
        
    Raises:
        Exception: If connection fails (401 Unauthorized, network error, etc.)
    """
    jira = JIRA(
        server="https://your-domain.atlassian.net",
        basic_auth=(email, api_token)
    )
    current_user = jira.current_user()  # Calls /rest/api/3/myself
    return current_user  # Returns account ID or display name
```

### GitHub Connection Test

```python
# Source: https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api
import requests

def test_github_connection(token: str) -> dict:
    """Test GitHub connection with Personal Access Token.
    
    Args:
        token: GitHub Personal Access Token (classic or fine-grained)
    
    Returns:
        dict with keys: username, name, avatar_url
        
    Raises:
        Exception: If connection fails (401 Invalid token, 403 Rate limit, network error)
    """
    headers = {
        'Authorization': f'Bearer {token}',
        'Accept': 'application/vnd.github+json',
        'X-GitHub-Api-Version': '2026-03-10'
    }
    
    response = requests.get('https://api.github.com/user', headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        return {
            'username': data['login'],
            'name': data['name'],
            'avatar_url': data['avatar_url']
        }
    elif response.status_code == 401:
        raise Exception("Invalid token — verify token has not expired")
    elif response.status_code == 403:
        raise Exception(f"Rate limit exceeded — try again later")
    else:
        raise Exception(f"GitHub API error: {response.status_code}")
```

### Config.json Extension for Personality & Toggles

```python
# Pattern extends existing config.py load/save
def get_personality_text() -> str:
    """Get user's chat personality customization text."""
    config = _load_config()
    return config.get("personality", "Friendly and helpful. Keep responses concise but thorough.")

def set_personality_text(text: str):
    """Set user's chat personality customization text."""
    config = _load_config()
    config["personality"] = text
    _save_config(config)

def get_integration_enabled(service: str) -> bool:
    """Check if integration is enabled (service: 'jira', 'github')."""
    config = _load_config()
    integrations = config.get("integrations", {})
    return integrations.get(service, {}).get("enabled", False)

def set_integration_enabled(service: str, enabled: bool):
    """Enable/disable integration."""
    config = _load_config()
    if "integrations" not in config:
        config["integrations"] = {}
    if service not in config["integrations"]:
        config["integrations"][service] = {}
    config["integrations"][service]["enabled"] = enabled
    _save_config(config)
```

### Credential CRUD Functions

```python
# New file: src/local_agent/storage/models.py additions
import json
from storage.encryption import encrypt_token, decrypt_token

def save_credential(conn, service: str, data: dict):
    """Save encrypted credential for service (jira or github).
    
    Args:
        conn: SQLite connection
        service: 'jira' or 'github'
        data: dict with service-specific fields (will be JSON serialized and encrypted)
    """
    encrypted_json = encrypt_token(json.dumps(data))
    conn.execute("""
        INSERT INTO credentials (service, encrypted_data, updated_at)
        VALUES (?, ?, strftime('%s', 'now'))
        ON CONFLICT(service) DO UPDATE SET
            encrypted_data = excluded.encrypted_data,
            updated_at = strftime('%s', 'now')
    """, (service, encrypted_json))
    conn.commit()

def get_credential(conn, service: str) -> dict | None:
    """Get decrypted credential for service.
    
    Returns:
        dict with service-specific fields, or None if not found
    """
    cursor = conn.execute(
        "SELECT encrypted_data FROM credentials WHERE service = ?",
        (service,)
    )
    row = cursor.fetchone()
    if not row:
        return None
    
    encrypted_json = row[0]
    decrypted_json = decrypt_token(encrypted_json)
    return json.loads(decrypted_json)

def delete_credential(conn, service: str):
    """Delete credential for service."""
    conn.execute("DELETE FROM credentials WHERE service = ?", (service,))
    conn.commit()
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Streamlit `st.beta_container` for layouts | `st.tabs` with `default` parameter | Streamlit 1.12.0 (2022) → 1.56.0 (2026) | Tabs API now stable, supports programmatic control and default tab selection |
| Manual base64 encoding for "encryption" | `cryptography.Fernet` authenticated encryption | Pre-2015 → 2015+ | Fernet prevents tampering (HMAC), handles IV/nonce, AES-128-CBC is NIST approved |
| Global .gitignore or manual exclusions | Per-language templates from github/gitignore | Ad-hoc → 2020+ standardization | Official Python.gitignore covers 95% of common patterns, reduces config errors |
| Password authentication for Jira Cloud | Email + API Token with Basic Auth | 2019 deprecation → required 2023 | API tokens are scoped, revocable, don't expose primary password |

**Deprecated/outdated:**
- **Jira password authentication**: Fully deprecated for Jira Cloud as of 2023, only API tokens supported
- **GitHub OAuth for single-user apps**: Personal Access Tokens (PATs) are simpler for local-first apps, OAuth requires callback URL
- **Streamlit `st.beta_*` APIs**: All beta layout APIs graduated to stable, beta versions removed

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 9.0.3 |
| Config file | pyproject.toml (existing `[tool.pytest.ini_options]`) |
| Quick run command | `pytest tests/test_storage.py tests/test_settings.py -x` |
| Full suite command | `pytest --cov=src/local_agent --cov-report=term-missing` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SETT-01 | Navigate to settings with 5 tabs (User, General, Jira, GitHub, Google) | unit | `pytest tests/test_settings.py::test_settings_tabs -x` | ❌ Wave 0 |
| SETT-02 | Toggle integration enable/disable, form grays out when disabled | unit | `pytest tests/test_settings.py::test_integration_toggle -x` | ❌ Wave 0 |
| SETT-03 | Encrypt token with Fernet, store in SQLite, decrypt successfully | unit | `pytest tests/test_encryption.py::test_fernet_encrypt_decrypt -x` | ❌ Wave 0 |
| SETT-03 | Migration v4→v5 creates credentials table with proper schema | unit | `pytest tests/test_storage.py::test_schema_v5_credentials_table -x` | ❌ Wave 0 |
| SETT-04 | Jira connection test with valid credentials returns username | integration | `pytest tests/test_integrations.py::test_jira_connection_valid -x` | ❌ Wave 0 |
| SETT-04 | GitHub connection test with valid PAT returns user data | integration | `pytest tests/test_integrations.py::test_github_connection_valid -x` | ❌ Wave 0 |
| SETT-05 | Personality text saved to config.json and loaded on app restart | unit | `pytest tests/test_config.py::test_personality_persistence -x` | ❌ Wave 0 |
| REPO-02 | .gitignore includes Python, IDE, OS patterns | unit | `pytest tests/test_repo_cleanup.py::test_gitignore_patterns -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/test_storage.py tests/test_encryption.py -x` (< 30 sec)
- **Per wave merge:** `pytest tests/ -x` (< 2 min)
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps

- [ ] `tests/test_settings.py` — covers SETT-01, SETT-02 (tab navigation, toggle behavior)
- [ ] `tests/test_encryption.py` — covers SETT-03 (Fernet encrypt/decrypt, key management)
- [ ] `tests/test_storage.py::test_schema_v5_*` — migration v4→v5 tests (append to existing file)
- [ ] `tests/test_integrations.py` — covers SETT-04 (Jira/GitHub connection testing)
- [ ] `tests/test_config.py` — covers SETT-05 (personality text persistence, extends existing if exists)
- [ ] `tests/test_repo_cleanup.py` — covers REPO-02 (.gitignore validation)

All tests should use existing `conftest.py` fixtures (`db_conn`, `tmp_db_path`) and follow established patterns from `tests/test_storage.py`.

## Sources

### Primary (HIGH confidence)

- [Streamlit 1.56.0 Official Docs - st.tabs](https://docs.streamlit.io/develop/api-reference/layout/st.tabs) — Tab API, `default` parameter, disabled widget patterns
- [cryptography 46.0.7 PyPI](https://pypi.org/project/cryptography/) — Latest version, release date (Apr 8, 2026)
- [Fernet Official Docs](https://cryptography.io/en/latest/fernet/) — Fernet encryption API, key generation, security guarantees
- [Jira Cloud REST API - Basic Auth](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/) — Email + API token authentication pattern
- [GitHub REST API - Authentication](https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api?apiVersion=2026-03-10) — PAT authentication with Bearer token, API version header
- [GitHub gitignore/Python.gitignore](https://github.com/github/gitignore/blob/main/Python.gitignore) — Official Python .gitignore template
- [SQLite PRAGMA user_version](https://levlaz.org/sqlite-db-migrations-with-pragma-user_version/) — Migration pattern used in existing codebase

### Secondary (MEDIUM confidence)

- [Streamlit status messages best practices](https://webapps.hsma.co.uk/warnings_errors_success_messages.html) — st.success/st.error/st.warning usage patterns (2026)
- [Python .gitignore best practices](https://www.pythoncentral.io/python-gitignore-clean-repository-management/) — Comprehensive patterns for Python projects
- [pytest fixtures that scale](https://dev.to/peytongreen_dev/pytest-fixtures-that-actually-scale-patterns-from-2-years-of-python-ci-pipelines-3d98) — Fixture scope and teardown patterns
- [SQLite in Testing (2026)](https://oneuptime.com/blog/post/2026-02-02-sqlite-testing/view) — In-memory database testing patterns

### Tertiary (LOW confidence - needs validation in implementation)

- Streamlit widget `disabled` parameter fade-out styling — documented in forum discussions but UX behavior should be tested
- Fernet key rotation with MultiFernet — mentioned in docs but not needed for Phase 10 single-key approach
- pytest-securestore for encrypted test credentials — available but may be overkill for this project's test needs

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — All packages verified in PyPI, versions confirmed current as of April 2026
- Architecture: HIGH — st.tabs API verified in official docs, Fernet pattern from official cryptography docs, PRAGMA user_version is existing pattern in codebase
- Pitfalls: MEDIUM-HIGH — Fernet key loss and Streamlit form lifecycle are well-documented issues; GitHub rate limiting and .gitignore behavior verified; Jira auth requirements confirmed in Atlassian docs

**Research date:** 2026-04-10
**Valid until:** 2026-05-10 (30 days — stack is stable, no fast-moving dependencies)
