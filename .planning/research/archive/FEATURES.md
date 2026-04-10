# Feature Research: v3.0 Integrations & Agents

**Domain:** Developer productivity hub with Jira Cloud, GitHub, settings, and AI agents
**Researched:** 2026-04-08
**Confidence:** MEDIUM-HIGH

## Executive Summary

v3.0 expands from a personal email/calendar assistant into a full developer productivity hub by integrating external tools (Jira, GitHub) and adding autonomous capabilities (scheduled agents). Research focused on four integration areas for an existing Python/Streamlit app (10,228 LOC) with established Gmail, Google Docs, Calendar, task management, and RAG chat features.

**Key constraints respected:**
- PAT-only authentication (no admin access to Jira/GitHub orgs)
- Unidirectional sync preferred (avoid bi-directional conflict complexity)
- Python 3.13, Streamlit, SQLite, ChromaDB stack
- Server-side scheduling only while app runs (no external cron)
- Free/open-source tools only (except Claude API)

**Confidence factors:**
- HIGH: Official documentation from Atlassian, GitHub (2026 versions)
- MEDIUM: Integration patterns, scheduling frameworks (multiple credible sources)
- FLAGGED: Jira Cloud uses API tokens, NOT PATs (auth misconception corrected)

---

## Feature Landscape by Integration Area

### 1. Jira Cloud Integration

#### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| API token authentication (email + token) | Only auth method for Jira Cloud | LOW | Base64-encoded `email:api_token` with Basic Auth header. PATs are Data Center only. |
| View sprint cards from active sprint | Core Jira value = see current work | MEDIUM | `/rest/agile/1.0/board/{boardId}/sprint` + `/sprint/{sprintId}/issue` endpoints |
| Task sync: Jira → Local | Keep local tasks current with Jira | MEDIUM | Polling-based, unidirectional. Map Jira issue to local task via external_id. |
| Filter by project/board | Users work across multiple projects | LOW | Configurable project key or board ID in settings |
| Respect Jira permissions | Security baseline | LOW | API mirrors web UI permissions automatically |

#### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| AI summaries of sprint scope | "What's in the current sprint?" answered in chat | MEDIUM | RAG query over synced sprint issues with AI synthesis |
| Cross-context linking (Email ↔ Jira) | "Show me emails about PROJ-123" | MEDIUM | Requires parsing Jira keys from email body/subject, ChromaDB metadata filter |
| Sprint burndown in chat | "How's our sprint tracking?" without opening Jira | HIGH | Requires estimation field sync, calculation logic, chart generation |
| Proactive sprint alerts | "Sprint ends tomorrow, 5 issues still open" | MEDIUM | Scheduled agent checks sprint end date, generates notification |

#### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Bi-directional sync (Local ↔ Jira) | "Update Jira from local app" | Conflict resolution complexity, last-write-wins loses data, field mapping fragility | Read-only Jira sync, use Jira web UI for updates |
| Webhook-based real-time sync | "Instant updates!" | Jira Cloud webhooks require public endpoint (not local app), firewall/ngrok complexity | Polling every 5-15 minutes sufficient for personal use |
| Full issue editing in local UI | "Manage everything in one place" | Duplicates Jira UI, high maintenance, permission edge cases | Display-only with "Open in Jira" link |
| Custom field syncing | "Sync all our custom fields" | Each org has different custom fields, brittle mapping, schema drift | Sync core fields only (summary, status, assignee, description) |

**Dependencies on existing features:**
- Task management (schema with external_id for mapping)
- Scheduled sync (uses same SyncDaemon pattern as Gmail)
- Settings page (store Jira URL, API token, project filters)
- ChromaDB (index Jira issue descriptions for RAG search)

---

### 2. GitHub Integration

#### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Fine-grained PAT authentication | GitHub's 2026 recommendation over classic PATs | LOW | Scopes: `contents=read`, `pull_requests=read`, `metadata=read` |
| Monitor specific repositories | Users work on subset of repos | LOW | Configurable repo list (owner/name format) in settings |
| PR tracking with status | See open PRs and current state | MEDIUM | `/repos/{owner}/{repo}/pulls` endpoint, poll every 10-30 min |
| Activity feed (commits, PR updates) | Timeline of recent repo activity | MEDIUM | `/repos/{owner}/{repo}/events` endpoint (last 90 days) |
| Open in GitHub links | Quick access to full GitHub UI | LOW | Deep links to PR/commit/issue URLs |

#### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| AI PR summaries in chat | "Summarize PR #42" without reading all diffs | HIGH | Fetch PR diff via API, Claude summarizes changes/intent (watch token limits on large diffs) |
| Cross-context linking (Email ↔ GitHub) | "Show me emails about PR #42" | MEDIUM | Parse GitHub URLs/PR numbers from email body, ChromaDB filter |
| Proactive PR review reminders | "You have 3 PRs awaiting review" | MEDIUM | Scheduled agent checks PRs where user is reviewer, generates notification |
| Commit message search | "Find commit that changed auth logic" | MEDIUM | Sync commit messages to ChromaDB, RAG search across repos |

#### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Full code browsing in local UI | "Browse code without leaving app" | Duplicates GitHub UI, syntax highlighting complexity, large file handling | Display commits/PRs with "View on GitHub" links |
| Inline PR commenting | "Review PRs in local app" | GitHub's review UI is superior, comment threading complexity, auth edge cases | Read-only PR view with link to GitHub for reviews |
| Bi-directional sync with local git | "Sync with local repo clones" | Local git state may diverge, merge conflicts, not all repos cloned | GitHub API as source of truth, ignore local clones |
| Real-time notifications via webhooks | "Instant alerts!" | Requires public endpoint or GitHub App, local-first architecture conflict | Polling every 15-30 min sufficient for personal use |

**Dependencies on existing features:**
- Settings page (store PAT, repo list, polling interval)
- ChromaDB (index PR descriptions, commit messages for RAG)
- Scheduled sync (reuse SyncDaemon pattern)
- Chat tools (add GitHub-specific tool functions)

---

### 3. Settings Page Overhaul

#### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Per-integration config pages | Each integration has unique settings | MEDIUM | Streamlit pages: `settings/jira.py`, `settings/github.py`, `settings/general.py` |
| Secure credential storage | API tokens must not leak | MEDIUM | SQLite with encrypted token column (cryptography.fernet) or OS keychain (keyring library) |
| Connection testing | "Is this token valid?" feedback | MEDIUM | Test API call on save, show success/error message |
| Toggle integrations on/off | Disable without deleting config | LOW | Boolean flag per integration in settings table |
| Clear error messages | Config mistakes are common | LOW | Validation with user-friendly error text |

#### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Chat personality customization | "Make Rosie more formal/casual" | LOW | System prompt template with variables (tone, formality, emoji usage) stored in settings |
| Token expiry warnings | "Your GitHub token expires in 3 days" | MEDIUM | Check token metadata via API, scheduled agent generates warning notification |
| Import/export config | Easy migration to new machine | LOW | JSON export/import of settings (excluding sensitive tokens) |
| Visual config validation | Green checkmarks for working integrations | LOW | UI indicator after successful test API call |

#### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Multi-account support | "I have 2 Jira workspaces" | Schema complexity, UI clutter for edge case, context switching confusion | Single account per integration, document workaround (multiple installs) |
| Settings sync across devices | "Same config on laptop and desktop" | Requires cloud storage or file sync, security risk with tokens | Manual export/import with documented process |
| Granular field-level permissions | "This integration can't see emails" | Over-engineering for personal app, integration scopes already limit access | Document what each integration accesses, all-or-nothing toggle |
| WYSIWYG chat personality editor | "Preview personality changes" | Requires separate chat instance for testing, UI complexity | Text field with examples, test in main chat |

**Dependencies on existing features:**
- SQLite schema (add `settings` table with encrypted token column)
- Streamlit navigation (extend st.navigation with settings section)
- OAuth flow (Google auth already implemented, pattern reusable)

---

### 4. AI Agents with Schedules

#### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Daily summary agent | Morning digest of overnight activity | MEDIUM | Scheduled at 8am local, queries emails/tasks/calendar for "since yesterday" |
| Server-side scheduling (app running) | No external cron setup | MEDIUM | APScheduler or BackgroundScheduler in main.py, runs while Streamlit serves |
| In-app notification center | See agent results without email | MEDIUM | New `notifications` table, UI component in sidebar or homepage tile |
| Configurable schedule per agent | "Run daily summary at 7am instead" | LOW | Settings table with cron-like schedule strings |
| Manual trigger option | "Run daily summary now" | LOW | Button in UI to execute agent immediately |

#### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Context-aware summaries | "Summarize only Bob's activity" based on chat history | HIGH | Agent uses RAG query with user's recent chat topics as context filter |
| Multi-source digest | Single summary combining emails, Jira, GitHub, calendar | MEDIUM | Agent calls multiple data sources, Claude synthesizes into coherent narrative |
| Proactive task suggestions | "Found 3 new tasks in overnight emails" | MEDIUM | Reuses existing task suggestion logic, triggered by schedule instead of UI |
| Notification priority levels | Critical vs FYI, reduces noise | LOW | Agent tags notifications with priority, UI filters or sorts accordingly |

#### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| 24/7 background service | "Always running even when app closed" | macOS sleep breaks scheduling, battery drain, requires systemd/launchd setup | App-running-only scheduling with clear documentation |
| Complex cron syntax | "Powerful scheduling expressions" | User learning curve, edge case bugs (timezones, DST) | Simple presets (daily, weekday mornings, every 4 hours) with optional custom time |
| Agent-to-agent communication | "Agents can trigger other agents" | Infinite loop risk, debugging difficulty, over-engineering for v3.0 | Linear agent execution, document chaining for v4.0+ |
| Real-time streaming notifications | "Push notifications as events happen" | Requires WebSocket or SSE, Streamlit rerun complexity, battery drain | Batch notifications every 15-30 min, manual refresh |

**Dependencies on existing features:**
- Task management (agent creates tasks)
- Chat pipeline (agent uses same Claude + tools logic)
- Settings page (configure agent schedules)
- ChromaDB + SQLite (agent queries knowledge base)

---

## Feature Dependencies Across All Areas

```
Settings Page (v3.0 Phase 1: Repo Cleanup)
    └──enables──> Jira Integration (Phase 2)
    └──enables──> GitHub Integration (Phase 3)
    └──enables──> AI Agents (Phase 4)

Jira Integration
    └──enhances──> AI Agents (sprint alerts)
    └──shares sync pattern──> GitHub Integration

GitHub Integration
    └──enhances──> AI Agents (PR review reminders)
    └──shares sync pattern──> Jira Integration

AI Agents
    └──requires──> All integrations as data sources
    └──requires──> Notifications (new feature)

Existing Task Management
    └──enhanced by──> Jira sync (external task source)
    └──enhanced by──> AI Agents (proactive suggestions)

Existing ChromaDB/RAG
    └──enhanced by──> Jira issue indexing
    └──enhanced by──> GitHub PR/commit indexing
```

### Dependency Notes

- **Settings must ship first:** All integrations require credential storage and config UI
- **Integrations are parallel-shippable:** Jira and GitHub can be developed independently after settings page exists
- **AI Agents ship last:** Requires all data sources (integrations) to be valuable
- **Notifications are blocking for agents:** Can't ship scheduled agents without a way to surface results
- **Existing features are foundation:** Task schema, ChromaDB, SyncDaemon pattern all reused

---

## MVP Definition for v3.0

### Phase 1: Repo Cleanup & Settings Foundation (Launch Foundation)
- [x] README, LICENSE, .gitignore, Docker setup (repo cleanup)
- [ ] Settings page architecture (per-integration pages, navigation)
- [ ] Encrypted credential storage (SQLite + cryptography.fernet)
- [ ] General preferences (chat personality, notification settings)

**Why essential:** Settings infrastructure blocks all integration work.

### Phase 2: Jira Cloud Integration (First External Integration)
- [ ] Jira authentication (API token, connection test)
- [ ] Sprint board sync (active sprint issues → local tasks)
- [ ] Jira task display on tasks page (sprint card view)
- [ ] Basic AI summary ("What's in the current sprint?")

**Why essential:** Validates integration pattern, highest user value (work tracking).

### Phase 3: GitHub Integration (Second External Integration)
- [ ] GitHub authentication (fine-grained PAT, connection test)
- [ ] PR tracking (open PRs for configured repos)
- [ ] Activity feed (recent commits, PR updates)
- [ ] AI PR summary tool ("Summarize PR #42")

**Why essential:** Completes integration story, GitHub critical for developer workflow.

### Phase 4: AI Scheduled Agents (Autonomous Capabilities)
- [ ] Notification center (table + UI component)
- [ ] Background scheduler (APScheduler, runs while app serves)
- [ ] Daily summary agent (emails, tasks, calendar, Jira, GitHub)
- [ ] Proactive alerts (sprint ending, PRs awaiting review)

**Why essential:** Differentiates from passive tools, realizes "agent" vision.

---

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority | Phase |
|---------|------------|---------------------|----------|-------|
| Settings page architecture | HIGH | MEDIUM | P1 | 1 |
| Encrypted credential storage | HIGH | MEDIUM | P1 | 1 |
| Jira sprint sync | HIGH | MEDIUM | P1 | 2 |
| GitHub PR tracking | HIGH | MEDIUM | P1 | 3 |
| Daily summary agent | HIGH | MEDIUM | P1 | 4 |
| Notification center | HIGH | MEDIUM | P1 | 4 |
| AI Jira summary | MEDIUM | MEDIUM | P2 | 2 |
| AI PR summary | MEDIUM | HIGH | P2 | 3 |
| Cross-context linking (Email ↔ Jira) | MEDIUM | MEDIUM | P2 | 2 |
| Proactive sprint alerts | MEDIUM | MEDIUM | P2 | 4 |
| Chat personality customization | LOW | LOW | P2 | 1 |
| Sprint burndown in chat | LOW | HIGH | P3 | Future |
| Commit message search | LOW | MEDIUM | P3 | Future |
| Token expiry warnings | LOW | MEDIUM | P3 | Future |

