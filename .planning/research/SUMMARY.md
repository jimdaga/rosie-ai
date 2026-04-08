# Project Research Summary

**Project:** Local Agent (Rosie) v3.0 - Integrations & Scheduled Agents
**Domain:** Developer productivity hub with workspace integrations
**Researched:** 2026-04-08
**Confidence:** HIGH

## Executive Summary

v3.0 transforms Local Agent from a personal email/calendar assistant into a full developer productivity hub by adding four major integration categories: Jira Cloud sprint tracking, GitHub repository monitoring, comprehensive settings management, and autonomous AI scheduled agents. The existing architecture (Streamlit + SQLite + SyncDaemon pattern + ChromaDB RAG) provides a solid foundation that extends naturally with new sync daemons, schema migrations, and PAT-based authentication.

The recommended approach follows a strict dependency order: settings infrastructure must ship first to provide credential storage and configuration UI for all integrations; Jira integration validates the PAT auth pattern; GitHub reuses this pattern while adding AI summarization; scheduled agents ship last as they depend on all data sources. All integrations use unidirectional sync (external → local) to avoid bidirectional conflict complexity. SQLite WAL mode enables concurrent writes from multiple sync daemons, and APScheduler provides in-process job scheduling without external dependencies.

Key risks center on authentication confusion (Jira Cloud uses API tokens with Basic auth, NOT PATs), concurrent database writes (requires WAL mode from day one), and background thread context management in Streamlit. These are all well-documented pitfalls with clear prevention strategies. The architecture mirrors existing Gmail/Calendar sync patterns, making implementation straightforward but requiring careful attention to rate limiting, pagination, and graceful token expiration handling.

## Key Findings

### Recommended Stack

v3.0 extends the existing Python 3.13 + Streamlit + SQLite + ChromaDB stack with API client libraries and scheduling infrastructure. All additions integrate with established patterns rather than requiring architectural changes.

**Core technologies:**
- **jira (3.10.5)**: Jira Cloud REST API client — industry-standard Python library with PAT auth support, comprehensive issue/sprint coverage, actively maintained by pycontribs community
- **PyGithub (2.9.0)**: GitHub REST API v3 client — official typed library, supports PAT auth, comprehensive repo/PR/issue coverage, Python 3.9-3.14 compatible (released Mar 2026)
- **APScheduler (3.11.2)**: In-process job scheduler — production-ready with cron triggers, SQLite persistence for job state, simpler than Celery for single-process use case, battle-tested in Streamlit apps
- **cryptography**: Fernet encryption for PAT storage — industry-standard symmetric encryption for local credential storage
- **pytest-asyncio (1.3.0+)**: Async test support for scheduled agents

**Critical authentication pattern:**
- Jira Cloud requires API tokens (email:token) with Basic auth — PATs only work with Data Center deployments
- GitHub uses fine-grained PATs with Bearer auth
- All credentials encrypted at rest with Fernet, stored in SQLite config tables

**Integration with existing stack:**
- SQLite schema migrations (v4 → v8) add settings, jira_issues, github_prs, scheduled_agents, notifications tables
- Reuses SyncDaemon pattern for Jira/GitHub background sync
- Extends st.Page + st.navigation for settings sub-pages
- ChromaDB indexes Jira issues and GitHub PRs for RAG queries
- Cached resource pattern in resources.py for API clients

### Expected Features

v3.0 delivers four integration areas with clear prioritization based on user value and implementation dependencies.

**Must have (table stakes):**
- Settings page with per-integration tabs (Jira, GitHub, General) and encrypted credential storage
- Jira sprint sync with active sprint cards displayed on tasks page
- GitHub PR tracking with open PRs for configured repos
- Daily summary agent (scheduled at 8am, queries emails/tasks/calendar/Jira/GitHub)
- Notification center for agent results and system alerts
- Connection testing for API tokens on settings save

