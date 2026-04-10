# Project Research Summary

**Project:** local-agent v3.0 Integrations & Agents
**Domain:** MCP-based Python AI assistant with external service integrations (Jira Cloud, GitHub, scheduled agents)
**Researched:** 2026-04-08
**Confidence:** HIGH

## Executive Summary

This research addresses how to extend the existing MCP-based local-agent assistant with Jira Cloud integration, GitHub integration, scheduled AI agents, and enhanced settings management. The key architectural finding is that **external integrations should be separate MCP servers** (jira-server, github-server) rather than tools added to rosie-tools, following 2026 MCP best practices for focused microservices. This pattern provides credential isolation, failure resilience, and independent scaling at the cost of slightly more configuration overhead.

The recommended approach uses **official or community MCP servers for Jira and GitHub** rather than building from scratch, with credentials stored in OS-native keyring (macOS Keychain) and injected via environment variables. Scheduled agents use APScheduler in a background thread with careful event loop management to avoid conflicts with MCP sessions. The primary risks are event loop binding issues between Streamlit, APScheduler, and MCP sessions (mitigated with thread-safe asyncio patterns), and rate limiting from external APIs (mitigated with exponential backoff and caching).

Critical success factors: (1) Fix event loop management and multiuser concurrency issues before adding complexity, (2) Implement credential management infrastructure before dependent integrations, (3) Add auto-reconnect for MCP servers given external APIs have higher failure rates than local tools, (4) Validate API token scopes and rate limits early to avoid runtime surprises.

## Key Findings

### Recommended Stack

