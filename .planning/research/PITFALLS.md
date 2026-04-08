# Pitfalls Research

**Domain:** v3.0 Integrations - Adding Jira Cloud, GitHub, Settings, Scheduled Agents, and Repo Publishing
**Researched:** 2026-04-08
**Confidence:** HIGH

This document focuses on pitfalls specific to v3.0 features. For v1.0-v2.0 pitfalls (UI, calendar, agentic behavior foundations), see git history.

## Critical Pitfalls

### Pitfall 1: Jira Cloud vs Data Center Authentication Confusion

**What goes wrong:**
Developers attempt to use Personal Access Tokens (PATs) with Jira Cloud REST API, causing authentication to fail with 401 errors. Jira Cloud requires API tokens with Basic auth (email + token), while PATs only work with Data Center/Server deployments using Bearer auth.

**Why it happens:**
Documentation often conflates "Jira API" without distinguishing Cloud vs Data Center, and the term "Personal Access Token" appears in both contexts with completely different authentication flows.

**How to avoid:**
- Verify you're using Jira Cloud (not Data Center/Server) before implementation
- For Jira Cloud: use API tokens (created from Atlassian account settings) with Basic auth: `base64(email:api_token)`
- Never use Bearer auth with Jira Cloud - it will fail
- Store API tokens immediately upon creation - Jira won't display them again

**Warning signs:**
- 401 errors despite "correct" credentials
- Authorization headers with "Bearer" prefix for Jira Cloud
- CAPTCHA triggering after multiple failed auth attempts (blocks all API access until resolved)

**Phase to address:**
Phase 1 (Jira Integration Setup) - establish correct auth pattern before building features on top

---

### Pitfall 2: Jira Cloud Username/Email Deprecation

**What goes wrong:**
Code attempts to identify users by email or username, but Jira Cloud API only returns `accountId` fields. Email fields return empty/null unless the user has explicitly made their email public in profile settings.

**Why it happens:**
This change happened in April 2019 for GDPR compliance, but many tutorials and examples still reference the old username/email patterns.

**How to avoid:**
- Always use `accountId` as the user identifier (not email, username, or userKey)
- For JQL queries filtering by user, use `accountId` not email
- If displaying user info, fetch full user objects via `/rest/api/3/user?accountId=X` to get display names
- Never assume email addresses are available from assignee/reporter fields

**Warning signs:**
- Empty/null email fields in API responses
- JQL queries by email returning no results
- User identification logic breaks when users change their privacy settings

**Phase to address:**
Phase 1 (Jira Integration Data Model) - design schema around accountId from the start to avoid migration

---

### Pitfall 3: GitHub REST API Rate Limit Exhaustion from Polling

**What goes wrong:**
Polling multiple repositories every 1-5 minutes quickly exhausts the 5,000 requests/hour limit (authenticated), causing 429 errors and stale data. Teams monitoring 1500+ repos hit limits in minutes.

**Why it happens:**
Each repo check requires multiple endpoints (commits, PRs, issues), and developers underestimate the multiplication factor (10 repos × 3 endpoints × 12 checks/hour = 360 requests/hour minimum).

