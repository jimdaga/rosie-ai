# Feature Research

**Domain:** Developer productivity integrations in MCP-based architecture
**Researched:** 2026-04-08
**Confidence:** HIGH

## Feature Landscape

This research covers four feature areas for v3.0: Jira Cloud integration, GitHub integration, settings page overhaul, and AI scheduled agents. All features must work within the existing MCP (Model Context Protocol) architecture where the QueryEngine discovers tools from MCP servers at startup.

---

## 1. Jira Cloud Integration

### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| View assigned issues in active sprint | Core sprint workflow — users need to see what's on their plate | MEDIUM | JQL query: `assignee = currentUser() AND sprint in openSprints()`. API: `/rest/api/3/search/jql` with Basic Auth (email:token). Rate limit: points-based (2-51 points per call). |
| Issue detail view (summary, status, assignee, type) | Users expect full context for each issue | LOW | Single issue GET costs 2 points. Include fields: `summary`, `status`, `assignee`, `issuetype`, `priority`, `description`. |
| Authentication via API token | Jira Cloud deprecated passwords — API tokens are the only supported method for end users | LOW | Basic Auth with `email:API_token` (base64 encoded). User generates token at account.atlassian.com. Stored in config.json. |
| Issue status transitions (To Do → In Progress → Done) | Sprint workflow requires moving issues through states | MEDIUM | POST to `/rest/api/3/issue/{issueKey}/transitions`. Must fetch available transitions first (workflow-dependent). Write operations cost 1 point. |

### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Sprint cards on tasks page | Brings Jira sprint into unified task view — reduces context switching | HIGH | Render sprint issues alongside local todos. Sync every 15-30 min to respect rate limits. Cache locally (SQLite table for sprint issues). Visual distinction (Jira icon, project key prefix). |
| AI-generated sprint summaries | Rosie can summarize sprint progress in natural language ("3 done, 2 in progress, 1 blocked") | LOW | MCP tool calls Jira search, formats results as structured data, QueryEngine synthesizes summary. No new API calls beyond search. |
| Link local tasks to Jira issues | Bidirectional awareness — "This task relates to PROJ-123" | MEDIUM | Store Jira issue key in todos.jira_issue_key column. Fetch related issue details on demand. Enables rich provenance tracking. |
| JQL-based custom filters | Power users want "show me all bugs assigned to me" or team-specific queries | MEDIUM | Store custom JQL queries in config.json per-integration settings. Expose as dropdown in sprint card UI. Validates queries against Jira API. |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Create Jira issues from Rosie chat | "It'd be convenient to create issues via chat" | Jira issue creation requires extensive metadata (project, issue type, required fields vary by project config). Chat UX would be cumbersome ("What project? What type? Summary? Description?"). | Provide deep link to Jira issue creation page pre-filled with context from chat. Opens in browser with one click. |
| Real-time Jira sync (webhooks) | "I want instant updates when issues change" | Requires public webhook endpoint (no-go for local app) or polling at <5s intervals (violates rate limits — burst limit is per-second). | Poll every 15-30 min with conditional requests (ETags). Cache aggressively. UI shows last sync time. |
| Full Jira project management (epics, versions, releases) | "Why not replicate Jira in Rosie?" | Scope creep. Jira's UI exists for this. Rosie's value is aggregation + AI reasoning, not replacing Jira. | Focus on read-heavy personal dashboard. Link out to Jira for complex operations. |
| Comment/edit issues inline | "I want to update issues without leaving Rosie" | Comments require markdown→Jira format conversion (ADF — Atlassian Document Format). Editing requires field-level permissions checks. High complexity, low value. | Show comments read-only. Provide "Open in Jira" button for editing. Reserve writes for status transitions only (high-value, low-risk). |

---

## 2. GitHub Integration

### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| View open pull requests on tracked repos | Core code review workflow — need visibility into pending PRs | MEDIUM | API: `GET /repos/{owner}/{repo}/pulls?state=open`. Fine-grained PAT needs `pull_requests:read` permission. Rate limit: 5,000 req/hr (authenticated). |
| PR detail view (title, author, status, branch, checks) | Users need full PR context to decide priority | LOW | Single PR GET: `GET /repos/{owner}/{repo}/pulls/{number}`. Include: `title`, `user`, `state`, `base`, `head`, `mergeable`, `draft`, `checks`. |
| Repository activity feed (commits, PRs, issues) | Passive awareness of what's happening in tracked repos | MEDIUM | API: `GET /repos/{owner}/{repo}/commits` (last 30 days). `GET /repos/{owner}/{repo}/issues`. Combined view sorted by timestamp. Pagination via `page` param. |
| Authentication via fine-grained PAT | GitHub deprecated passwords, classic PATs less secure than fine-grained | LOW | Fine-grained PAT with repo-scoped permissions (`pull_requests`, `issues`, `contents` read-only). Stored in config.json. Header: `Authorization: Bearer <token>`. |

### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| AI PR summaries from diff | Rosie reads PR diffs and generates natural language summaries ("Refactored auth module, added 3 tests") | HIGH | Fetch diff via `GET /repos/{owner}/{repo}/pulls/{number}/files`. Parse diff hunks. QueryEngine summarizes code changes. Requires context-aware prompting (avoid hallucinating intent). |
| PR review comment extraction | Pull key review comments into unified view — highlights blockers/questions | MEDIUM | API: `GET /repos/{owner}/{repo}/pulls/{number}/comments`. Parse `diff_hunk`, `position`, `body`. Surface unresolved threads (no replies or not resolved). |
| Cross-repo activity dashboard | Aggregate activity from multiple repos user tracks — reduces tab overload | LOW | Loop over configured repos, fetch activity, merge + sort. Cache per-repo results (15-30 min TTL). Use conditional requests (ETags) to avoid wasted API calls. |
| Link local tasks to GitHub issues/PRs | "This task is blocked by PR #456" — provenance tracking | MEDIUM | Store GitHub URL in todos.github_link column. Fetch issue/PR metadata on demand. Rich preview when viewing task detail. |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Real-time GitHub activity (webhooks) | "I want instant notifications when PRs merge" | Requires public webhook endpoint (local app can't receive). Polling <5s violates best practices (5,000/hr = ~83/min = ~1.4/sec budget). | Poll every 15-30 min with ETags. Use GitHub's `Last-Modified` header to detect changes. Display "last synced" timestamp. |
| Create PRs from Rosie | "I want to push branches and open PRs via chat" | PR creation requires push access (write PAT). Git operations (branch, commit, push) outside Rosie's scope. Complex UX ("What's the base branch? Title? Description?"). | Provide deep link to GitHub's "Compare & pull request" page. User finishes in browser. |
| Inline code review (approve, comment, request changes) | "I want to review PRs in Rosie" | GitHub review UX (diff view, line comments, threading) is complex. Reproducing it = massive scope. Review approvals require write PAT + org permissions. | Show PR diffs read-only. Link to GitHub for actual review. Focus on AI-powered summaries to help prioritize reviews. |
| GitHub Actions workflow management | "Show me CI status and re-run failed jobs" | Actions API is extensive (workflows, runs, jobs, artifacts). Re-running requires write access. Complexity high, value low (GitHub UI handles this). | Show workflow run status (success/failure) as PR metadata. Link to GitHub Actions tab for details. |

---

## 3. Settings Page Overhaul

### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Per-integration configuration pages | Each integration (Jira, GitHub, Google) has unique settings — consolidated page is cluttered | MEDIUM | Streamlit `st.navigation` with dynamic page list. Sections: "Jira Settings", "GitHub Settings", "Google Workspace Settings". Each section isolated. |
| Credential input with validation | Users need immediate feedback if credentials are wrong | MEDIUM | Test credentials on save (Jira: `GET /rest/api/3/myself`, GitHub: `GET /user`). Show success/error message. Store in config.json encrypted (or warn about plaintext). |
| MCP server status dashboard | Users need to know which servers are connected (rosie-tools, google-workspace, jira-mcp, github-mcp) | LOW | Already exists — enhance with per-server tool count, health check timestamp, reconnect button. |
| Integration enable/disable toggles | Not all users use Jira/GitHub — let them hide unused integrations | LOW | Boolean flags in config.json: `integrations.jira.enabled`, `integrations.github.enabled`. MCP servers conditionally started based on flags. UI hides disabled sections. |

### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Guided setup wizard for integrations | First-time setup is intimidating — wizard walks through credential generation | HIGH | Multi-step form: (1) Choose integration, (2) Generate token (instructions + link), (3) Paste token, (4) Test connection, (5) Configure preferences. Saves to config.json. |
| AI chat personality customization | Users want to tune Rosie's tone (formal, casual, concise, detailed) | LOW | Dropdown with presets: "Concise", "Detailed", "Friendly", "Formal". Maps to system prompt variations. Stored in config.json, injected into QueryEngine. |
| Sync frequency per integration | Power users want fine-grained control (sync Jira every 10 min, GitHub every 30 min) | MEDIUM | Sliders/inputs for each integration's poll interval. Stored in config.json. Scheduler reads these values. Validate min/max (prevent <5 min to respect rate limits). |
| Export/import settings | Users want to backup config or share across machines | LOW | JSON export button → downloads config.json (minus sensitive fields). Import button → validates + merges. Warns on conflicts. |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| OAuth flow for Jira/GitHub in-app | "I don't want to manually copy/paste tokens" | OAuth requires callback URL (localhost redirect works, but adds complexity). GitHub fine-grained PATs don't support OAuth (only classic PATs). Jira Cloud doesn't support OAuth for personal use (requires app registration). | Provide clear step-by-step instructions with screenshots. Link directly to token generation pages. Validate tokens immediately to catch mistakes. |
| Plugin system for third-party integrations | "Let me add my own integrations" | Opens security risks (untrusted code execution). MCP servers already extensible — users can write their own. Plugin UI/management adds significant complexity. | Document how to write custom MCP servers. Provide templates for common patterns (API client, polling scheduler). Users add to mcp_servers.json manually. |
| Cloud-synced settings across devices | "I want my config on all my machines" | Requires cloud storage backend (S3, Drive). Conflict resolution for concurrent edits. Security risk (credentials in cloud). | Config lives in ~/.local-agent/config.json. Users manually copy to other machines or use symlinks to Dropbox/iCloud Drive. |

---

## 4. AI Scheduled Agents

### Table Stakes (Users Expect These)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Scheduled prompts (daily/weekly summaries) | Users want automated briefings without manual queries | MEDIUM | APScheduler BackgroundScheduler runs while Streamlit app is running. Cron-style schedules: "8am daily", "Monday 9am weekly". Executes QueryEngine.query() with predefined prompts. |
| In-app notification system | Users need to see agent-generated summaries without checking separate UI | MEDIUM | Session-state notification queue (per-user). Agent jobs append messages. Homepage shows notification badge + list. Marks read/dismissed. Persists in SQLite (notifications table). |
| Configurable schedule per agent | Different users want different timings (some want 8am, others 6pm) | LOW | Each agent has `schedule` field (cron syntax). UI shows dropdown presets + "custom" option. Stored in config.json. Scheduler loads dynamically. |
| Agent enable/disable | Not all users want automated summaries — respect preferences | LOW | Boolean `enabled` flag per agent in config.json. Scheduler skips disabled agents. UI shows toggle switches. |

### Differentiators (Competitive Advantage)

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Context-aware daily briefing | Rosie combines todos, calendar, Jira sprint, GitHub PRs into cohesive morning summary | MEDIUM | Predefined prompt: "Daily briefing: pending tasks, today's calendar, active sprint issues, open PRs needing review". QueryEngine uses all available MCP tools. Cached result shown on homepage. |
| Smart scheduling (skip weekends, holidays) | Users don't want briefings on days off | MEDIUM | Config option: `skip_weekends: true`, `skip_holidays: true`. Integrate with Python `holidays` library for US holidays (or user-configured country). Scheduler checks before executing. |
| Agent result history | Users want to review past summaries ("What was Monday's briefing?") | MEDIUM | SQLite table: `agent_runs (id, agent_name, scheduled_time, result_text, tokens_used)`. UI page: "Agent History" with date filter. Shows cost tracking (tokens). |
| Custom agent creation | Power users want to define their own scheduled prompts ("Weekly PR review summary every Friday") | HIGH | UI form: agent name, schedule (cron), prompt template, enabled flag. Stored in config.json `custom_agents` array. Scheduler dynamically loads. Validates cron syntax. |

### Anti-Features (Commonly Requested, Often Problematic)

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Email/Slack notifications for summaries | "I want briefings pushed to my inbox/Slack" | Requires SMTP config (email) or Slack webhook (API token). Adds integration complexity. Users already check Rosie daily — in-app notifications sufficient. | In-app notifications on homepage. Add badge count to browser tab title (Streamlit custom component). |
| Agents that take actions (create tasks, update Jira) | "Automate task creation from sprint status" | Risk of runaway behavior (agent creates duplicates, wrong priority). Requires explicit user consent per action. Adds complexity (action queuing, rollback). | Agents are read-only (summaries, insights). Suggest actions in notification ("I noticed 3 PRs need review — want me to add tasks?"). User confirms before writes. |
| Real-time agent triggers (event-driven) | "Run agent when new PR opens" | Requires webhooks (not feasible for local app) or aggressive polling (<5 min). Event detection adds complexity (delta tracking). | Scheduled agents on reasonable intervals (15-30 min). Users accept eventual consistency. Focus on "morning briefing" and "end-of-day summary" use cases. |
| Multi-user agent orchestration | "Coordinate agents across team members" | Rosie is single-user local app. Multi-user requires server deployment, auth, shared state. Massive scope change. | Each user runs their own Rosie instance with their own agents. Share insights manually (export summaries to Slack/email). |

---

## Feature Dependencies

```
Jira Integration
    ├──requires──> MCP Client Infrastructure (DONE — v2.0)
    ├──requires──> Config System (DONE — v2.0)
    └──enhances──> Task Management (DONE — v2.0)

GitHub Integration
    ├──requires──> MCP Client Infrastructure (DONE — v2.0)
    ├──requires──> Config System (DONE — v2.0)
    └──enhances──> Task Management (DONE — v2.0)

Settings Page Overhaul
    ├──requires──> Config System (DONE — v2.0)
    ├──requires──> Streamlit Navigation (DONE — v2.0)
    ├──enables──> Jira Integration (credential input)
    └──enables──> GitHub Integration (credential input)

AI Scheduled Agents
    ├──requires──> QueryEngine (DONE — v2.0)
    ├──requires──> MCP Tool Discovery (DONE — v2.0)
    ├──requires──> Notification System (NEW)
    ├──enhances──> Jira Integration (sprint summaries)
    └──enhances──> GitHub Integration (PR review summaries)

Sprint Cards on Tasks Page
    ├──requires──> Jira Integration (API client)
    ├──requires──> Task Management (DONE — v2.0)
    └──requires──> Periodic Sync (via Scheduled Agents or separate daemon)

Custom Agent Creation
    ├──requires──> AI Scheduled Agents (base infrastructure)
    └──requires──> Settings Page Overhaul (UI for agent config)
```

### Dependency Notes

- **Settings Page must ship first:** Jira and GitHub integrations need credential input UI before they can function.
- **Notification system is prerequisite for agents:** Without in-app notifications, scheduled agent output has nowhere to surface.
- **Sprint cards depend on polling:** Either piggyback on scheduled agents or run separate sync daemon. Scheduled agents preferred (unified infrastructure).
- **MCP server pattern is critical:** Jira and GitHub should be new MCP servers (jira-mcp, github-mcp) not tools added to rosie-tools. Keeps separation of concerns clean.

---

## MCP Architecture Implications

### How Integrations Map to MCP Servers

| Integration | MCP Server | Tools Exposed | Authentication |
|-------------|------------|---------------|----------------|
| **Jira Cloud** | `jira-mcp` | `search_issues`, `get_issue`, `transition_issue`, `get_sprint_issues` | API token from config.json → env var `JIRA_API_TOKEN`, `JIRA_EMAIL`, `JIRA_DOMAIN` |
| **GitHub** | `github-mcp` | `list_pulls`, `get_pull`, `list_commits`, `get_repo_activity`, `search_issues` | Fine-grained PAT from config.json → env var `GITHUB_TOKEN` |
| **Rosie Tools** | `rosie-tools` (existing) | `add_todo`, `list_todos`, `complete_todo`, `search_knowledge`, `daily_summary` (existing 9 tools) | N/A (local SQLite/ChromaDB) |
| **Google Workspace** | `google-workspace` (existing) | Gmail, Calendar, Docs tools (existing 19 tools) | OAuth via env vars `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET` |

### Tool Discovery Pattern

1. **Startup:** `MCPClientManager.connect()` reads `~/.local-agent/mcp_servers.json`
2. **Per-server:** Spawns MCP server process (stdio transport), calls `list_tools()`, builds routing map
3. **Runtime:** `QueryEngine` calls `mcp_client.get_claude_tools()` → all tools from all servers
4. **Tool execution:** `mcp_client.call_tool(name, args)` → routes to correct server based on routing map

### New MCP Server Implementation

Both `jira-mcp` and `github-mcp` follow same pattern as `rosie-tools`:

```python
# jira_mcp_server.py (new)
from mcp.server.fastmcp import FastMCP

def create_server(api_token: str, email: str, domain: str):
    mcp = FastMCP("jira-mcp")
    
    @mcp.tool()
    def search_issues(jql: str, max_results: int = 50) -> str:
        """Search Jira issues using JQL query."""
        # Call Jira API with Basic Auth
        # Return JSON results
    
    @mcp.tool()
    def get_sprint_issues() -> str:
        """Get issues in active sprint for current user."""
        # JQL: assignee = currentUser() AND sprint in openSprints()
    
    # ... more tools
    
    return mcp

if __name__ == "__main__":
    import os
    server = create_server(
        api_token=os.getenv("JIRA_API_TOKEN"),
        email=os.getenv("JIRA_EMAIL"),
        domain=os.getenv("JIRA_DOMAIN")
    )
    server.run(transport="stdio")
```

Configuration in `~/.local-agent/mcp_servers.json`:

```json
{
  "jira-mcp": {
    "command": "python",
    "args": ["-m", "local_agent.mcp_layer.jira_server"],
    "env": {
      "JIRA_API_TOKEN": "...",
      "JIRA_EMAIL": "user@company.com",
      "JIRA_DOMAIN": "company.atlassian.net"
    }
  },
  "github-mcp": {
    "command": "python",
    "args": ["-m", "local_agent.mcp_layer.github_server"],
    "env": {
      "GITHUB_TOKEN": "ghp_..."
    }
  }
}
```

Settings page writes to this JSON when users save credentials.

---

## MVP Definition

### Launch With (v3.0)

Core features needed to validate each integration area.

- [x] **Settings page refactor** — Per-integration config pages with credential input/validation
- [x] **Jira integration** — Search issues, view sprint issues, issue detail view, status transitions
- [x] **GitHub integration** — List PRs, PR detail view, repository activity feed
- [x] **Basic scheduled agents** — Daily summary agent (8am), notification system, enable/disable per agent
- [ ] **Sprint cards on tasks page** — Display Jira sprint issues alongside local todos
- [ ] **Repo cleanup** — README, .gitignore, LICENSE, Docker, GitHub Actions CI

### Add After Validation (v3.x)

Features to add once core integrations are working.

- [ ] **AI PR summaries** — Trigger: Users find value in PR list, want smarter prioritization
- [ ] **Custom agent creation** — Trigger: Users request variations on daily summary ("I want weekly review")
- [ ] **Cross-repo GitHub dashboard** — Trigger: Users track >3 repos, tab overload pain
- [ ] **Link local tasks to Jira/GitHub** — Trigger: Users manually note "blocked by PROJ-123", want rich linking
- [ ] **Agent result history** — Trigger: Users say "What was yesterday's briefing?"

### Future Consideration (v4+)

Features to defer until integrations proven valuable.

- [ ] **JQL custom filters for Jira** — Why defer: Power user feature, validate basic sprint view first
- [ ] **Smart scheduling (skip weekends)** — Why defer: Nice-to-have, not blocking adoption
- [ ] **Guided setup wizard** — Why defer: Polished UX, validate raw integration value first
- [ ] **GitHub PR review comments extraction** — Why defer: Requires diff parsing, validate PR list first
- [ ] **Export/import settings** — Why defer: Convenience feature, not critical for single-machine use

---

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Settings page per-integration sections | HIGH | MEDIUM | P1 |
| Jira search issues + sprint view | HIGH | MEDIUM | P1 |
| GitHub list PRs + activity feed | HIGH | MEDIUM | P1 |
| Basic scheduled agents (daily summary) | HIGH | MEDIUM | P1 |
| In-app notification system | HIGH | MEDIUM | P1 |
| Sprint cards on tasks page | HIGH | HIGH | P1 |
| Credential validation on save | MEDIUM | LOW | P2 |
| Integration enable/disable toggles | MEDIUM | LOW | P2 |
| AI PR summaries from diff | HIGH | HIGH | P2 |
| Custom agent creation | MEDIUM | HIGH | P2 |
| Link tasks to Jira/GitHub | MEDIUM | MEDIUM | P2 |
| Agent result history | MEDIUM | MEDIUM | P2 |
| JQL custom filters | LOW | MEDIUM | P3 |
| Smart scheduling (skip weekends) | LOW | MEDIUM | P3 |
| Guided setup wizard | MEDIUM | HIGH | P3 |
| Export/import settings | LOW | LOW | P3 |

**Priority key:**
- **P1:** Must have for v3.0 launch — core value delivery
- **P2:** Should have for v3.x — enhances core value, add when proven
- **P3:** Nice to have for v4+ — polish and power user features

---

## Integration Patterns Learned from Research

### Rate Limit Management

**Jira Cloud:**
- Points-based system (2-51 points per call depending on result size)
- Burst limit: per-second restrictions
- **Mitigation:** Poll every 15-30 min, cache aggressively, use pagination to limit result size

**GitHub:**
- 5,000 requests/hour for authenticated PATs
- Search API: 30 requests/min (separate limit)
- **Mitigation:** Use conditional requests (ETags), cache responses, poll every 15-30 min, exponential backoff on 429

### Authentication Patterns

**Jira Cloud:**
- Basic Auth with `email:API_token` (base64 encoded)
- API tokens expire March-May 2026 (new enforcement)
- **Storage:** config.json → env vars → MCP server process

**GitHub:**
- Fine-grained PAT (preferred over classic PATs)
- Scope: `pull_requests:read`, `issues:read`, `contents:read`
- Org admin approval required for some orgs (user has no control)
- **Storage:** config.json → env vars → MCP server process

### Polling vs Webhooks

Both Jira and GitHub: **Webhooks are NOT feasible** for local app (no public endpoint). Polling is required.

**Best practices (both platforms):**
1. **Conditional requests:** ETags (GitHub) reduce wasted bandwidth when no changes
2. **Extended intervals:** 15-30 min is safe for rate limits and respectful
3. **Exponential backoff:** On 429 (rate limit), back off with jitter
4. **Caching:** SQLite tables for sprint issues, PRs, activity (with TTL)
5. **User expectations:** Show "last synced" timestamp, educate that updates aren't instant

### MCP Server Security

**Secrets management:**
- Never embed credentials in code or commit to git
- Load from environment variables (set by MCP client from config.json)
- FastMCP 3.0 supports OAuth 2.1 for advanced auth flows (overkill for this use case)

**Access scoping:**
- Jira: Email-based access (user sees only what they have permissions for)
- GitHub: Fine-grained PAT scoped to specific repos (minimum necessary permissions)

### Streamlit + APScheduler Integration

**Known issues:**
- `BackgroundScheduler` triggers `missing ReportContext` warnings in Streamlit
- **Mitigation:** Suppress warnings via logging config, run scheduler in separate thread

**Lifecycle:**
- Start scheduler on Streamlit app startup (`@st.cache_resource`)
- Store results in session state or SQLite (not Streamlit session state — scheduler runs outside request context)
- Notifications table acts as queue between scheduler and UI

---

## Sources

**Jira Cloud:**
- [Basic auth for REST APIs](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/)
- [Manage API tokens](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/)
- [Rate limiting](https://developer.atlassian.com/cloud/jira/platform/rate-limiting/)
- [Common JQL queries for sprints](https://community.atlassian.com/forums/Jira-articles/Common-JQL-queries-for-sprints-in-Jira-Cloud/ba-p/1736456)
- [Jira Cloud platform REST API](https://developer.atlassian.com/cloud/jira/platform/rest/v3/intro/)

**GitHub:**
- [Managing personal access tokens](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [Fine-grained PAT permissions](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens)
- [REST API rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)
- [Pull request endpoints](https://docs.github.com/en/rest/pulls/pulls)
- [Best practices for REST API](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)

**MCP Architecture:**
- [MCP Best Practices](https://modelcontextprotocol.info/docs/best-practices/)
- [2026 MCP Roadmap](https://blog.modelcontextprotocol.io/posts/2026-mcp-roadmap/)
- [FastMCP Tutorial](https://www.firecrawl.dev/blog/fastmcp-tutorial-building-mcp-servers-python)
- [MCP Server Authentication](https://medium.com/@nikhil.mukesh44/setting-up-authentication-in-an-mcp-server-using-fastmcp-python-f24261d1c651)

**Streamlit + APScheduler:**
- [APScheduler in Streamlit discussion](https://discuss.streamlit.io/t/is-it-possible-to-include-a-kind-of-scheduler-within-streamlit/31279)
- [APScheduler User Guide](https://apscheduler.readthedocs.io/en/3.x/userguide.html)
- [Multipage apps with st.navigation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation)
- [Session State docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state)

---

*Feature research for: v3.0 Integrations & Agents*  
*Researched: 2026-04-08*