The stack research identified **use existing external MCP servers** as the critical architectural decision. Official github-mcp-server (GitHub's own implementation) and atlassian-mcp-server (official Jira server) provide production-ready integrations with comprehensive tooling, avoiding 1000+ lines of reimplementation. APScheduler 3.11.2 (stable, NOT the 4.0 pre-release) handles scheduled agents, and keyring library provides OS-native credential storage.

**Core technologies:**
- **github-mcp-server (latest)**: GitHub REST API integration — Official implementation with 50% token reduction in 2026 updates, best-in-class MCP server
- **atlassian-mcp-server (latest)**: Jira Cloud REST API integration — Official remote MCP server supporting Cloud and Server/DC with OAuth + PAT auth
- **APScheduler 3.11.2**: In-process task scheduling — Server-side scheduled prompts, supports cron/interval/date triggers (DO NOT use 4.0 pre-release)
- **keyring (latest)**: OS-native credential storage — Encrypts Jira/GitHub PATs in macOS Keychain, avoids plaintext secrets
- **Docker multi-stage with uv**: Containerization — 50% smaller images, 10-100x faster builds than pip

**Critical version notes:**
- APScheduler 3.11.2 is stable; 4.0.x is backwards-incompatible pre-release
- Use Fine-grained GitHub PATs (not classic PATs) for minimum necessary permissions
- Jira Cloud uses API tokens with Basic Auth, NOT PATs with Bearer auth

### Expected Features

Feature research identified clear priorities based on user expectations and competitive differentiation. Settings page overhaul and basic integrations are table stakes; AI-enhanced features (sprint summaries, PR summaries) are differentiators; advanced features (custom agents, JQL filters) are post-v3.0.

**Must have (table stakes):**
- Per-integration settings pages (Jira, GitHub, Google) with credential input and validation
- Jira: View assigned issues in active sprint, issue detail view, status transitions
- GitHub: View open PRs on tracked repos, PR detail view, repository activity feed
- Basic scheduled agents (daily summary at configurable time) with in-app notifications
- Authentication via API tokens (Jira Cloud, GitHub PAT) with secure storage

**Should have (competitive differentiators):**
- Sprint cards on tasks page (Jira sprint issues alongside local todos) — reduces context switching
- AI-generated sprint summaries (natural language: "3 done, 2 in progress, 1 blocked")
- AI PR summaries from diff (Rosie reads diffs, generates summary for prioritization)
- Context-aware daily briefing (combines todos, calendar, Jira, GitHub into cohesive morning summary)
- Link local tasks to Jira issues/PRs (bidirectional provenance tracking)

**Defer (v2+):**
- Create Jira issues from chat (complex metadata requirements, better as deep link)
- Create GitHub PRs from Rosie (requires git operations, complex UX)
- Inline code review for PRs (massive scope, GitHub UI better suited)
- Real-time sync via webhooks (requires public endpoint, not feasible for local app)
- Custom agent creation UI (power user feature, validate core agents first)

**Anti-features identified:**
- Full Jira project management (epics, versions, releases) — scope creep, Jira's UI exists for this
- Real-time sync (webhooks) — not feasible for local app, polling at 15-30 min is appropriate
- OAuth flow in-app for Jira/GitHub — adds complexity, manual PAT generation is acceptable with clear instructions

### Architecture Approach

The architecture research established the **focused MCP servers pattern** as the foundation for v3.0. External integrations (Jira, GitHub) run as separate MCP server processes with stdio transport, credentials injected via environment variables from keyring, and tools discovered dynamically at startup. This maintains separation of concerns: rosie-tools handles local data (SQLite, ChromaDB), while integration servers handle external APIs with different failure modes.

**Major components:**

1. **Credential Management Layer** (`config/credentials.py`) — Keyring get/set wrapper, validates credentials via test API calls, stores non-secrets in config.json
2. **MCP Integration Servers** (`mcp_layer/jira_server.py`, `github_server.py`) — Separate MCP servers exposing Jira/GitHub APIs as tools, receive credentials via env vars, implement rate limiting and backoff
3. **Agent Scheduler** (`agents/scheduler.py`) — APScheduler in background thread with dual event loop pattern (bg_loop for scheduling, mcp_loop for tool calls via asyncio.run_coroutine_threadsafe)
4. **Settings UI Overhaul** (`pages/settings_integrations.py`) — Tabbed settings (General, Integrations, Agents) with per-integration config forms, credential validation, and cache invalidation
5. **Notification System** (`storage/notifications.py`) — SQLite table for agent-generated notifications, displayed on homepage with unread badges

**Critical patterns:**
- **Credential injection**: Keyring → env vars → MCP server process (never in config files)
- **Event loop handoff**: Background thread (APScheduler) → main loop (MCP sessions) via run_coroutine_threadsafe
- **Namespaced tools**: Prefix tool names with server name to avoid collisions (e.g., `jira_create_issue`, `github_create_issue`)
- **Auto-reconnect**: Health checks and session restart on tool call failure (external APIs fail more than local tools)

### Critical Pitfalls

Research identified 10 critical pitfalls specific to MCP + external APIs + Streamlit + asyncio integration. Top 5 by severity:

1. **Event Loop Binding for MCP Sessions** — MCP sessions bound to specific event loop, Streamlit may close loops during normal operation, causing "Event loop is closed" errors. **Mitigation:** Never cache the loop directly, use asyncio.get_running_loop() in async contexts, run scheduled jobs in dedicated thread with own loop.

2. **MCP Server Crash Without Recovery** — External API failures crash MCP server processes, all tools from that server become unavailable for session. **Mitigation:** Implement health checks (periodic list_tools), auto-reconnect on tool call failure, graceful degradation (continue with remaining servers), structured logging.

3. **Tool Name Collisions Across MCP Servers** — Multiple servers expose tools with identical names (jira_create_issue, github_create_issue), routing map overwrites lead to wrong server execution. **Mitigation:** Namespace all tools with server prefix, detect collisions at startup, update Claude tool definitions with namespaced names.

4. **Credentials in MCP Config Committed to Git** — API tokens/PATs exposed in config files, leaked in git history. **Mitigation:** Never write credentials to config files, add mcp_servers.json to .gitignore, provide example config with ${VAR} placeholders, use keyring for storage, scan for secrets pre-commit.

5. **Jira Cloud Rate Limiting Without Backoff** — Jira API rate limits (10 req/sec) breached by Claude's agentic loop (5-10 tool calls per query), causing 429 responses and data loss. **Mitigation:** Exponential backoff with jitter, client-side rate limiting (8/sec max), cache results for 30 seconds, monitor X-RateLimit-Remaining header.

**Secondary critical pitfalls:**
- APScheduler asyncio conflicts with Streamlit (use BackgroundScheduler in separate thread)
- GitHub PAT scope insufficient for operations (validate scopes at startup, user-friendly errors on 403)
- Settings changes don't reload MCP sessions (implement cache invalidation or dynamic reconnect)
- Multiuser concurrency with shared MCP sessions (use st.session_state per-user, not global cache)
- MCP server stdout pollution breaking JSON-RPC (redirect all logging to stderr)

## Implications for Roadmap

Based on research, v3.0 should be structured around credential infrastructure first, then integrations in dependency order, with scheduled agents last (most complex async). Recommended 7 phases:

### Phase 0: Repo Cleanup & Publish
**Rationale:** Must address credential security (Pitfall 4) before any code is published. Critical prerequisites: .gitignore for config files, example configs with placeholders, secrets scanning.
**Delivers:** GitHub-ready repository (README, LICENSE, Docker, CI/CD), safe for public collaboration
**Avoids:** Credentials leaked in git history (Pitfall 4)
**Research flags:** Standard patterns, skip research-phase (Docker multi-stage well-documented)

### Phase 1: Credential Management & Settings Overhaul
**Rationale:** Foundation for all integrations. Fixes event loop management (Pitfall 1) and multiuser concurrency (Pitfall 9) before adding complexity. Enables credential input UI needed by Phases 2-3.
**Delivers:** keyring integration, credential_manager.py, tabbed settings UI with per-integration pages, MCP session reload on config change, tool name namespacing
**Addresses:** Settings page refactor (must-have), integration enable/disable toggles
**Avoids:** Event loop binding (Pitfall 1), tool name collisions (Pitfall 3), settings reload issue (Pitfall 8), multiuser concurrency (Pitfall 9)
**Research flags:** Standard patterns (keyring, Streamlit tabs), skip research-phase

### Phase 2: Jira Cloud Integration
**Rationale:** First external integration validates credential injection pattern, smaller API surface than GitHub. Tests auto-reconnect (Pitfall 2) with real external API.
**Delivers:** jira-server MCP server with sprint issues, assigned issues, search, status transitions; rate limiting with exponential backoff; health checks and auto-reconnect
**Addresses:** Jira search issues, sprint view, issue detail, status transitions (must-have)
**Uses:** atlassian-mcp-server or jira library with FastMCP
**Avoids:** MCP server crash without recovery (Pitfall 2), Jira rate limiting (Pitfall 6)
**Research flags:** Standard patterns (Jira Cloud REST API v3 well-documented), skip research-phase

### Phase 3: GitHub Integration
**Rationale:** Second integration reuses patterns from Phase 2, validates multi-server config. GitHub API more complex but better documented than Jira.
**Delivers:** github-server MCP server with PR listing, PR details, repo activity, issue search; PAT scope validation; conditional requests with ETags for rate limit efficiency
**Addresses:** GitHub list PRs, PR detail view, repository activity feed (must-have)
**Uses:** github-mcp-server (official) or PyGithub with FastMCP
**Avoids:** GitHub PAT scope insufficient (Pitfall 7), stdout pollution (Pitfall 10)
**Research flags:** Standard patterns (GitHub REST API v3, PyGithub docs comprehensive), skip research-phase

### Phase 4: AI Scheduled Agents
**Rationale:** Most complex (async + threading + event loops), depends on MCP tools existing. Tests dual-loop pattern. Can validate with rosie-tools before Jira/GitHub servers required.
**Delivers:** scheduler.py with BackgroundScheduler in background thread, asyncio.run_coroutine_threadsafe for MCP calls, daily summary agent, notifications SQLite table and UI
**Addresses:** Daily summary agent, in-app notifications, configurable schedules (must-have)
**Uses:** APScheduler 3.11.2 (NOT 4.0), background thread with dedicated event loop
**Avoids:** APScheduler asyncio conflicts (Pitfall 5)
**Research flags:** Needs careful design review for event loop interaction, potentially run research-phase for thread-safe MCP patterns

### Phase 5: Task Page Jira Integration
**Rationale:** User-facing feature, requires Jira MCP server working (Phase 2). Demonstrates integration value.
**Delivers:** Sprint cards on tasks page (Jira issues alongside local todos), visual distinction (Jira icon, project key), periodic sync via scheduled agent or separate job
**Addresses:** Sprint cards on tasks page (must-have)
**Uses:** Jira MCP server tools from Phase 2
**Research flags:** Standard Streamlit UI patterns, skip research-phase

### Phase 6: AI-Enhanced Summaries (Optional for v3.0)
**Rationale:** Differentiators that enhance core integrations. Include if time permits, otherwise defer to v3.1.
**Delivers:** AI PR summaries from diff (fetch diff, parse hunks, QueryEngine summary), context-aware daily briefing combining all data sources
**Addresses:** AI PR summaries, context-aware briefing (competitive differentiators)
**Research flags:** Needs research-phase for GitHub diff parsing and Jira sprint aggregation patterns

### Phase 7: Repo Polish & Documentation
**Rationale:** Final polish before announcing v3.0 publicly.
**Delivers:** Comprehensive README with setup guide, integration screenshots, Docker deployment guide, GitHub Actions CI for pytest/linting
**Research flags:** Standard patterns, skip research-phase

### Phase Ordering Rationale

- **Credential first, integrations second:** Phase 1 must complete before Phases 2-3, as integrations need credential input UI and secure storage
- **Jira before GitHub:** Jira has smaller API surface, validates patterns first; GitHub reuses lessons learned
- **Agents last:** Phase 4 is most complex (dual event loops), benefits from Phases 2-3 providing more MCP tools to test with
- **Parallelization opportunity:** After Phase 1, Phases 2 and 3 can be developed in parallel (no interdependencies)
- **MVP cutline:** Phases 0-5 deliver complete v3.0 value (settings, Jira, GitHub, agents, task page integration). Phase 6 is optional enhancement.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 4 (Scheduled Agents):** Complex async patterns (background thread + MCP event loop handoff), limited examples, consider research-phase for thread-safe MCP client usage
- **Phase 6 (AI Summaries):** GitHub diff parsing patterns, Jira sprint aggregation for AI context, needs research-phase if included in v3.0

Phases with standard patterns (skip research-phase):
- **Phase 0 (Repo Cleanup):** Docker multi-stage builds, GitHub Actions CI well-documented
- **Phase 1 (Credentials & Settings):** keyring library, Streamlit tabs, event loop management patterns established
- **Phase 2 (Jira):** Jira Cloud REST API v3 comprehensive docs, atlassian-python-api examples abundant
- **Phase 3 (GitHub):** GitHub REST API v3 excellent docs, PyGithub mature with good examples
- **Phase 5 (Task Page):** Streamlit UI patterns, local data + API mashup straightforward

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All libraries verified on PyPI/GitHub with recent versions, MCP server pattern validated with google-workspace precedent, APScheduler 3.11.2 stable and Python 3.13 compatible |
| Features | HIGH | Jira and GitHub feature expectations based on official API docs and community patterns, anti-features identified from user feedback analysis, MVP definition clear |
| Architecture | HIGH | MCP best practices from 2026 sources, focused servers pattern matches industry consensus, credential management follows security best practices, event loop patterns validated |
| Pitfalls | HIGH | All 10 pitfalls verified with official MCP docs or community incident reports, mitigation strategies sourced from official best practices and production deployments |

**Overall confidence:** HIGH

### Gaps to Address

While overall confidence is high, specific areas need attention during implementation:

- **APScheduler event loop interaction with MCP sessions:** Pattern is clear (background thread with asyncio.run_coroutine_threadsafe), but no existing examples of this exact combination (Streamlit + APScheduler + MCP). Phase 4 should include proof-of-concept before full implementation.

- **Jira Cloud OAuth vs API Token for non-admin users:** Research showed API tokens are standard, but official docs mention OAuth support. Need to verify during Phase 2 whether OAuth is viable for users without org admin access, or if API tokens are the only option as research indicated.

- **GitHub fine-grained PAT rate limits vs classic PAT:** Research mentioned different rate limits but didn't provide specifics. Phase 3 should verify actual limits (likely same 5000/hr, but need confirmation) and whether fine-grained PATs have any stricter restrictions.

- **MCP server crash recovery implementation details:** Architecture research identified the pattern (health checks, auto-reconnect), but MCPClientManager implementation details for reconnect aren't in existing codebase. Phase 2 needs to design this carefully to avoid breaking existing rosie-tools and google-workspace servers.

- **Multiuser MCP session isolation:** Research identified the issue (global cache leaks data) and solution (per-session state), but migration path from current @st.cache_resource pattern needs careful design to avoid breaking existing single-user deployments.

## Sources

### Primary (HIGH confidence)

**MCP Architecture & Best Practices:**
- [MCP Architecture Overview](https://modelcontextprotocol.io/docs/learn/architecture) — STDIO transport, session lifecycle
- [MCP Best Practices](https://modelcontextprotocol.info/docs/best-practices/) — Focused services pattern, security
- [2026 MCP Roadmap](https://blog.modelcontextprotocol.io/posts/2026-mcp-roadmap/) — Session model evolution
- [MCP Server Best Practices for 2026](https://www.cdata.com/blog/mcp-server-best-practices-2026) — Production deployment patterns

**Stack & Libraries:**
- [APScheduler PyPI](https://pypi.org/project/APScheduler/) — Version 3.11.2, Python 3.13 compatibility
- [keyring PyPI](https://pypi.org/project/keyring/) — macOS Keychain integration
- [GitHub MCP Server](https://github.com/github/github-mcp-server) — Official implementation
- [Atlassian MCP Server](https://github.com/atlassian/atlassian-mcp-server) — Official Jira/Confluence server
- [Using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/) — Multi-stage build pattern

**Jira Cloud API:**
- [Basic auth for REST APIs - Atlassian](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/) — Email + API token pattern
- [Manage API tokens for your Atlassian account](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/) — Token generation
- [Jira Cloud platform REST API](https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/) — API reference
- [Rate limiting](https://developer.atlassian.com/cloud/jira/platform/rate-limiting/) — Points-based system

**GitHub API:**
- [Managing personal access tokens - GitHub Docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens) — Fine-grained vs classic PATs
- [Fine-grained PAT permissions](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens) — Required scopes
- [REST API rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) — 5000 req/hr authenticated
- [Best practices for REST API](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api) — Conditional requests, ETags

### Secondary (MEDIUM confidence)

**Credential Management:**
- [MCP Server Security Best Practices](https://medium.com/data-science-collective/why-your-mcp-server-is-a-security-disaster-waiting-to-happen-660577d8077c) — Auth patterns
- [Managing Secrets in MCP Servers](https://infisical.com/blog/managing-secrets-mcp-servers) — Environment variable injection
- [Securely Storing Credentials in Python with Keyring](https://medium.com/@forsytheryan/securely-storing-credentials-in-python-with-keyring-d8972c3bd25f) — Keyring usage patterns

**APScheduler & Asyncio:**
- [APScheduler 3.x User Guide](https://apscheduler.readthedocs.io/en/3.x/userguide.html) — AsyncIOScheduler vs BackgroundScheduler
- [Python APScheduler: AsyncIOScheduler](https://coderslegacy.com/python-apscheduler-asyncioscheduler/) — Event loop patterns
- [Asynchronous Scheduling with APScheduler](https://ryanhaas.us/post/asynchronous-scheduling-with-apscheduler/) — Best practices

**Streamlit + Asyncio:**
- [Issues with asyncio and Streamlit: Event bound to a different event loop](https://discuss.streamlit.io/t/issues-with-asyncio-and-streamlit-event-bound-to-a-different-event-loop/66976) — Known issue
- [How to run async code in Streamlit](https://discuss.streamlit.io/t/got-that-asyncio-feeling-how-to-run-async-code-in-streamlit/89314) — Patterns
- [st.cache_resource](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource) — Caching behavior

**MCP Pitfalls:**
- [MCP Tool Name Collisions](https://forum.cursor.com/t/mcp-tools-name-collision-causing-cross-service-tool-call-failures/70946) — Community reports
- [MCP servers should auto-reconnect](https://github.com/anthropics/claude-code/issues/36308) — Feature request, patterns
- [Fixing MCP Tool Name Collisions](https://www.letsdodevops.com/p/fixing-mcp-tool-name-collisions-when) — Mitigation strategies

### Tertiary (LOW confidence, needs validation)

- Community MCP servers (sooperset/mcp-atlassian, OrenGrinker/jira-mcp-server) — Examples, not production-tested for this app
- FastMCP 3.0 OAuth 2.1 support — Mentioned in research but overkill for this use case, not validated
- APScheduler SQLAlchemyJobStore — For persistent scheduling, research showed MemoryJobStore sufficient for v3.0

---
*Research completed: 2026-04-08*
*Ready for roadmap: yes*