**How to avoid:**
- Use webhooks instead of polling for real-time events (webhooks don't count against rate limits)
- If polling is required: use conditional requests with ETags - 304 responses don't count against primary rate limit
- Implement differentiated polling intervals: active PRs every 5 min, stale repos every 30+ min
- Always check `X-RateLimit-Remaining` and `X-RateLimit-Reset` headers before making requests
- Make requests serially (not concurrent) with 1+ second gaps for write operations
- Consider GraphQL API for complex queries - can fetch multiple repos' data in a single request

**Warning signs:**
- 429 "Rate limit exceeded" responses
- `X-RateLimit-Remaining` header approaching 0
- Monitoring gaps/stale data during peak hours

**Phase to address:**
Phase 1 (GitHub Integration Architecture) - choose webhook vs polling strategy before implementation

---

### Pitfall 4: Streamlit secrets.toml Committed to Git

**What goes wrong:**
`.streamlit/secrets.toml` containing API tokens, database credentials, and OAuth secrets gets committed to version control, exposing credentials in git history.

**Why it happens:**
The file is created in the project directory during development, and developers forget to add it to `.gitignore` before the first commit. It's stored as plain text for developer convenience.

**How to avoid:**
- Add `.streamlit/secrets.toml` to `.gitignore` BEFORE creating the file
- Use `git status` before every commit to verify no secrets are staged
- Enable GitHub secret scanning and push protection in repository settings
- Set up pre-commit hooks with tools like `gitleaks` or `git-secrets` to block commits containing credentials
- For local development, maintain a `secrets.toml.example` with placeholder values in the repo

**Warning signs:**
- `.streamlit/secrets.toml` appears in `git status` untracked files
- Pre-commit hooks fail with "potential secret detected"
- GitHub sends email alert about exposed token

**Phase to address:**
Phase 0 (Repo Cleanup & Publish Prep) - verify `.gitignore` is correct before any credential creation

---

### Pitfall 5: Git History Contains Secrets Even After Deletion

**What goes wrong:**
After discovering committed secrets, developers delete the file and commit the deletion, assuming the secret is removed. However, the secret remains in git history forever, accessible via any past commit.

**Why it happens:**
Git is a version control system that preserves all history. Deleting a file only adds a new commit removing it from the current state - old commits still contain the secret.

**How to avoid:**
- Assume any secret committed is permanently compromised - rotate it immediately
- Use `git-filter-repo` (not `git filter-branch`, which is deprecated due to pitfalls) to rewrite history and remove secrets
- Take a full backup before running `git-filter-repo` - history rewrites are dangerous
- Coordinate with all collaborators before force-pushing - they'll need to re-clone
- After history rewrite, force-push with `--force-with-lease` (safer than `--force`)
- High risk of recontamination - ensure the secret source (like hardcoded values) is removed before rewriting history

**Warning signs:**
- GitHub secret scanning alerts persist after "deleting" the file
- Old commits accessible via commit hash still show secrets
- Collaborators have divergent history after force-push

**Phase to address:**
Phase 0 (Repo Cleanup & Publish Prep) - audit full git history BEFORE publishing repository

---

### Pitfall 6: Streamlit Background Thread Context Loss

**What goes wrong:**
Background threads (e.g., APScheduler jobs, daemon sync threads) raise "Thread 'X': missing ScriptContext" errors and cannot access `st.session_state` or call Streamlit functions, causing scheduled agents to fail silently or crash.

**Why it happens:**
Streamlit's architecture relies on a synchronous, top-to-bottom script execution model with a ScriptContext that tracks the current request/session. Background threads don't inherit this context automatically.

**How to avoid:**
- Use `from streamlit.runtime.scriptrunner import add_script_run_ctx` to attach context to threads
- Call `add_script_run_ctx(thread)` immediately after creating the thread, before `.start()`
- For APScheduler: wrap job functions to re-establish context on each execution
- Use thread-safe data structures (like `queue.Queue`) to pass results from background threads to main thread
- For SQLite in background threads: create separate connections (SQLite objects can't cross thread boundaries)
- Consider fragments with `st.fragment(run_every="10s")` for simpler use cases instead of custom threading
- Note: Streamlit 1.55.0 (2026) introduced `st.App` with ASGI support, enabling better integration patterns

**Warning signs:**
- "Missing ScriptContext" errors in logs
- Background threads run but don't update UI
- `st.session_state` raises KeyError from background threads
- App freezes or becomes unresponsive

**Phase to address:**
Phase 2 (AI Scheduled Agents) - establish thread context pattern during agent infrastructure setup

---

### Pitfall 7: APScheduler Multiple Instance Proliferation

**What goes wrong:**
In multi-process deployments (e.g., gunicorn with workers, or accidental duplicate processes), each process starts its own APScheduler instance, causing duplicate job execution - scheduled agents run 2x, 3x, or more times.

**Why it happens:**
Streamlit apps restart on code changes, and if cleanup isn't handled properly, old scheduler instances persist. Multi-worker deployments spawn separate schedulers in each worker process.

**How to avoid:**
- Use singleton pattern for scheduler initialization - check if scheduler already exists before creating
- Store scheduler state outside the main script (e.g., in a module imported once)
- For production: use `BackgroundScheduler` with job persistence (e.g., SQLAlchemy jobstore)
- Set `max_instances=1` on job definitions to prevent concurrent runs
- Add `misfire_grace_time` to handle jobs that miss their scheduled time
- Monitor scheduler health - APScheduler jobs cannot recover from database connection loss automatically

**Warning signs:**
- Duplicate notifications or API calls at scheduled times
- Multiple "job started" log entries for single scheduled event
- Database lock errors from concurrent job execution
- Jobs execute during code reload/restart

**Phase to address:**
Phase 2 (AI Scheduled Agents Infrastructure) - implement singleton scheduler before adding jobs

---

### Pitfall 8: Streamlit Session State Lost on Page Reload

**What goes wrong:**
Background tasks complete successfully and update `st.session_state`, but when the user refreshes the browser, all state is lost and task results disappear. Users must re-run long-running tasks.

**Why it happens:**
Streamlit's `st.session_state` is session-scoped and memory-only - browser refresh creates a new session ID, discarding all state. Session State is explicitly not persisted across server crashes or page reloads.

**How to avoid:**
- Persist critical data (task results, agent outputs) to SQLite, not just session_state
- Use `st.cache_data` with TTL for task results that should survive refreshes
- Display "task completed" notifications from database records, not session state
- For scheduled agents: store outputs in `agent_results` table with timestamps
- Consider fragments for displaying persisted results: `st.fragment()` can query DB on each render
- Never rely on session_state for anything that must survive >1 session

**Warning signs:**
- Users report "lost work" after browser refresh
- Background task results vanish on page navigation
- Settings/config lost when user returns later
- Scheduled agent outputs only visible during the session they ran

**Phase to address:**
Phase 2 (AI Scheduled Agents) - design persistent storage for agent results from the start

---

### Pitfall 9: SQLite Database Lock Errors from Concurrent Integration Writes

**What goes wrong:**
Multiple integrations (Gmail sync, Jira sync, GitHub sync) writing to SQLite concurrently causes `sqlite3.OperationalError: database is locked` errors. Writes fail, data is lost, and sync becomes unreliable.

**Why it happens:**
SQLite uses database-level locking - only one writer at a time. Default journal mode serializes writes strictly, causing timeouts when multiple threads/integrations attempt simultaneous writes.

**How to avoid:**
- Enable Write-Ahead Logging (WAL) mode: `cursor.execute('PRAGMA journal_mode = WAL')` - allows concurrent reads and doesn't block readers during writes
- Increase timeout from default 5 seconds: `sqlite3.connect(db_path, timeout=30.0)`
- Use thread-local connections: each integration thread should have its own `sqlite3.connect()` instance
- Implement retry logic with exponential backoff for `SQLITE_BUSY` errors
- For scheduled agents: stagger execution times to reduce write concurrency (e.g., Jira every 5 min, GitHub every 7 min, Gmail every 3 min)
- Consider queue-based architecture (SQLite Worker pattern) where a single thread handles all writes

**Warning signs:**
- "Database is locked" errors in logs
- Integration sync failures under concurrent load
- Missing records after sync completes
- Performance degradation as integration count increases

**Phase to address:**
Phase 1 (Multi-Integration Foundation) - configure WAL mode and connection strategy before adding 2nd integration

---

### Pitfall 10: Expired API Token Crashes Without Graceful Recovery

**What goes wrong:**
API tokens expire (Jira/GitHub tokens can be revoked or expire based on org policy), causing 401 errors that crash sync loops, leaving the app in a broken state with no clear recovery path for users.

**Why it happens:**
Token expiration is treated as a fatal error rather than a recoverable state. No proactive refresh logic exists, and error handling doesn't distinguish "expired token" from other auth failures.

**How to avoid:**
- Implement custom exception hierarchy: `TokenExpiredError`, `TokenInvalidError`, `TokenRefreshError`
- Check token validity proactively before critical operations (if API supports introspection)
- Handle 401 responses distinctly: log to UI-visible error state, prompt user to re-enter token
- Store token creation timestamp and warn users X days before typical expiration
- Never crash on auth errors - degrade gracefully (show stale data + error banner)
- Provide in-app token rotation UI: "Token expired - click here to update"
- For background agents: disable agent and create notification rather than infinite retry loops

**Warning signs:**
- 401 errors causing app crashes or infinite error loops
- No user-facing indication of auth problems
- Background sync stops silently without notification
- Token refresh requires app restart or code changes

**Phase to address:**
Phase 1 (Settings Page - Credential Management) - build token lifecycle handling into settings UI

---

### Pitfall 11: Jira JQL Pagination Defaults Fetch Only First 50 Issues

**What goes wrong:**
JQL queries return incomplete results because pagination isn't implemented. Only first 50 issues appear in the app (Jira's default `maxResults`), causing "missing sprint items" and incorrect metrics.

**Why it happens:**
The Jira Cloud REST API enforces pagination, but developers treat `GET /rest/api/3/search?jql=...` as a single-call operation without checking `total` vs `maxResults` in the response.

**How to avoid:**
- Always implement pagination: use `startAt` and `maxResults` parameters in a loop
- Check response `total` field - if `total > maxResults`, more pages exist
- Legacy approach: increment `startAt` by `maxResults` until all results fetched
- Enhanced approach (v3 API): use `nextPageToken` for cursor-based pagination (supports up to 5,000 issues)
- Set reasonable `maxResults` (50-100) to balance API rate limits vs number of requests
- Use field filtering (`fields=summary,status,assignee`) to reduce payload size and rate limit points consumed

**Warning signs:**
- Sprint view shows exactly 50 issues when sprint has more
- "Where's my issue?" user reports for items beyond page 1
- Response JSON has `total: 127` but only 50 issues in results
- Pagination implemented but stops at arbitrary page limit

**Phase to address:**
Phase 1 (Jira Integration - Data Fetching) - implement pagination in initial sync logic

---

### Pitfall 12: Jira Cloud Rate Limit Points System Misunderstanding

**What goes wrong:**
Integration exceeds Jira Cloud's new points-based rate limits (enforced March 2026) despite making "fewer requests," causing 429 errors and service degradation.

**Why it happens:**
Jira Cloud moved from simple request counting to a points-based model where each API call consumes points based on complexity - large payloads and complex queries cost more points. Developers optimize for "fewer requests" but ignore per-request point costs.

**How to avoid:**
- Understand the points model: data returned, operation complexity, and server resources consumed determine cost
- Use field filtering aggressively: `fields=summary,status` costs fewer points than fetching all fields
- Leverage webhooks for events instead of polling (webhooks don't consume API points)
- Cache responses using ETags and conditional headers (304 responses save points)
- Monitor rate limit headers: `X-RateLimit-Remaining`, `X-RateLimit-Reset`
- Handle 429 responses gracefully: respect `Retry-After` header, implement exponential backoff
- Bulk operations are more efficient than individual calls (fewer round trips, better point efficiency)
- JQL filters reduce points by limiting server-side processing

**Warning signs:**
- 429 errors despite "only" making 100 requests/hour
- Rate limit headers show rapid point depletion
- Complex queries (fetching all fields, no JQL filters) in tight loops
- No caching or conditional request logic

**Phase to address:**
Phase 1 (Jira Integration Architecture) - design API usage pattern with points in mind

---

### Pitfall 13: GitHub GraphQL vs REST Misalignment

**What goes wrong:**
Project starts with REST API for simplicity, but as monitoring scales (10+ repos, fetching PRs + commits + reviews), rate limits are exhausted. Switching to GraphQL mid-project requires significant refactoring.

**Why it happens:**
REST API is easier to start with (simpler authentication, better documentation examples), but doesn't scale well for complex data aggregation. GraphQL requires upfront learning but pays off at scale.

**How to avoid:**
- Choose API approach based on monitoring scope at project start:
  - **Use REST** for: webhooks, simple queries (1-5 repos), file uploads, operations with good caching
  - **Use GraphQL** for: monitoring 10+ repos, complex nested queries (PR + reviews + commits), need for precise field control
- GraphQL advantages: multiple REST calls → single GraphQL request, reduces rate limit pressure
- REST advantages: better HTTP caching, simpler for webhooks, easier debugging
- 2026 best practice: hybrid approach - webhooks (REST) for events, GraphQL for data fetching
- If monitoring orgs with 1500+ repos, GraphQL is essential to stay within limits

**Warning signs:**
- Monitoring 10+ repos with REST and hitting rate limits frequently
- Complex data joins requiring 5+ sequential REST calls
- Considering "just make more requests" as scaling strategy
- Rate limit exhaustion despite conditional requests

**Phase to address:**
Phase 1 (GitHub Integration Architecture) - decide GraphQL vs REST before writing fetching logic

---

### Pitfall 14: Hardcoded Configuration in Streamlit App

**What goes wrong:**
JQL filters, repo lists, sync intervals, and agent prompts are hardcoded in Python files. Users cannot customize behavior without editing code, and each user preference requires a code change + restart.

**Why it happens:**
Settings UI is deferred as "nice to have," and developers hardcode values to "get it working first." Configuration grows organically in scattered constants across multiple files.

**How to avoid:**
- Build settings page FIRST (before adding 2nd/3rd integration) to establish config pattern
- Store all user preferences in SQLite `settings` table, not code constants
- Provide sensible defaults but allow UI overrides for:
  - JQL filters for sprint queries
  - GitHub repo watch list
  - Sync intervals per integration
  - Agent schedules and prompts
  - Notification preferences
- Use `st.session_state` + database pattern: settings load once per session, writes persist to DB
- Validate settings on save: test JQL syntax, verify repo access, validate cron expressions
- Never require app restart for settings changes - re-initialize integrations on config save

**Warning signs:**
- Constants like `JIRA_PROJECT = "PROJ"` scattered across files
- "How do I change X?" user questions requiring code explanations
- Each team member needs a fork with different hardcoded values
- Settings changes require developer intervention

**Phase to address:**
Phase 1 (Settings Page Foundation) - build settings infrastructure before integration complexity grows

---

### Pitfall 15: Repo Publishing Checklist Incompleteness

**What goes wrong:**
Repository is published to GitHub but contains embarrassing or problematic content: temp files, API tokens in old commits, internal company references, poor documentation, or missing LICENSE file.

**Why it happens:**
Publishing checklist is rushed or incomplete. Developers focus on "does it run?" and overlook "is it ready for public consumption?"

**How to avoid:**
Pre-publish checklist (Phase 0 - Repo Cleanup):
- [ ] Audit full git history for secrets (use `gitleaks` or GitHub secret scanning)
- [ ] Add comprehensive `.gitignore`: `*.pyc`, `__pycache__/`, `.env`, `.streamlit/secrets.toml`, `*.db`, `.vscode/`, `.DS_Store`
- [ ] Remove internal references: company names, internal URLs, employee names (unless public contributors)
- [ ] Review README: clear project description, installation steps, usage examples, screenshot/demo
- [ ] Add LICENSE file (e.g., MIT, Apache 2.0) - required for open source
- [ ] Add CONTRIBUTING.md if accepting contributions
- [ ] Clean temp files: `*.tmp`, `test_*.db`, `scratch/`, `notes.txt`
- [ ] Document environment variables needed: provide `.env.example` with placeholders
- [ ] Test installation from scratch in fresh virtualenv
- [ ] Set up GitHub Actions CI (optional but professional): linting, tests
- [ ] Configure GitHub settings: description, topics, disable wiki if unused
- [ ] Create initial GitHub release/tag if versioning

**Warning signs:**
- "How do I run this?" issues immediately after publishing
- GitHub secret scanning alerts on first push
- Embarrassing files discovered in public repo
- No clear installation instructions

**Phase to address:**
Phase 0 (Repo Cleanup & Publish) - complete full checklist before `git push --force`

---

### Pitfall 16: Integration Data Inconsistency from Bidirectional Sync Conflicts

**What goes wrong:**
When Jira and GitHub both reference the same work item (e.g., Jira issue linked to GitHub PR), data updates in one system don't propagate to the other, causing stale/conflicting information displayed in the app.

**Why it happens:**
Bidirectional sync is significantly more complex than unidirectional polling. Requires conflict resolution logic, field mapping, and handling cases where the same data is modified in both systems simultaneously.

**How to avoid:**
- For v3.0: implement read-only integration - display data from each system separately, no write-back
- If bidirectional sync needed later: implement conflict resolution mechanism (last-write-wins, user-prompted resolution, etc.)
- Standardize error handling with normalization layer - application logic shouldn't depend on API-specific error formats
- Display timestamps for all synced data: "Last updated from Jira: 2 min ago"
- When displaying related items (Jira issue + GitHub PR), clearly indicate they're separate data sources
- Implement "refresh" button per integration to manually trigger sync when data looks stale

**Warning signs:**
- Users report "data doesn't match" between app and Jira/GitHub
- Stale data persists despite syncs completing
- Conflicting status shown for same work item
- No indication of when data was last synced

**Phase to address:**
Phase 1 (Integration Architecture) - decide sync direction and conflict handling strategy upfront

---

### Pitfall 17: Streamlit Server Restart Clears Background Task State

**What goes wrong:**
Scheduled agents are configured and running, but when Streamlit restarts (code change, manual restart, crash), all scheduled jobs are lost and don't resume automatically. Users must manually re-configure agents.

**Why it happens:**
APScheduler stores job definitions in memory by default. When the Python process terminates, all job state is lost. Streamlit's hot-reload on code changes kills the process.

**How to avoid:**
- Persist scheduler configuration to SQLite: store job definitions (schedule, prompt, enabled status) in `scheduled_agents` table
- On app startup, check database for configured agents and re-register them with APScheduler
- Use jobstore with persistence (e.g., SQLAlchemyJobStore) for APScheduler to survive restarts
- Implement "Auto-start on launch" toggle for each agent in settings
- Display agent status in UI: "Running", "Stopped", "Last run: X min ago"
- Test restart scenarios: modify code, verify agents resume automatically

**Warning signs:**
- Agents stop running after code changes
- "Why did my daily summary stop?" user questions
- No jobs in APScheduler after restart despite database having configurations
- Manual intervention needed to restart agents

**Phase to address:**
Phase 2 (AI Scheduled Agents) - implement persistence for job definitions from the start

---

### Pitfall 18: Missing No-Admin Jira Workarounds for End-User-Only Access

**What goes wrong:**
Features assume Jira admin privileges (creating webhooks, custom fields, automation rules), but user only has end-user access, causing "403 Forbidden" errors on setup attempts.

**Why it happens:**
Many Jira integration tutorials assume admin access. PAT auth doesn't automatically grant admin privileges - it inherits the creating user's permissions.

**How to avoid:**
- Design for end-user permissions only: use JQL queries, read issue data, no webhooks/automation
- Test with a non-admin Jira account during development
- For features requiring admin access, provide clear error: "This feature requires Jira admin privileges - contact your Jira administrator"
- Document required permissions in README and settings page
- Implement permission check on first sync: attempt to read user's permissions via `/rest/api/3/mypermissions`
- Provide alternative approaches: polling instead of webhooks (since user can't create webhooks)

**Warning signs:**
- 403 errors when attempting to create webhooks or custom fields
- User reports "I can see this in Jira but not in the app"
- Features work for some users (admins) but not others (end-users)

**Phase to address:**
Phase 1 (Jira Integration Design) - verify all features work with end-user-only permissions

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Polling instead of webhooks | Easier to implement, no server setup | Rate limit exhaustion, stale data, poor scalability | MVP with <5 repos, <10 min intervals |
| Hardcoded JQL/repo lists | Faster initial development | Code changes for every user preference, scattered config | Never - settings UI should be phase 1 |
| Single SQLite connection shared across threads | Simpler code, fewer objects | Database lock errors, data loss, scaling limits | Never with concurrent integrations |
| No token expiration handling | Simpler auth logic | Silent failures, poor UX, no recovery path | Never - auth failures are inevitable |
| Storing agent results only in session_state | Easy state management | Data loss on refresh, no history, no debugging | Never - always persist task results |
| Using REST for 50+ repo monitoring | Familiar API, easier debugging | Rate limit exhaustion, slow queries | Use GraphQL for >10 repos |
| Skipping WAL mode for SQLite | Default configuration | Write conflicts with 2+ integrations | Never with concurrent writes |
| No pagination for Jira queries | Simpler code, fewer requests | Missing data, incorrect metrics | Never - always paginate |
| Background threads without add_script_run_ctx | Works in simple cases | ScriptContext errors, unreliable state access | Never - always add context |
| In-memory only APScheduler | Easier setup | Jobs lost on restart, manual reconfiguration | Never - persist job definitions |

---

## Integration Gotchas

Common mistakes when connecting to external services.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Jira Cloud | Using PAT auth or Bearer tokens | Use API tokens with Basic auth: `base64(email:api_token)` |
| Jira Cloud | Identifying users by email | Always use `accountId` - email may be private/null |
| Jira Cloud | Fetching all JQL results in one call | Implement pagination with `startAt`/`maxResults` or `nextPageToken` |
| Jira Cloud | Ignoring points-based rate limits | Use field filtering, caching, webhooks to reduce point consumption |
| Jira Cloud | Assuming admin access for webhooks | Design for end-user permissions - use polling, not webhooks |
| GitHub | Polling for every update | Use webhooks for events, save polling for data aggregation |
| GitHub | Using REST for 50+ repo monitoring | Switch to GraphQL for multi-repo queries to reduce requests |
| GitHub | Ignoring ETag headers | Implement conditional requests - 304 responses don't count against limits |
| Streamlit | Storing secrets in session_state | Use `st.secrets` from `.streamlit/secrets.toml` (and .gitignore it) |
| Streamlit | Background threads without context | Always call `add_script_run_ctx(thread)` before `thread.start()` |
| APScheduler | Creating scheduler in main script | Use singleton pattern, module-level scheduler to prevent duplicates |
| APScheduler | No job persistence | Store job definitions in DB, re-register on startup |
| SQLite | Default journal mode with concurrent writes | Enable WAL mode: `PRAGMA journal_mode = WAL` |
| All APIs | Treating 401 as fatal error | Implement graceful degradation, prompt for token refresh |

---

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Polling GitHub REST API | Initial queries fast, then 429 errors | Use webhooks + GraphQL for data fetching | >10 repos or <10 min intervals |
| Fetching all Jira fields | First page loads fine, then slow/429s | Use field filtering: `fields=summary,status,assignee` | >100 issues or frequent syncs |
| No JQL pagination | "Where's my 51st issue?" | Always paginate - loop until `startAt + maxResults >= total` | Sprints with >50 issues |
| SQLite default journal mode | Works with 1 integration, fails with 3+ | Enable WAL mode from the start | 2+ concurrent write threads |
| Session state for all data | Fast initially, then lost on refresh | Persist critical data to SQLite, cache with TTL | User expectations for persistence |
| No rate limit monitoring | Works until it doesn't | Check `X-RateLimit-Remaining`, implement backoff | Production with multiple users |
| Sync all repos on every poll | Fast with 5 repos, timeout with 50 | Differentiated intervals: active repos every 5 min, stale every 30 min | >20 repos monitored |
| Serial API calls in loop | Fine for 10 items, slow for 100+ | Use batch endpoints, GraphQL for aggregation | >50 items per sync |
| No APScheduler misfire handling | Works with regular executions | Set `misfire_grace_time`, handle missed executions | Jobs that run during restarts |

---

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Committing `.streamlit/secrets.toml` | All API tokens exposed in git history | Add to `.gitignore` BEFORE creating, use pre-commit hooks |
| Deleting secrets without history rewrite | Secrets remain in old commits forever | Use `git-filter-repo` to rewrite history, rotate tokens immediately |
| Storing tokens in session_state | Tokens logged/cached, visible in browser dev tools | Use `st.secrets` exclusively, never put tokens in session state |
| No token expiration detection | Silent failures, no user notification | Custom exception handling for 401, prompt for token refresh |
| Hardcoded tokens in code | Tokens in git, visible in logs/errors | Always load from `st.secrets` or environment variables |
| Sharing single token across team | No audit trail, token revocation affects all | Each user should use their own Jira/GitHub PAT |
| No secret scanning before publish | Tokens exposed publicly on first push | Run `gitleaks`, enable GitHub secret scanning BEFORE publishing |
| Plain-text token storage in SQLite | Database file contains credentials | Use `st.secrets` for tokens, only store metadata in DB |
| Force-push without backup | Permanent data loss if history rewrite fails | Always take full backup before `git-filter-repo` |

---

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| No feedback when token expires | Silent failures, "why isn't it syncing?" | Show banner: "GitHub token expired - click to update" |
| Background agent runs silently | Users don't know if agent is working | Store results in DB, show "last run" timestamp in UI |
| All settings in secrets.toml | Non-technical users can't configure | Settings page for preferences, secrets.toml only for tokens |
| Session state for task results | Work lost on refresh, frustration | Persist results to DB, display from permanent storage |
| No sync status indicators | "Is it broken or just slow?" | Show "Last synced: 2 min ago" for each integration |
| Error messages show raw API responses | "422 Unprocessable Entity" confuses users | Translate to user-friendly: "Invalid JQL syntax in sprint filter" |
| Concurrent sync blocks UI | App freezes during Jira/GitHub sync | Run syncs in background threads, show progress indicators |
| No validation on settings save | Users enter bad JQL, sync fails silently | Validate JQL/repo access on save, show immediate feedback |
| Agent outputs only in logs | Users must check terminal/files | Create notifications table, show in-app notification feed |
| No indication of required permissions | 403 errors without explanation | Check permissions on setup, explain "requires admin" clearly |

---

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **Jira integration:** Often missing pagination - verify JQL queries handle >50 issues
- [ ] **Jira integration:** Often using wrong auth - verify Basic auth with API token, not Bearer/PAT
- [ ] **Jira integration:** Often using email for users - verify all user references use `accountId`
- [ ] **GitHub integration:** Often missing rate limit handling - verify 429 response logic exists
- [ ] **GitHub integration:** Often missing ETag caching - verify conditional requests implemented
- [ ] **Settings page:** Often missing validation - verify invalid JQL/repo names are caught
- [ ] **Settings page:** Often missing token expiration UI - verify 401 errors prompt token refresh
- [ ] **Background agents:** Often missing ScriptContext - verify `add_script_run_ctx()` is called
- [ ] **Background agents:** Often missing persistence - verify jobs resume after restart
- [ ] **Token auth:** Often missing expiration handling - verify 401 errors prompt token refresh
- [ ] **SQLite writes:** Often missing WAL mode - verify `PRAGMA journal_mode = WAL` is set
- [ ] **API responses:** Often missing pagination - verify all list endpoints loop until complete
- [ ] **Repo publishing:** Often missing .gitignore - verify secrets.toml and .env are excluded
- [ ] **Repo publishing:** Often missing history audit - verify `gitleaks` scan shows no secrets
- [ ] **Scheduled tasks:** Often missing singleton pattern - verify scheduler isn't created per-request
- [ ] **Session data:** Often using session_state only - verify critical data persists to DB

---

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Secrets committed to git | HIGH | 1. Rotate all exposed tokens immediately, 2. `git-filter-repo` to rewrite history, 3. Force-push with `--force-with-lease`, 4. All collaborators re-clone, 5. Enable secret scanning |
| Wrong Jira auth (PAT vs API token) | LOW | 1. Create API token from Atlassian account settings, 2. Update secrets.toml with `email:token`, 3. Change auth to Basic (not Bearer), 4. Test with single API call |
| GitHub rate limit exhausted | MEDIUM | 1. Wait for reset (check `X-RateLimit-Reset` header), 2. Implement conditional requests with ETags, 3. Add differentiated polling intervals, 4. Consider webhooks, 5. Switch to GraphQL for multi-repo |
| Database locked errors | MEDIUM | 1. Enable WAL mode: `PRAGMA journal_mode = WAL`, 2. Increase timeout to 30s, 3. Ensure thread-local connections, 4. Add retry logic with exponential backoff |
| Missing ScriptContext in threads | LOW | 1. Import `add_script_run_ctx` from `streamlit.runtime.scriptrunner`, 2. Call on thread before `.start()`, 3. Restart app to clear old threads |
| Token expired, sync broken | LOW | 1. Add UI to settings page for token refresh, 2. User enters new token, 3. Update secrets.toml, 4. Restart background sync |
| Duplicate APScheduler instances | MEDIUM | 1. Implement singleton: module-level scheduler, 2. Add startup check for existing scheduler, 3. Set `max_instances=1` on jobs, 4. Restart app cleanly |
| Session state lost, work gone | MEDIUM | 1. Migrate critical data to SQLite tables, 2. Change UI to load from DB not session_state, 3. Add "restore previous session" feature |
| Published repo has secrets | HIGH | 1. Rotate tokens immediately, 2. Make repo private temporarily, 3. `git-filter-repo` to clean history, 4. Force-push, 5. Re-publish with clean history |
| Incomplete Jira results (no pagination) | LOW | 1. Implement pagination loop with `startAt`/`maxResults`, 2. Re-sync affected data, 3. Add test for >50 items |
| Agents lost on restart | LOW | 1. Create `scheduled_agents` table, 2. Store job configs in DB, 3. Re-register jobs on startup from DB, 4. Test restart scenario |

---

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Secrets in git | Phase 0 (Repo Cleanup) | Run `gitleaks`, verify `.gitignore` has secrets.toml, check git history |
| Jira auth confusion | Phase 1 (Jira Setup) | Test auth with `/rest/api/3/myself` endpoint, verify 200 response |
| accountId vs email | Phase 1 (Jira Data Model) | Schema uses accountId columns, JQL uses accountId filters |
| GitHub rate limits | Phase 1 (GitHub Architecture) | Test with 20 repos, verify no 429s, check header monitoring logic |
| secrets.toml committed | Phase 0 (Pre-publish) | `.streamlit/secrets.toml` in .gitignore, pre-commit hook blocks it |
| Thread context missing | Phase 2 (Agent Infrastructure) | Test agent execution, verify no ScriptContext errors in logs |
| APScheduler duplicates | Phase 2 (Scheduler Setup) | Restart app 3x, verify single job execution each time |
| Session state loss | Phase 2 (Agent Results Storage) | Refresh browser, verify agent outputs still visible |
| SQLite locks | Phase 1 (Multi-Integration) | Run all integrations concurrently, verify no lock errors |
| Token expiration | Phase 1 (Settings Page) | Expire token manually, verify UI prompts refresh |
| Jira pagination | Phase 1 (Jira Sync) | Create test sprint with 75 issues, verify all appear |
| Rate limit points | Phase 1 (Jira API Usage) | Monitor X-RateLimit headers during sync, verify point efficiency |
| GraphQL vs REST | Phase 1 (GitHub Design) | Document choice, test at target scale (10+ repos) |
| Hardcoded config | Phase 1 (Settings Page) | All configs in DB, no code changes needed for user preferences |
| Publish checklist | Phase 0 (Cleanup) | Complete all checklist items, fresh install test |
| No-admin workarounds | Phase 1 (Jira Design) | Test with non-admin account, verify all features work |
| Agent persistence | Phase 2 (Scheduler Setup) | Restart app, verify agents resume from DB config |
| Sync conflicts | Phase 1 (Integration Architecture) | Document read-only design, display source timestamps |

---

## Sources

### Jira Cloud API
- [Basic auth for REST APIs - Atlassian](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/)
- [Rate limiting - Jira Cloud platform](https://developer.atlassian.com/cloud/jira/platform/rate-limiting/)
- [REST API migration guide - username/userkey deprecation](https://developer.atlassian.com/cloud/jira/platform/deprecation-notice-user-privacy-api-migration-guide/)
- [Master Jira API GET Issue: The Complete 2026 Integration Guide | Airbyte](https://airbyte.com/data-engineering-resources/jira-api-get-issue)
- [Optimizing Data Retrieval with /rest/api/3/search/jql Pagination](https://community.atlassian.com/forums/Jira-questions/Optimizing-Data-Retrieval-with-rest-api-3-search-jql-Pagination/qaq-p/2957628)

### GitHub API
- [Best practices for using the REST API - GitHub Docs](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)
- [Rate limits for the REST API - GitHub Docs](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
- [Comparing GitHub's REST API and GraphQL API - GitHub Docs](https://docs.github.com/en/rest/about-the-rest-api/comparing-githubs-rest-api-and-graphql-api)
- [Best practices for handling rate limits when using the REST API](https://github.com/orgs/community/discussions/156480)
- [GraphQL vs REST vs gRPC in 2026](https://devstarsj.github.io/2026/03/17/graphql-vs-rest-vs-grpc-comparison-2026/)

### Streamlit & Python
- [Secrets management - Streamlit Docs](https://docs.streamlit.io/develop/concepts/connections/secrets-management)
- [Threading in Streamlit - Streamlit Docs](https://docs.streamlit.io/develop/concepts/design/multithreading)
- [Session State - Streamlit Docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state)
- [Issue with Handling Background Tasks in Streamlit](https://discuss.streamlit.io/t/issue-with-handling-background-tasks-in-streamlit/49431)
- [Common mistakes with using APScheduler](https://sepgh.medium.com/common-mistakes-with-using-apscheduler-in-your-python-and-django-applications-100b289b812c)
- [Streamlit 2026 release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026)

### API Security & Token Management
- [How to Fix 'Expired Token' Errors in OAuth2](https://oneuptime.com/blog/post/2026-01-24-oauth2-expired-token-errors/view)
- [Refresh Token Rotation | CodeSignal Learn](https://codesignal.com/learn/courses/preventing-refresh-token-abuse-in-your-python-rest-api/lessons/refresh-token-rotation)
- [Hardening OAuth Tokens in API Security](https://www.clutchevents.co/resources/hardening-oauth-tokens-in-api-security-token-expiry-rotation-and-revocation-best-practices)

### Database Concurrency
- [SQLite Worker: Supercharge Your SQLite Performance](https://medium.com/@roshanlamichhane/sqlite-worker-supercharge-your-sqlite-performance-in-multi-threaded-python-applications-01e2e43cc406)
- [Parallel read and write in SQLite - skoumal](https://www.skoumal.com/en/parallel-read-and-write-in-sqlite/)
- [File Locking And Concurrency In SQLite Version 3](https://sqlite.org/lockingv3.html)
- [Using multiprocessing and sqlite3 together - Ethan Typing](https://emmatyping.dev/concurrent-sqlite/)

### Git Security
- [Removing sensitive data from a repository - GitHub Docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
- [How to Remove Secrets from Git History Safely](https://techcommunity.microsoft.com/blog/azureinfrastructureblog/how-to-safely-remove-secrets-from-your-git-history-the-right-way/4464722)
- [git-filter-repo: Remove Sensitive Information from Git History](https://nimbusintelligence.com/2024/02/git-filter-repo-remove-sensitive-information-from-git-history-with/)
- [GitHub Secret Scanning 2026: New Patterns, Push Protection](https://www.buildmvpfast.com/blog/github-secret-scanning-pattern-updates-devops-2026)

### Integration Patterns
- [Managing Multiple API Integrations: 6 Challenges & How to Solve Them | Theneo Blog](https://www.theneo.io/blog/managing-multiple-api-integrations-challenges-solutions)
- [What is a bidirectional sync? Here's what you should know](https://www.merge.dev/blog/bidirectional-synchronization)
- [How to Manage Multiple API Integrations Efficiently](https://apidog.com/blog/manage-multiple-api-integrations/)

---

*Pitfalls research for: v3.0 Integration Features (Jira, GitHub, Settings, Agents, Repo Publishing)*
*Researched: 2026-04-08*
*Confidence: HIGH - All findings verified with official documentation and 2026 sources*