**Priority key:**
- P1: Must have for v3.0 launch (table stakes)
- P2: Should have, add when possible (differentiators worth the cost)
- P3: Nice to have, defer to v4.0+ (high cost vs value)

---

## Integration Pattern Recommendations

Based on research and existing codebase constraints:

### Authentication
- **Jira:** API tokens with Basic Auth (NOT PATs, those are Data Center only)
- **GitHub:** Fine-grained PATs with minimal scopes (`contents=read`, `pull_requests=read`, `metadata=read`)
- **Storage:** SQLite with Fernet encryption for tokens, or OS keychain via `keyring` library
- **Validation:** Test API call on credential save, cache success status

### Sync Strategy
- **Pattern:** Unidirectional polling (external → local), reuse SyncDaemon from Gmail sync
- **Frequency:** 10-15 min for Jira/GitHub (vs 2-5 min for Gmail due to lower change rate)
- **Conflict resolution:** N/A (read-only sync, external system is source of truth)
- **Incremental sync:** Use `updated_since` query params where available, else full poll with change detection

### Data Storage
- **Tasks:** Extend existing `todos` table with `external_id`, `external_source` (jira/github), `external_url`
- **Notifications:** New `notifications` table with `agent_id`, `priority`, `content`, `created_at`, `read_at`
- **Settings:** New `settings` table with `category`, `key`, `encrypted_value`, `updated_at`
- **Indexing:** Add Jira issues, GitHub PRs/commits to ChromaDB for RAG search

### Scheduled Agents
- **Framework:** APScheduler's BackgroundScheduler (runs in-process, stops when app stops)
- **Error handling:** Try/except with logging, don't crash main app on agent failure
- **Resource limits:** MAX_TOKENS budget for agent runs (prevent cost overruns)
- **Memory leaks:** Use `worker_max_tasks_per_child` pattern or process timeout to restart long-running agents

---

## Common Pitfalls to Avoid

### Integration Anti-Patterns
1. **Synchronous API calls in UI thread** → Blocks Streamlit, poor UX. Use background sync thread.
2. **No retry logic with exponential backoff** → API rate limits or transient failures break sync.
3. **Hardcoded credentials in code** → Security risk. Use encrypted storage + .env.local (gitignored).
4. **Single endpoint for multiple operations** → Confusing API design. Separate endpoints per integration.
5. **Missing timeout handling** → Hung requests block sync loop. Set 30s timeout on all API calls.

### Settings Page Pitfalls
1. **Overly aggressive config validation** → Frustrates users. Validate on save, not on every keystroke.
2. **Default values that are risky** → E.g., "sync all repos" could hit rate limits. Require explicit config.
3. **No visual feedback on changes** → Users unsure if save worked. Show toast notification + green checkmark.
4. **Mixing integration-specific and global settings** → Confusing navigation. Clear page hierarchy.

### Scheduled Agent Pitfalls
1. **No memory leak prevention** → Long-running Python processes accumulate references. Use process restarts or manual gc.collect().
2. **Silent background failures** → Exceptions in agents go unnoticed. Log to file + surface in notification center.
3. **Unbounded agent execution** → Runaway loops drain budget. Hard limit: MAX_TOOL_TURNS, MAX_TOKENS, 5-minute timeout.
4. **Timezone naivete** → Scheduled times drift across DST. Use `pytz` or `zoneinfo` for local timezone awareness.

### Bi-Directional Sync Pitfall (AVOIDED)
Research shows bi-directional sync requires conflict resolution complexity (last-write-wins loses data, field-level merging is brittle, requires dedicated sync platform like Unito). **v3.0 uses unidirectional sync (external → local)** to avoid this. Users update Jira/GitHub in their native UIs.

---

## Complexity Estimates

