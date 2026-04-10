---
phase: 10-settings-foundation
plan: 01
subsystem: backend-data-layer
tags: [encryption, database, credentials, integrations, testing]
dependency_graph:
  requires: []
  provides: [fernet-encryption, credentials-table-v5, credential-crud, personality-config, integration-toggles, jira-connection-test, github-connection-test]
  affects: [settings-ui, integration-pages]
tech_stack:
  added: [cryptography.fernet]
  patterns: [symmetric-encryption, sqlite-migrations, basic-auth, bearer-token]
key_files:
  created:
    - src/local_agent/storage/encryption.py
    - src/local_agent/integrations/__init__.py
    - src/local_agent/integrations/jira.py
    - src/local_agent/integrations/github.py
    - tests/test_encryption.py
    - tests/test_config.py
    - tests/test_integrations.py
  modified:
    - src/local_agent/storage/database.py
    - src/local_agent/storage/models.py
    - src/local_agent/config.py
    - tests/conftest.py
    - pyproject.toml
decisions:
  - Fernet encryption key stored in LOCAL_AGENT_ENCRYPTION_KEY env var or ~/.local-agent/encryption.key file
  - Database migration from v4 to v5 adds credentials table with UNIQUE service constraint and CHECK for 'jira'/'github'
  - Credential data stored as encrypted JSON blob (entire dict encrypted, not individual fields)
  - Integration connection testers use requests library with 10-second timeout
  - Pytest config updated with norecursedirs to prevent test_* function collection from src/
metrics:
  duration_minutes: 5
  tasks_completed: 3
  files_created: 7
  files_modified: 5
  tests_added: 30
  completed_at: "2026-04-10T19:34:01Z"
---

# Phase 10 Plan 01: Backend Data Layer Summary

**One-liner:** Fernet encryption module, SQLite v5 migration with credentials table, config extensions for personality/toggles, and Jira/GitHub connection testers with full test coverage.

## What Was Built

Built the complete backend data layer for Phase 10 settings UI:

1. **Encryption Module** (`encryption.py`):
   - Fernet symmetric encryption with `encrypt_token()`, `decrypt_token()`, `get_fernet_key()`
   - Key management: env var (LOCAL_AGENT_ENCRYPTION_KEY) → file (~/.local-agent/encryption.key) → auto-generate
   - File-based keys saved with 0o600 permissions (user-only read/write)
   - 12 tests covering round-trip encryption, key fallback, empty string validation, InvalidToken handling

2. **Database v5 Migration** (`database.py`):
   - Credentials table with columns: id, service, encrypted_data, created_at, updated_at
   - UNIQUE constraint on service column (prevents duplicate Jira/GitHub entries)
   - CHECK constraint limiting service to ('jira', 'github')
   - Index on service column for fast lookups
   - Migration is idempotent (safe to run multiple times)

3. **Credential CRUD Functions** (`models.py`):
   - `save_credential(conn, service, data)` - encrypts dict as JSON, upserts to credentials table
   - `get_credential(conn, service)` - decrypts and returns dict or None
   - `delete_credential(conn, service)` - removes credential, returns bool
   - ON CONFLICT DO UPDATE for upsert behavior (updated_at timestamp maintained)

4. **Config Extensions** (`config.py`):
   - `get_personality_text()` / `set_personality_text(text)` - chat personality customization
   - Default: "Friendly and helpful. Keep responses concise but thorough."
   - `get_integration_enabled(service)` / `set_integration_enabled(service, enabled)` - toggle state
   - Stored in config.json under `personality` and `integrations.{service}.enabled`

5. **Integration Connection Testers**:
   - **Jira** (`jira.py`): `test_jira_connection(email, api_token, server_url)` → display name
     - Uses Basic Auth (email:token) against /rest/api/3/myself
     - Returns displayName on 200, raises Exception with detailed messages on 401/403/network errors
   - **GitHub** (`github.py`): `test_github_connection(token)` → {username, name}
     - Uses Bearer token against /user endpoint
     - Returns login+name on 200, raises Exception with specific errors for 401/403/network
   - Both use 10-second timeout, descriptive error messages for troubleshooting