**Should have (competitive):**
- AI summaries of Jira sprint scope ("What's in the current sprint?")
- AI PR summaries ("Summarize PR #42") with Claude-generated intent/changes
- Cross-context linking (email ↔ Jira, email ↔ GitHub via parsed keys/URLs)
- Proactive alerts (sprint ending, PRs awaiting review)
- Chat personality customization (tone, formality preferences)
- Activity feed for GitHub (commits, PR updates, recent events)

**Defer (v2+):**
- Sprint burndown charts (high complexity, low value vs effort)
- Bi-directional sync (conflict resolution complexity, last-write-wins data loss risk)
- Webhook-based real-time sync (requires public endpoint, local app architecture conflict)
- Multi-account support (schema complexity for edge case)
- Full code browsing in local UI (duplicates GitHub UI)

**Anti-features identified (avoid entirely):**
- Bi-directional sync between local and Jira/GitHub (unmanageable conflict complexity)
- Inline PR commenting (GitHub's review UI is superior)
- Custom Jira field syncing (org-specific, brittle mapping)
- 24/7 background agents without app running (battery drain, requires systemd/launchd)

### Architecture Approach

v3.0 follows the established v1.0-v2.0 architectural patterns: SQLite with PRAGMA user_version migrations, cached resources with @st.cache_resource, multi-page Streamlit with st.navigation, and background threading via SyncDaemon. All new features extend existing patterns rather than introducing new architectural paradigms.

**Major components:**

1. **Per-integration sync daemons** — JiraSyncDaemon (30min), GitHubSyncDaemon (15min) run in background threads, poll APIs, write to SQLite with exponential backoff on errors
2. **Settings infrastructure** — Multi-tab UI with per-integration pages, encrypted credential storage using Fernet, SQLite settings/config tables, connection validation on save
3. **Schema migrations (v4→v8)** — user_preferences, jira_config/issues, github_config/repos/prs/activity, scheduled_agents/runs, notifications tables
4. **Agent scheduler** — APScheduler BackgroundScheduler with SQLite jobstore persistence, cron triggers for scheduled prompts, reuses existing query engine for agent execution
5. **Notification system** — notifications table for agent results/sync errors/system alerts, st.toast() UI component for unread notifications

**Data flow:**
- Background daemons poll external APIs → write to SQLite + ChromaDB
- Streamlit pages read from SQLite/ChromaDB via cached resources
- Scheduled agents execute via APScheduler → run_query() → store results in notifications table
- Settings page writes to config tables → invalidates cached clients → reinitializes integrations

**Critical patterns:**
- WAL mode for SQLite (concurrent reads + single writer, required for multiple sync daemons)
- Thread-local connections (each daemon gets own sqlite3.connect() to avoid cross-thread issues)
- Streamlit thread context via add_script_run_ctx() for background threads
- Singleton scheduler pattern to prevent duplicate APScheduler instances

### Critical Pitfalls

1. **Jira Cloud vs Data Center auth confusion** — Jira Cloud requires API tokens (email:token) with Basic auth; PATs with Bearer auth only work for Data Center. Verify deployment type before implementation, store API tokens immediately (Jira won't display again). Prevention: test auth with `/rest/api/3/myself` endpoint in Phase 1.

2. **SQLite database locks from concurrent writes** — Multiple sync daemons writing simultaneously causes `database is locked` errors. Prevention: enable WAL mode (`PRAGMA journal_mode=WAL`) and use thread-local connections from the start. Configure in Phase 1 before adding 2nd integration.

3. **Streamlit background thread context loss** — APScheduler jobs and daemon threads raise "missing ScriptContext" errors without proper context attachment. Prevention: call `add_script_run_ctx(thread)` immediately after creating threads, before `.start()`. Establish pattern in Phase 2 agent infrastructure.

4. **GitHub REST API rate limit exhaustion** — Polling 10+ repos every 5 minutes exhausts 5,000 requests/hour limit. Prevention: use conditional requests with ETags (304 responses don't count), implement differentiated intervals (active PRs 5min, stale repos 30min), monitor X-RateLimit-Remaining header. Consider GraphQL for >10 repos.

5. **Secrets committed to git history** — `.streamlit/secrets.toml` containing API tokens gets committed, exposing credentials forever even after deletion. Prevention: add to `.gitignore` BEFORE creating file, use pre-commit hooks (gitleaks), enable GitHub secret scanning. Address in Phase 0 repo cleanup.

6. **Jira JQL pagination missing** — Default 50 results returned, causing "missing sprint items" for larger sprints. Prevention: implement pagination with startAt/maxResults loop, check response.total vs results length. Implement in Phase 1 initial sync logic.

7. **Token expiration without graceful recovery** — Expired Jira/GitHub tokens crash sync loops with 401 errors, no user-facing recovery path. Prevention: handle 401 distinctly, prompt token refresh in settings UI, degrade gracefully with stale data + error banner. Build into Phase 1 settings page.

8. **APScheduler instance proliferation** — Streamlit restarts create duplicate scheduler instances, causing jobs to run 2x-3x. Prevention: singleton pattern (module-level scheduler), check existing instance before creating, set max_instances=1 on jobs. Implement in Phase 2 scheduler setup.

## Implications for Roadmap

Based on research, the dependency graph dictates a strict phase ordering where settings infrastructure is the critical path that unblocks all integration work.

### Phase 1: Settings Infrastructure & Foundation
**Rationale:** Settings infrastructure blocks all integration work. Without credential storage, encrypted PAT management, and per-integration config UI, Jira and GitHub integrations cannot be implemented or tested end-to-end. Building this first establishes the configuration pattern all other integrations follow.

**Delivers:**
- Multi-tab settings page with per-integration sub-pages (Jira, GitHub, General)
- Encrypted credential storage using Fernet (settings/config tables in SQLite)
- User preferences table (chat personality, sync intervals, notification settings)
- Connection testing framework (validate tokens on save with test API call)
- SQLite WAL mode configuration for concurrent writes

**Addresses features:**
- Settings page architecture (must-have)
- Encrypted credential storage (must-have)
- Chat personality customization (should-have)

**Avoids pitfalls:**
- Secrets committed to git (Phase 0 verification)
- Hardcoded configuration scattered across files
- SQLite lock errors from concurrent writes (WAL mode configured early)

**Uses stack:**
- cryptography library for Fernet encryption
- SQLite schema migration to v7 (user_preferences table)
- Streamlit st.tabs() for settings sub-pages

### Phase 2: Jira Cloud Integration
**Rationale:** Jira integration validates the PAT auth pattern and sync daemon approach that GitHub will reuse. It's simpler than GitHub (single board focus) and demonstrates per-integration settings in action. Highest user value for work tracking.

**Delivers:**
- Jira API token authentication with Basic auth (NOT PATs)
- Sprint board sync (active sprint issues → SQLite jira_issues table)
- JiraSyncDaemon with 30min polling interval
- Sprint cards displayed on tasks page
- AI summary tool ("What's in the current sprint?")

**Addresses features:**
- Jira sprint sync (must-have)
- Jira settings tab (must-have)
- AI sprint summaries (should-have)

**Avoids pitfalls:**
- Jira Cloud auth confusion (use API tokens, test early)
- JQL pagination missing (implement from start)
- accountId vs email (design schema around accountId)
- Jira rate limit points (use field filtering, respect headers)

**Uses stack:**
- jira library (3.10.5) for API client
- SQLite migration to v5 (jira_config, jira_issues tables)
- Reuses SyncDaemon pattern from Gmail sync
- ChromaDB for indexing Jira issue descriptions

**Implements architecture:**
- Per-integration sync daemon component
- Cached resource pattern for jira_client
- Settings page Jira tab

### Phase 3: GitHub Integration
**Rationale:** Builds on Jira's PAT auth pattern, adds AI summarization capability, introduces activity feed pattern. GitHub critical for developer workflow, completes integration story.

**Delivers:**
- GitHub fine-grained PAT authentication with Bearer auth
- Repository monitoring (configurable repo list in settings)
- PR tracking with open/merged states
- GitHubSyncDaemon with 15min polling interval
- AI PR summaries using Claude
- Activity feed (commits, PR updates, events)

**Addresses features:**
- GitHub PR tracking (must-have)
- GitHub settings tab (must-have)
- AI PR summaries (should-have)
- Activity feed (should-have)
- Cross-context linking email↔GitHub (should-have)

**Avoids pitfalls:**
- GitHub rate limit exhaustion (ETag caching, differentiated intervals)
- REST vs GraphQL choice (document decision, test at scale)
- Token expiration handling (reuse pattern from Jira phase)

**Uses stack:**
- PyGithub library (2.9.0) for API client
- SQLite migration to v6 (github_config, repos, prs, activity tables)
- AnthropicVertex for AI PR summaries
- ChromaDB for PR/commit message indexing

**Implements architecture:**
- Second sync daemon following established pattern
- AI summarization component (reusable for Jira)
- New GitHub page in Streamlit navigation

### Phase 4: AI Scheduled Agents
**Rationale:** Requires all data sources (Gmail, Calendar, Jira, GitHub) to be valuable. Adds scheduling infrastructure and notification system. Differentiates from passive tools, realizes "agent" vision.

**Delivers:**
- APScheduler BackgroundScheduler with SQLite jobstore
- Scheduled agent configuration (name, prompt, cron schedule)
- Daily summary agent (8am, multi-source digest)
- Notification center (table + UI component)
- Proactive alerts (sprint ending, PRs awaiting review)
- Agent management in settings page

**Addresses features:**
- Daily summary agent (must-have)
- Notification center (must-have)
- Proactive alerts (should-have)
- Server-side scheduling (must-have)

**Avoids pitfalls:**
- Streamlit thread context loss (add_script_run_ctx pattern)
- APScheduler instance proliferation (singleton pattern)
- Session state loss (persist results to notifications table)
- Agent persistence across restarts (SQLite jobstore + DB config)

**Uses stack:**
- APScheduler (3.11.2) with BackgroundScheduler
- SQLite migration to v8 (scheduled_agents, agent_runs, notifications)
- Reuses existing query engine for agent execution
- AnthropicVertex for agent prompts

**Implements architecture:**
- Agent scheduler component with persistence
- Notification system (table + UI)
- Settings page agents tab

### Phase 5: Repo Cleanup & Publishing
**Rationale:** Requires stable codebase with all features implemented. GitHub-ready repository demonstrates working integrations, professional documentation, containerization for deployment.

**Delivers:**
- Comprehensive README with setup guide, feature list, screenshots
- LICENSE file (MIT)
- Dockerfile and docker-compose.yml
- GitHub Actions CI workflow (pytest, ruff linting)
- CONTRIBUTING.md for open source contributions
- .gitignore security review (secrets.toml, .env, credentials.json)
- Git history audit for leaked secrets

**Addresses features:**
- Repository publishing infrastructure
- Documentation for public consumption
- Container deployment option

**Avoids pitfalls:**
- Secrets in git history (gitleaks audit)
- Incomplete publish checklist (comprehensive review)
- Missing .gitignore entries (security-focused)
- Poor first-run experience (test fresh install)

**Uses stack:**
- Docker with python:3.13-slim-bookworm base image
- GitHub Actions with setup-python@v6
- uv for dependency management in containers

### Phase Ordering Rationale

- **Settings must ship first:** All integrations depend on credential storage and config UI. Without Phase 1, Phases 2-4 cannot be implemented or tested.
- **Jira before GitHub:** Simpler integration (single board) validates PAT auth + sync daemon pattern that GitHub reuses. Reduces risk.
- **Integrations before agents:** Scheduled agents require data sources. Shipping Jira/GitHub first provides valuable data for agent summaries.
- **Agents before publishing:** Demonstrates full "autonomous agent" vision. Publishing showcases complete feature set.
- **Sequential within phases, parallel across features:** Within a phase, components have dependencies (e.g., schema → models → sync → UI). But Jira and GitHub could be developed in parallel after Phase 1.

### Research Flags

**Phases likely needing deeper research during planning:**
- **Phase 2 (Jira):** Complex pagination with nextPageToken (v3 API), points-based rate limiting (March 2026 changes), accountId migration patterns
- **Phase 4 (Agents):** APScheduler persistence patterns with Streamlit, thread context management edge cases, agent prompt optimization for multi-source queries

**Phases with standard patterns (skip research-phase):**
- **Phase 1 (Settings):** Well-documented Fernet encryption, standard Streamlit forms, SQLite schema migrations (existing pattern)
- **Phase 3 (GitHub):** PyGithub library well-documented, ETag caching standard HTTP pattern, similar to Jira auth
- **Phase 5 (Repo Cleanup):** Standard Docker patterns, GitHub Actions templates, established publishing checklist

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All libraries verified with 2026 versions, installation tested, integration patterns documented by maintainers |
| Features | MEDIUM-HIGH | Table stakes validated from official Jira/GitHub docs, differentiators informed by 2026 community practices, anti-features based on integration complexity research |
| Architecture | HIGH | Extends proven v1.0-v2.0 patterns, sync daemon approach validated in Gmail integration, schema migration pattern established, SQLite WAL mode well-documented |
| Pitfalls | HIGH | All critical pitfalls verified with official documentation (Atlassian, GitHub, Streamlit), auth confusion corrected from initial research misconception, 2026 sources for rate limiting |

**Overall confidence:** HIGH

Research is comprehensive with official documentation sources for all critical decisions. Auth patterns verified (Jira API token correction), rate limiting updated for 2026 changes, and architecture maps directly to existing codebase patterns.

### Gaps to Address

- **Jira multi-board support:** Start with single board, add board selector in v3.1 if needed. Low priority, most users work in one active board.

- **GitHub webhook vs polling decision:** Research recommends polling for v3.0 (simpler, no public endpoint requirement). Monitor rate limits in production; switch to webhooks in v4.0 if needed.

- **Agent prompt versioning:** Store prompts as TEXT in database with manual UI editing for v3.0. Consider prompt template library in v4.0 if users request structured prompt management.

- **Token expiration timing:** Research indicates org-specific policies for PAT expiration. Implement reactive handling (401 → prompt refresh) rather than proactive expiration tracking. Monitor user feedback for proactive warning feature.

- **APScheduler thread pool sizing:** Default 10 threads sufficient for v3.0 (expect <10 agents). Make configurable if users report >20 agents needed.

- **SQLite performance limits:** WAL mode handles concurrent reads + single writer well. Monitor for write contention in production. If >5 sync daemons or <1 second intervals needed, consider queue-based SQLite Worker pattern.

## Sources

### Primary (HIGH confidence)
- **Jira Cloud Platform Docs** — Basic auth, rate limiting, REST API endpoints, username deprecation
- **GitHub REST API Docs** — Authentication, rate limits, best practices, GraphQL comparison
- **Atlassian API Token Guide** — API token creation, PAT vs API token distinction
- **Streamlit Official Docs** — Threading, session state, secrets management, multi-page apps
- **APScheduler Documentation** — BackgroundScheduler, jobstores, cron triggers
- **PyGithub PyPI & Docs** — 2.9.0 release (Mar 2026), authentication patterns
- **jira-python Documentation** — PAT auth examples, comparison with atlassian-python-api

### Secondary (MEDIUM confidence)
- **Community discussions** — Streamlit forum on background tasks, APScheduler common mistakes
- **Integration pattern articles** — Bidirectional sync complexity, API polling vs webhooks (2026)
- **SQLite concurrency guides** — WAL mode, worker pattern, file locking (oneuptime.com 2026)
- **GitHub secret scanning blog** — 2026 pattern updates, push protection features

### Tertiary (LOW confidence, needs validation)
- **Jira rate limit points model** — March 2026 enforcement details (community reports, not fully documented)
- **Streamlit 1.55.0 ASGI support** — 2026 release notes mention, integration patterns still emerging
- **Agent prompt optimization** — Multi-source query patterns (inferred from existing RAG implementation)

---
*Research completed: 2026-04-08*
*Ready for roadmap: yes*