| Feature Area | Lines of Code (Est.) | New Dependencies | Risk Level |
|--------------|---------------------|------------------|------------|
| Settings Page | 800-1200 | `cryptography` or `keyring` | MEDIUM (encryption complexity) |
| Jira Integration | 600-900 | `requests` (already used) | LOW (straightforward REST API) |
| GitHub Integration | 700-1000 | `PyGithub` or raw `requests` | LOW-MEDIUM (similar to Jira) |
| AI Scheduled Agents | 500-800 | `APScheduler` | MEDIUM-HIGH (memory leaks, error handling) |
| Notification Center | 400-600 | None | LOW (UI + table) |
| **Total** | **3000-4500 LOC** | 2-3 new packages | MEDIUM overall |

**Integration with existing 10,228 LOC:**
- Settings: Extends SQLite schema (v4 → v5 migration)
- Jira/GitHub: Reuses SyncDaemon pattern from Gmail sync (~800 LOC existing)
- Agents: Reuses chat pipeline logic (~1500 LOC existing)
- Notifications: New UI component in Streamlit layout

---

## Sources

### Jira Cloud Authentication & API
- [Basic auth for REST APIs - Atlassian Developer](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/)
- [Manage API tokens for your Atlassian account](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/)
- [Jira Software Cloud REST API - Board Endpoints](https://developer.atlassian.com/cloud/jira/software/rest/api-group-board/)

### GitHub Authentication & API
- [Managing your personal access tokens - GitHub Docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [Authenticating to the REST API - GitHub Docs](https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api)
- [REST API endpoints for repositories - GitHub Docs](https://docs.github.com/en/rest/repos/repos)

### Settings Page & Configuration Management
- [Integration settings Page Design Examples - Nicelydone](https://nicelydone.club/pages/integration-settings)
- [Application Configuration: A Practical Guide - Configu](https://configu.com/blog/application-configuration-a-practical-guide/)
- [Settings design pattern - UI Patterns](https://ui-patterns.com/patterns/settings)

### Background Tasks & Scheduling in Python
- [Task Scheduling and Background Jobs in Python - The Ultimate Guide](https://blog.naveenpn.com/task-scheduling-and-background-jobs-in-python-the-ultimate-guide)
- [Background Tasks - FastAPI](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- [Handling Long-Running Operations with Background Responses - Microsoft Agent Framework](https://devblogs.microsoft.com/agent-framework/handling-long-running-operations-with-background-responses/)

### In-App Notification Patterns
- [Toast Messages vs. Snackbars, Banners, and Push Notifications - Courier](https://www.courier.com/blog/what-is-a-toast-message)
- [What Is a Toast Notification? Examples and Best Practices - MagicBell](https://www.magicbell.com/blog/what-is-a-toast-message-and-how-do-you-use-it)
- [Carbon Design System - Notification Pattern](https://carbondesignsystem.com/patterns/notification-pattern/)

### GitHub PR AI Summaries
- [GitHub Copilot for Pull Requests](https://githubnext.com/projects/copilot-for-pull-requests)
- [Creating a pull request summary with GitHub Copilot - GitHub Docs](https://docs.github.com/copilot/using-github-copilot/creating-a-pull-request-summary-with-github-copilot)
- [GitHub PR Review: Best Practices and Tools (2026) - DEV Community](https://dev.to/rahulxsingh/github-pr-review-best-practices-and-tools-2026-1p90)

### Integration Anti-Patterns
- [Stop Doing API Integration Wrong!](https://www.souysoeng.com/2026/04/stop-doing-api-integration-wrong.html)
- [Anti-Patterns of Salesforce Integration Architecture - Medium](https://medium.com/@poonam.notani/anti-patterns-of-salesforce-integration-architecture-what-you-need-to-avoid-018ea5a0d88e)
- [Webhook vs API Polling - Svix Resources](https://www.svix.com/resources/faq/webhooks-vs-api-polling/)

### Bi-Directional Sync (AVOIDED)
- [What Is a Bidirectional Sync? - Unito](https://unito.io/?p=26669)
- [How to Implement a Two-Way Integration Between Platforms in 2026 - Exalate](https://exalate.com/blog/two-way-integration/)

### Python Memory Leaks & Scheduling Pitfalls
- [Understanding Pitfalls of Async Task Management in FastAPI Requests - Leapcell](https://leapcell.io/blog/understanding-pitfalls-of-async-task-management-in-fastapi-requests)
- [Enterprise Python Troubleshooting: Memory Bloat - Mindful Chase](https://www.mindfulchase.com/explore/troubleshooting-tips/programming-languages/enterprise-python-troubleshooting-diagnosing-memory-bloat-and-performance-drift.html)

---

*Feature research for v3.0 Integrations & Agents milestone*  
*Researched: 2026-04-08*  
*Confidence: MEDIUM-HIGH (official docs verified, integration patterns from credible sources, auth corrected from initial misconception)*