6. **Test Coverage**:
   - 30 new tests across 3 test files (test_encryption.py, test_config.py, test_integrations.py)
   - All tests use TDD (Red-Green-Refactor)
   - Mock HTTP responses for integration tests (no real API calls)
   - Fixtures: `mock_encryption_key`, `clean_config` for isolated test environments

## Deviations from Plan

**Auto-fixed Issues:**

**1. [Rule 3 - Blocking] Pytest collecting test_* functions from source code**
- **Found during:** Task 3 (integration testers)
- **Issue:** Pytest was discovering `test_jira_connection()` and `test_github_connection()` functions from src/ directory and treating them as tests (because function names start with `test_`)
- **Fix:** Updated pyproject.toml pytest config to add `norecursedirs = ["src", ".git", ".venv", ".planning"]` and moved imports inside test functions to prevent module-level collection
- **Files modified:** pyproject.toml, tests/test_integrations.py
- **Commit:** a90848e (part of Task 3 commit)

**2. [Rule 2 - Critical] Added mock_encryption_key fixture to conftest.py**
- **Found during:** Task 1 (encryption tests)
- **Issue:** Test file needed a way to set deterministic encryption keys for testing without modifying global state
- **Fix:** Created `mock_encryption_key` fixture that generates test Fernet key and sets it via monkeypatch
- **Files modified:** tests/conftest.py
- **Commit:** 18493dd (Task 1 commit)

No architectural decisions required — all fixes were within auto-fix rules.

## Verification Results

**Unit Tests:**
- All 30 new tests pass (12 encryption, 11 config/CRUD, 7 integrations)
- Full test suite: 193 passed, 4 xfailed, 21 xpassed (no regressions)

**Manual Verification:**
```bash
# Encryption round-trip
pytest tests/test_encryption.py -v  # 12 passed

# Config and credential CRUD
pytest tests/test_config.py -v      # 11 passed

# Integration connection testers
pytest tests/test_integrations.py -v  # 7 passed

# No regressions
pytest tests/ -q                    # 193 passed
```

**Acceptance Criteria Status:**
- ✅ Fernet encryption module encrypts and decrypts tokens
- ✅ Database migrates from v4 to v5 with credentials table
- ✅ Credentials can be saved and retrieved via CRUD functions
- ✅ Config stores personality text and integration toggle state
- ✅ Jira connection test validates email+token against API
- ✅ GitHub connection test validates PAT against API
- ✅ All new tests pass, no regression in existing tests

## Next Steps

**Immediate (Plan 02 - Settings UI):**
- Build 5-tab Streamlit interface (User, General, Jira, GitHub, Google)
- Wire credential forms to save_credential/get_credential functions
- Implement "Save & Test" flow: save credential → call test_*_connection → show banner
- Display masked tokens (e.g., `ghp_****xYz3`)
- Add personality text box on User tab
- Show integration enable/disable toggles

**Future Plans:**
- Plan 03: Repository cleanup (delete Playwright artifacts, audit .gitignore)
- Phase 11: Jira integration (issue sync, JQL queries)
- Phase 12: GitHub integration (repo indexing, PR tracking)

## Self-Check

**Created files exist:**
```bash
✅ FOUND: src/local_agent/storage/encryption.py
✅ FOUND: src/local_agent/integrations/__init__.py
✅ FOUND: src/local_agent/integrations/jira.py
✅ FOUND: src/local_agent/integrations/github.py
✅ FOUND: tests/test_encryption.py
✅ FOUND: tests/test_config.py
✅ FOUND: tests/test_integrations.py
```

**Commits exist:**
```bash
✅ FOUND: 18493dd (Task 1: Fernet encryption and v5 migration)
✅ FOUND: 340019e (Task 2: Config extensions and credential CRUD)
✅ FOUND: a90848e (Task 3: Jira and GitHub connection testers)
```

## Self-Check: PASSED

All files created, all commits verified, no missing items.
