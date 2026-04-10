# Architecture Research: v3.0 MCP Integration Architecture

**Domain:** MCP-based AI Assistant with External Integrations
**Researched:** 2026-04-10
**Confidence:** HIGH

## Executive Summary

This architecture research addresses how to integrate Jira Cloud, GitHub, per-integration settings, and server-side scheduled agents into the existing MCP-based local-agent system. The key architectural decision is **focused MCP servers** (Jira and GitHub as separate servers) over monolithic design, following 2026 MCP best practices. Credential management uses OS-native keyring with environment variable injection to MCP servers. APScheduler integration requires careful event loop management since MCP sessions are bound to a specific asyncio loop.

## Current MCP Architecture (v2.0)

### System Overview

```
┌──────────────────────────────────────────────────────────────┐
│                     Streamlit UI Layer                        │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐         │
│  │  Chat   │  │  Tasks  │  │Calendar │  │Settings │         │
│  └────┬────┘  └────┬────┘  └────┬────┘  └────┬────┘         │
│       │            │            │            │               │
├───────┴────────────┴────────────┴────────────┴───────────────┤
│                   Query Engine (MCP Client)                   │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  MCPClientManager (discovers tools, routes calls)    │    │
│  │  • Event loop bound                                  │    │
│  │  • Tool discovery via list_tools                     │    │
│  │  • Routing map: tool_name → server_name              │    │
│  └──────────────────────────────────────────────────────┘    │
├───────────────────────────────────────────────────────────────┤
│                      MCP Servers (stdio)                      │
│  ┌──────────────┐  ┌──────────────────────────────────┐      │
│  │ rosie-tools  │  │   google-workspace (external)   │      │
│  │ • todos      │  │   • gmail (19 tools total)      │      │
│  │ • notes      │  │   • calendar                     │      │
│  │ • search_kb  │  │   • docs                         │      │
│  └──────────────┘  └──────────────────────────────────┘      │
├───────────────────────────────────────────────────────────────┤
│                    Data Layer                                 │
│  ┌───────────┐  ┌────────────┐  ┌──────────────────┐         │
│  │ SQLite    │  │ ChromaDB   │  │  config.json     │         │
│  │ (emails.db)│  │(embeddings)│  │(~/.local-agent/) │         │
│  └───────────┘  └────────────┘  └──────────────────┘         │
└───────────────────────────────────────────────────────────────┘
```

### Key MCP Characteristics

| Characteristic | Current Implementation | Impact on v3.0 |
|----------------|------------------------|----------------|
| **Event Loop Binding** | MCP sessions bound to single event loop (resources.py creates loop, cached in Streamlit) | APScheduler must use same loop OR new thread-safe pattern |
| **Credential Passing** | google-workspace server receives OAuth client ID/secret via env vars in config.py | New servers (Jira, GitHub) need similar env var injection |
| **Tool Discovery** | Dynamic discovery via list_tools at startup | New servers auto-discovered, no QueryEngine changes needed |
| **Stdio Transport** | All servers communicate via stdin/stdout JSON-RPC | Same pattern for Jira/GitHub servers |
| **Config Location** | ~/.local-agent/mcp_servers.json (or get_default_config fallback) | Add jira-server, github-server to config |

## MCP Server Design Decision: Focused Servers vs Monolithic

### Research Findings (HIGH Confidence)

**MCP Best Practice (2026):** Each MCP server should have one clear, well-defined purpose. The 2026 MCP community consensus strongly favors **focused microservices** over monolithic mega-servers.

**From MCP Best Practices:**
> "Monolithic Anti-Pattern: a single 'Mega-Server' handling database, files, external APIs, and email. Instead: Focused Services — separate Database Server, File Server, API Gateway, and Email Server."

### Recommendation: Separate MCP Servers

**Decision:** Create `jira-server` and `github-server` as separate MCP servers, NOT as tools added to rosie_server.py.

#### Tradeoff Analysis

| Aspect | Separate Servers (✓ RECOMMENDED) | Add to rosie-server |
|--------|----------------------------------|---------------------|
| **Isolation** | ✓ Failures in Jira API don't crash rosie-tools | ✗ Single failure point for all internal tools |
| **Credential Scope** | ✓ Each server has minimal credentials via env | ✗ rosie-server would need all credentials |
| **Development** | ✓ Independent testing, iteration, deployment | ✗ Changes to Jira impact todo/search tools |
| **MCP Best Practice** | ✓ Follows 2026 focused services pattern | ✗ Anti-pattern: monolithic server |
| **Scaling** | ✓ Can run on different threads/processes | ✗ All tools share same process |
| **Complexity** | ✗ More servers to configure/manage | ✓ Single server simpler for small scale |
| **Startup Time** | ✗ Slightly longer (more stdio connections) | ✓ Faster startup (fewer processes) |

**Why Separate Wins:**
1. **Security:** Jira/GitHub credentials isolated from local SQLite/ChromaDB access
2. **Reliability:** External API failures (rate limits, network) don't affect local tools
3. **Maintainability:** Clear boundaries between local data (rosie) and external integrations
4. **Future-proofing:** Easy to add Slack, Linear, etc. as new servers
5. **Industry Standard:** Matches how google-workspace server is already structured

### Implementation Pattern

```python
# mcp_layer/jira_server.py (NEW)
from mcp.server.fastmcp import FastMCP
from jira import JIRA  # atlassian-python-api or pycontribs/jira

def create_server(jira_url: str, api_token: str, user_email: str):
    mcp = FastMCP("jira-server")
    jira_client = JIRA(server=jira_url, basic_auth=(user_email, api_token))
    
    @mcp.tool()
    def get_sprint_issues(board_id: int, state: str = "active") -> str:
        """Get issues in current sprint for a Jira board."""
        # Implementation
    
    @mcp.tool()
    def get_my_assigned_issues() -> str:
        """Get issues assigned to the authenticated user."""
        # Implementation
    
    return mcp

# Main entry point reads credentials from env vars
if __name__ == "__main__":
    import os
    jira_url = os.getenv("JIRA_URL")
    api_token = os.getenv("JIRA_API_TOKEN")
    user_email = os.getenv("JIRA_USER_EMAIL")
    server = create_server(jira_url, api_token, user_email)
    server.run(transport="stdio")
```

## Credential Management Architecture

### Research Findings

**Python Keyring (2026):** OS-native credential storage is the recommended pattern for desktop applications. Keyring interfaces with macOS Keychain, providing secure, encrypted storage without custom encryption code.

**MCP Security Best Practice:** Never embed credentials in MCP config files. Use environment variables or secrets manager, ideally with short-lived tokens and automatic rotation.

### Recommended Flow: Keyring → Environment Variables → MCP Server

```
┌─────────────────────────────────────────────────────────────┐
│ 1. User Configuration (Settings Page)                       │
│    ┌──────────────────────────────────────────────────┐    │
│    │ UI: Input Jira URL, API Token, User Email        │    │
│    │  → Validate credentials (test API call)          │    │
│    │  → Store in OS Keyring via python keyring lib    │    │
│    │  → Save non-secret metadata to config.json       │    │
│    └──────────────────────────────────────────────────┘    │
├─────────────────────────────────────────────────────────────┤
│ 2. MCP Server Startup (resources.py or on-demand)           │
│    ┌──────────────────────────────────────────────────┐    │
│    │ Read config.json → check which integrations      │    │
│    │   enabled (jira_enabled: true)                   │    │
│    │ For each enabled integration:                    │    │
│    │   → Retrieve secrets from keyring                │    │
│    │   → Build env dict for MCP server config         │    │
│    │   → Pass to MCPClientManager.connect()           │    │
│    └──────────────────────────────────────────────────┘    │
├─────────────────────────────────────────────────────────────┤
│ 3. MCP Server Process (jira_server.py)                      │
│    ┌──────────────────────────────────────────────────┐    │
│    │ if __name__ == "__main__":                        │    │
│    │     jira_url = os.getenv("JIRA_URL")              │    │
│    │     api_token = os.getenv("JIRA_API_TOKEN")       │    │
│    │     user_email = os.getenv("JIRA_USER_EMAIL")     │    │
│    │     # Create Jira client, register tools          │    │
│    └──────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

### Configuration Schema

**config.json** (non-secrets only):
```json
{
  "timezone": "US/Eastern",
  "integrations": {
    "jira": {
      "enabled": true,
      "url": "https://your-company.atlassian.net",
      "user_email": "user@company.com",
      "default_board_id": 123,
      "filter_jql": "assignee=currentUser() AND sprint in openSprints()"
    },
    "github": {
      "enabled": true,
      "repos": ["owner/repo1", "owner/repo2"],
      "username": "githubuser"
    }
  },
  "agents": {
    "daily_summary": {
      "enabled": true,
      "schedule": "0 8 * * *",  // cron format: 8am daily
      "prompt": "Generate a brief summary of today's tasks and calendar"
    }
  }
}
```

**Keyring storage** (secrets):
```python
import keyring

# Store
keyring.set_password("local-agent", "jira_api_token", token_value)
keyring.set_password("local-agent", "github_pat", pat_value)

# Retrieve (at MCP server startup)
jira_token = keyring.get_password("local-agent", "jira_api_token")
github_pat = keyring.get_password("local-agent", "github_pat")
```

### Security Considerations

| Concern | Mitigation |
|---------|------------|
| **Keyring master password** | macOS Keychain uses system login password (already secure) |
| **Token exposure in env vars** | Env vars only visible to spawned child process (MCP server), not globally |
| **Token leakage in logs** | MCP servers must NOT log credentials (redact in structlog output) |
| **Stale tokens** | Settings page provides "Test Connection" to validate before saving |
| **Token rotation** | Manual for PATs (GitHub, Jira Cloud), user re-enters in Settings |

### API Token vs OAuth Comparison

| Integration | Auth Method | Rationale |
|-------------|-------------|-----------|
| **Jira Cloud** | API Token (email + token via Basic Auth) | User has no admin access, can't set up OAuth app |
| **GitHub** | Personal Access Token (PAT) with Bearer auth | Same reason — user can't register OAuth app without org admin |
| **Google Workspace** | OAuth 2.0 (existing pattern) | Already implemented, user has GCP project access |

**Important:** Jira Cloud uses API Tokens with Basic Auth (`base64(email:token)`), NOT Bearer tokens like GitHub. Jira Server/Data Center uses PATs with Bearer auth, but Jira Cloud does not support this as of 2026.

## APScheduler Integration with MCP Event Loop

### Research Findings

**APScheduler AsyncIO Pattern:** AsyncIOScheduler is designed for asyncio applications and runs jobs in the same event loop. Critical requirement: the scheduler must be created in the context of an active event loop.

**MCP Constraint:** MCPClientManager sessions are bound to a specific event loop (created in `resources.py`). All tool calls must use `loop.run_until_complete()` with that same loop.

### Challenge: Scheduled Jobs Need MCP Access

**Problem:** Scheduled agents need to:
1. Call MCP tools (e.g., `daily_summary`, `search_knowledge`)
2. Use the existing MCP event loop (can't create new one)
3. Run in background while Streamlit serves requests

**Solution:** AsyncIOScheduler running in a background thread with event loop hand-off.

### Recommended Architecture: Dual-Loop Pattern

```python
# New module: src/local_agent/agents/scheduler.py

import asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

class AgentScheduler:
    """
    Manages scheduled AI agents that run periodically and post notifications.
    
    Uses a background thread with its own event loop to avoid blocking Streamlit.
    Scheduled jobs invoke MCP tools via the main MCP event loop using thread-safe
    asyncio.run_coroutine_threadsafe().
    """
    
    def __init__(self, mcp_client, mcp_loop, config: dict):
        self.mcp_client = mcp_client
        self.mcp_loop = mcp_loop  # Main event loop from resources.py
        self.config = config
        self.scheduler = None
        self.bg_thread = None
        self.bg_loop = None
        
    def start(self):
        """Start scheduler in background thread."""
        self.bg_loop = asyncio.new_event_loop()
        self.scheduler = AsyncIOScheduler(event_loop=self.bg_loop)
        
        # Register jobs from config
        for agent_name, agent_config in self.config.get('agents', {}).items():
            if agent_config.get('enabled'):
                self.scheduler.add_job(
                    func=self._run_agent,
                    args=[agent_name, agent_config],
                    trigger=CronTrigger.from_crontab(agent_config['schedule']),
                    id=agent_name,
                )
        
        # Start scheduler in background thread
        self.bg_thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self.bg_thread.start()
    
    def _run_scheduler(self):
        """Run scheduler in background thread (dedicated event loop)."""
        asyncio.set_event_loop(self.bg_loop)
        self.scheduler.start()
        self.bg_loop.run_forever()
    
    async def _run_agent(self, agent_name: str, agent_config: dict):
        """
        Execute a scheduled agent. Runs in bg_loop, but calls MCP tools
        via mcp_loop using run_coroutine_threadsafe.
        """
        prompt = agent_config.get('prompt', '')
        
        # Call MCP tool in main loop from background thread
        future = asyncio.run_coroutine_threadsafe(
            self.mcp_client.call_tool("daily_summary", {}),
            self.mcp_loop
        )
        result = future.result(timeout=30)
        
        # Post notification to in-app notification queue (SQLite table)
        self._save_notification(agent_name, result)
    
    def _save_notification(self, agent_name: str, message: str):
        """Save notification to SQLite for UI display."""
        # INSERT INTO notifications (agent_name, message, created_at, read)
        pass
```

### Event Loop Interaction Diagram

```
┌────────────────────────────────────────────────────────────┐
│ Main Thread (Streamlit + MCP)                              │
│                                                             │
│  ┌──────────────────────────────────────────────┐          │
│  │ resources.py (cached):                       │          │
│  │   mcp_loop = asyncio.new_event_loop()        │          │
│  │   mcp_client.connect(config)                 │          │
│  │   # Sessions bound to mcp_loop               │          │
│  └──────────────────────────────────────────────┘          │
│                        │                                    │
│                        │ (cached, reused)                   │
│                        ↓                                    │
│  ┌──────────────────────────────────────────────┐          │
│  │ QueryEngine.query():                         │          │
│  │   mcp_loop.run_until_complete(               │          │
│  │     mcp_client.call_tool(...)                │          │
│  │   )                                           │          │
│  └──────────────────────────────────────────────┘          │
└───────────────┬────────────────────────────────────────────┘
                │
                │ (asyncio.run_coroutine_threadsafe)
                │
┌───────────────┴────────────────────────────────────────────┐
│ Background Thread (APScheduler)                             │
│                                                             │
│  ┌──────────────────────────────────────────────┐          │
│  │ AgentScheduler._run_scheduler():             │          │
│  │   bg_loop = asyncio.new_event_loop()         │          │
│  │   scheduler = AsyncIOScheduler(bg_loop)      │          │
│  │   bg_loop.run_forever()                      │          │
│  └──────────────────────────────────────────────┘          │
│                        │                                    │
│                        ↓ (scheduled trigger)                │
│  ┌──────────────────────────────────────────────┐          │
│  │ _run_agent():                                │          │
│  │   future = asyncio.run_coroutine_threadsafe( │          │
│  │     mcp_client.call_tool(...),               │          │
│  │     mcp_loop  # ← Main loop!                 │          │
│  │   )                                           │          │
│  │   result = future.result()                   │          │
│  └──────────────────────────────────────────────┘          │
└────────────────────────────────────────────────────────────┘
```

### APScheduler Best Practices for Production

| Practice | Implementation |
|----------|----------------|
| **Job Persistence** | For v3.0: MemoryJobStore (jobs defined in config.json). Future: SQLAlchemyJobStore for dynamic scheduling |
| **Error Handling** | Wrap `_run_agent` in try/except, log failures to SQLite `agent_logs` table |
| **Timezone Awareness** | Use `timezone='US/Eastern'` (from config.get_user_timezone) in scheduler |
| **Graceful Shutdown** | `scheduler.shutdown(wait=True)` in app teardown (not critical for Streamlit) |
| **Rate Limiting** | Space agent schedules apart (e.g., daily summary at 8am, weekly digest Sunday 9am) |

## Component Integration Map (v3.0 Additions)

### New Components

| Component | Path | Responsibility | Depends On |
|-----------|------|----------------|------------|
| **jira_server.py** | mcp_layer/jira_server.py | Expose Jira API as MCP tools | jira library, env vars from keyring |
| **github_server.py** | mcp_layer/github_server.py | Expose GitHub API as MCP tools | PyGithub, env vars from keyring |
| **credential_manager.py** | config/credentials.py | Keyring get/set wrapper, validation | keyring library |
| **scheduler.py** | agents/scheduler.py | APScheduler + MCP integration | APScheduler, mcp_client, asyncio |
| **notifications.py** | storage/notifications.py | SQLite table for in-app notifications | SQLite conn |
| **settings_integrations.py** | pages/settings_integrations.py | Per-integration config UI | credential_manager, streamlit |

### Modified Components

| Component | Modification | Why |
|-----------|--------------|-----|
| **mcp_layer/config.py** | Add jira-server, github-server to get_default_config | Enable new servers |
| **resources.py** | Initialize AgentScheduler if agents enabled in config | Start background scheduling |
| **pages/settings.py** | Split into tabs: General, Integrations, Agents | Organize growing config surface |
| **storage/database.py** | Add `notifications` and `agent_logs` tables | Persist agent output |
| **config.py** | Load integrations and agents from config.json | Extend config schema |

### Data Flow: User Configures Jira Integration

```
1. User navigates to Settings → Integrations → Jira
   ↓
2. Input form: URL, User Email, API Token, Board ID, JQL filter
   ↓
3. Click "Test Connection"
   ↓
4. credential_manager.validate_jira(url, email, token)
   → Makes test API call to Jira /myself endpoint
   → Returns success or error message
   ↓
5. If valid, click "Save"
   ↓
6. credential_manager.save_jira_credentials(email, token)
   → keyring.set_password("local-agent", "jira_api_token", token)
   ↓
7. config.save_integration("jira", {enabled: true, url, email, board_id, jql})
   → Update config.json (no secrets)
   ↓
8. UI prompts: "Restart app to connect Jira MCP server"
   ↓
9. On next startup:
   resources.py → load_mcp_config() → reads config.json
   → sees jira.enabled = true
   → retrieves token from keyring
   → builds env dict: {JIRA_URL, JIRA_API_TOKEN, JIRA_USER_EMAIL}
   → adds to MCP server config
   → MCPClientManager.connect() spawns jira-server process
   ↓
10. jira-server tools now available in QueryEngine
```

## Architectural Patterns

### Pattern 1: Credential Injection via Environment Variables

**What:** Secrets retrieved from keyring at startup, injected into MCP server processes via env dict in StdioServerParameters.

**When to use:** Any MCP server requiring authentication to external services (Jira, GitHub, Slack, etc.).

**Trade-offs:**
- **Pro:** Keeps secrets out of config files, logs, version control
- **Pro:** Standard MCP pattern (see google-workspace server)
- **Pro:** Each server process isolated, can't access other servers' credentials
- **Con:** Requires app restart to update credentials (acceptable for v3.0)

**Example:**
```python
# mcp_layer/config.py
def load_mcp_config(config_path: Path | str | None = None) -> dict:
    config = {}
    user_config = load_user_config()  # from config.json
    
    # Jira server
    if user_config.get("integrations", {}).get("jira", {}).get("enabled"):
        jira_config = user_config["integrations"]["jira"]
        jira_token = keyring.get_password("local-agent", "jira_api_token")
        config["jira-server"] = {
            "command": sys.executable,
            "args": ["-m", "local_agent.mcp_layer.jira_server"],
            "env": {
                "JIRA_URL": jira_config["url"],
                "JIRA_USER_EMAIL": jira_config["user_email"],
                "JIRA_API_TOKEN": jira_token,
            }
        }
    
    # GitHub server
    if user_config.get("integrations", {}).get("github", {}).get("enabled"):
        github_config = user_config["integrations"]["github"]
        github_pat = keyring.get_password("local-agent", "github_pat")
        config["github-server"] = {
            "command": sys.executable,
            "args": ["-m", "local_agent.mcp_layer.github_server"],
            "env": {
                "GITHUB_PAT": github_pat,
                "GITHUB_REPOS": ",".join(github_config.get("repos", [])),
            }
        }
    
    return config
```

### Pattern 2: Thread-Safe Event Loop Handoff for Background Jobs

**What:** Background thread (APScheduler) schedules async jobs that need to call MCP tools. Use `asyncio.run_coroutine_threadsafe()` to submit coroutines to the main event loop from background thread.

**When to use:** Scheduled agents, background sync tasks, periodic health checks — any background work requiring MCP tool access.

**Trade-offs:**
- **Pro:** Respects MCP event loop binding (sessions not transferable across loops)
- **Pro:** Thread-safe, prevents "no current event loop" errors
- **Pro:** Background thread doesn't block Streamlit UI
- **Con:** Adds complexity vs simple `await` in same loop
- **Con:** Debugging async issues across threads harder

**Example:**
```python
# In background thread's event loop
async def scheduled_job():
    # Submit to main loop, wait for result
    future = asyncio.run_coroutine_threadsafe(
        mcp_client.call_tool("search_knowledge", {"query": "today's meetings"}),
        main_event_loop  # Loop from resources.py
    )
    result = future.result(timeout=30)  # Block background thread, not main
    process_result(result)
```

### Pattern 3: Settings Page Modularization

**What:** Split settings.py into tabbed sub-pages for General, Integrations (per-integration), and Agents.

**When to use:** Settings surface grows beyond 5-6 distinct config areas.

**Trade-offs:**
- **Pro:** Better UX, less scrolling, clear categorization
- **Pro:** Each integration gets dedicated space for complex config (Jira JQL, GitHub repo list)
- **Pro:** Easier to maintain (integration logic in own functions)
- **Con:** Slightly more code vs single-page settings

**Example:**
```python
# pages/settings.py
def settings_page():
    tab1, tab2, tab3 = st.tabs(["General", "Integrations", "Agents"])
    
    with tab1:
        render_general_settings()  # Timezone, theme, RAG stats
    
    with tab2:
        render_integrations()  # Sub-tabs for Jira, GitHub, future Slack
    
    with tab3:
        render_agents()  # Configure scheduled agents

def render_integrations():
    jira_tab, github_tab = st.tabs(["Jira", "GitHub"])
    
    with jira_tab:
        render_jira_settings()  # URL, token, board, JQL
    
    with github_tab:
        render_github_settings()  # PAT, repos, filters
```

## Data Flow: Scheduled Agent Execution

```
[08:00 AM - Cron trigger fires]
    ↓
[Background Thread: AgentScheduler.bg_loop]
    ↓
[scheduled_job("daily_summary") async function]
    ↓
[asyncio.run_coroutine_threadsafe(
    mcp_client.call_tool("daily_summary", {}),
    main_event_loop
)]
    ↓
[Main Thread: mcp_loop.run_until_complete()]
    ↓
[MCPClientManager.call_tool() → rosie-server → daily_summary tool]
    ↓
[Returns: JSON with pending tasks, calendar summary]
    ↓
[future.result() in background thread]
    ↓
[Format result, INSERT INTO notifications (agent, message, created_at)]
    ↓
[User opens app, sees notification badge in sidebar]
```

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| **Single user (v3.0)** | Current architecture sufficient. MemoryJobStore for agents, keyring for credentials, single event loop. Expected: 5-10 MCP servers max, 3-5 scheduled agents. |
| **Small team (5-10 users)** | If hosted centrally: switch to PostgreSQL (from SQLite), Redis-backed APScheduler job store, per-user credential isolation. Still single-process MCP client (Streamlit multi-user concurrency handles sessions). |
| **Multi-tenant SaaS** | Major refactor: multi-process architecture, per-tenant MCP client pools, OAuth instead of PATs (if org admin access), horizontal scaling with load balancer. Out of scope for v3.0. |

### First Bottleneck: MCP Server Startup Latency

**Symptom:** With 5+ MCP servers (rosie, google-workspace, jira, github, future slack, linear), app startup takes 5-10 seconds.

**Mitigation:** Lazy-load optional servers. Core servers (rosie, google-workspace) connect at startup. Integration servers (jira, github) connect on-demand when first tool call attempted.

**Implementation:**
```python
# In MCPClientManager
async def connect_on_demand(self, server_name: str):
    """Connect to server lazily on first tool call."""
    if server_name in self._sessions:
        return  # Already connected
    
    server_config = self.lazy_configs.get(server_name)
    if server_config:
        await self._connect_single_server(server_name, server_config)
```

## Anti-Patterns

### Anti-Pattern 1: Storing Credentials in config.json

**What people do:** Add `"jira_api_token": "xyz123"` to config.json for convenience.

**Why it's wrong:**
- Config.json often committed to git (or accidentally exposed)
- No encryption at rest
- Violates MCP security best practices
- macOS Keychain provides free, secure storage

**Do this instead:** Use keyring library, store only non-secrets in config.json. If token needed for debugging, use environment variable override: `JIRA_API_TOKEN=xyz python -m streamlit run app.py`.

### Anti-Pattern 2: Creating New Event Loop in Scheduled Jobs

**What people do:**
```python
async def scheduled_job():
    loop = asyncio.new_event_loop()  # ❌ Wrong
    result = loop.run_until_complete(mcp_client.call_tool(...))
```

**Why it's wrong:** MCP sessions are bound to the original event loop (from resources.py). Creating a new loop breaks the binding, causing "session not initialized" errors.

**Do this instead:** Use `asyncio.run_coroutine_threadsafe()` to submit to the main loop from background thread (see Pattern 2).

### Anti-Pattern 3: Monolithic MCP Server for All Tools

**What people do:** Add Jira/GitHub tools to rosie_server.py to avoid managing multiple servers.

**Why it's wrong:**
- Violates 2026 MCP best practice (focused services)
- Single failure point (Jira API down crashes todo access)
- Credential sprawl (one server needs all secrets)
- Testing harder (can't isolate Jira integration tests)

**Do this instead:** Create focused servers. Slightly more config overhead, but massive maintainability/security win.

### Anti-Pattern 4: Blocking Main Event Loop with Synchronous API Calls

**What people do:** In MCP server tool implementation:
```python
@mcp.tool()
def get_issues(board_id: int) -> str:
    response = requests.get(f"{jira_url}/rest/api/3/board/{board_id}/issues")  # ❌ Blocks
    return response.text
```

**Why it's wrong:** Blocks asyncio event loop, freezing all other MCP tool calls and Streamlit UI during network I/O.

**Do this instead:** Use async HTTP client (httpx) or run sync calls in thread pool:
```python
@mcp.tool()
async def get_issues(board_id: int) -> str:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"{jira_url}/rest/api/3/board/{board_id}/issues")
    return response.text
```

## Integration Points

### External Services

| Service | Integration Pattern | Auth | Notes |
|---------|---------------------|------|-------|
| **Jira Cloud** | MCP server (stdio) → jira library → REST API | Basic Auth (email + API token base64) | API token generated at id.atlassian.com/manage-profile/security/api-tokens |
| **GitHub** | MCP server (stdio) → PyGithub → REST API v3 | Bearer token (PAT) with `X-GitHub-Api-Version: 2026-03-10` header | Fine-grained PAT recommended (scoped to specific repos) |
| **Google Workspace** | Existing google-workspace MCP server (external) | OAuth 2.0 (client ID/secret from GCP Console) | Already working, no changes |
| **APScheduler** | Background thread, dual event loop pattern | N/A | AsyncIOScheduler with MemoryJobStore |
| **Keyring** | OS-native credential storage (macOS Keychain) | System password | Requires user to unlock Mac (automatic on login) |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| **Streamlit UI ↔ QueryEngine** | Direct function call (same process) | Streamlit caches resources.py objects |
| **QueryEngine ↔ MCP Servers** | stdio JSON-RPC | Event loop bound, use mcp_loop.run_until_complete |
| **AgentScheduler ↔ MCP Client** | asyncio.run_coroutine_threadsafe | Cross-thread, bg_loop → mcp_loop handoff |
| **Settings Page ↔ Keyring** | credential_manager module | Abstracts keyring get/set, validation |
| **config.json ↔ Components** | config.load() / config.save() | Single source of truth for non-secrets |
| **SQLite ↔ MCP Servers** | Direct import from storage.models | Shared in-process (rosie-server), isolated for external servers |

## Technology Stack Additions

| Library | Version | Purpose | Installation |
|---------|---------|---------|--------------|
| **keyring** | Latest (25.x) | OS-native credential storage | `pip install keyring` |
| **jira** (pycontribs) | Latest | Jira Cloud REST API client | `pip install jira` |
| **PyGithub** | 2.9.0+ | GitHub REST API v3 client | `pip install PyGithub` |
| **APScheduler** | 3.11.x | Async job scheduling | `pip install apscheduler` |

**Alternatives Considered:**
- **atlassian-python-api** vs **jira (pycontribs)**: Both viable. pycontribs/jira has better docs and community examples. Chose pycontribs/jira.
- **HashiCorp Vault / AWS Secrets Manager** vs **keyring**: Overkill for single-user desktop app. Keyring leverages OS security for free.

## Recommended Build Order

### Phase Dependency Rationale

Build order optimizes for: (1) early validation of MCP patterns, (2) credential infrastructure before dependent features, (3) incremental testability.

| Phase | Deliverable | Why This Order |
|-------|-------------|----------------|
| **1. Credential Management** | credential_manager.py, keyring integration, expanded config.json schema | Foundation for all integrations. Validate keyring on macOS early. |
| **2. Settings UI Overhaul** | Tabbed settings, integration config forms (Jira, GitHub), test connection buttons | UI for credential entry. Can test credential save/load before MCP servers built. |
| **3. Jira MCP Server** | jira_server.py with 3-5 core tools (sprint issues, assigned issues, search) | First external integration. Validates credential injection pattern. Smaller surface than GitHub. |
| **4. GitHub MCP Server** | github_server.py with PR tracking, repo activity, issue search | Second integration. Reuses patterns from Jira. Validates multi-server config. |
| **5. Agent Scheduler** | scheduler.py, background thread, event loop handoff, notifications table | Most complex (async + threading). Depends on MCP tools existing (daily_summary). Can test with rosie-tools first. |
| **6. Task Page Jira Integration** | Render Jira sprint cards on tasks page, link Jira issues to todos | User-facing feature. Requires Jira MCP server working. |
| **7. Repo Cleanup & Publish** | README, LICENSE, .gitignore, Docker, CI/CD | Final polish. All features complete, ready for GitHub. |

### Critical Path

**Credential Management → Settings UI → Jira Server → Agent Scheduler** is the critical path. GitHub and task page Jira integration can be parallelized after Jira server works.

**Validation Gates:**
- After Phase 1: Keyring can store/retrieve token, config.json loads integrations
- After Phase 2: User can input Jira creds, test connection succeeds, saved to keyring
- After Phase 3: `mcp_client.call_tool("get_sprint_issues", {board_id: 123})` returns Jira data
- After Phase 5: Scheduled job fires at cron time, posts notification to SQLite

## Open Questions for Phase-Specific Research

| Phase | Question | Why Uncertain |
|-------|----------|---------------|
| **Jira Server** | Does Jira Cloud API support OAuth 2.0 for non-admin users in 2026? | Research showed API tokens for Cloud, PATs for Data Center. Need official Jira Cloud docs verification. |
| **GitHub Server** | What's the rate limit for fine-grained PATs vs classic PATs? | Mentioned in search results but not detailed. May affect polling frequency. |
| **Agent Scheduler** | How to handle APScheduler job persistence across app restarts? | MemoryJobStore sufficient for v3.0? Or need SQLAlchemyJobStore from day 1? |
| **Settings UI** | Should "Test Connection" be async (with spinner) or block UI? | UX decision — affects Streamlit rerun patterns. |

## Sources

### MCP Architecture & Best Practices
- [MCP Architecture Overview - Model Context Protocol](https://modelcontextprotocol.io/docs/learn/architecture)
- [MCP Best Practices: Architecture & Implementation Guide](https://modelcontextprotocol.info/docs/best-practices/)
- [MCP Server Best Practices for 2026](https://www.cdata.com/blog/mcp-server-best-practices-2026)
- [MCP Best Practices: 12 Rules for Production Deployment (2026)](https://apigene.ai/blog/mcp-best-practices)
- [Model Context Protocol architecture patterns for multi-agent AI systems](https://developer.ibm.com/articles/mcp-architecture-patterns-ai-systems/)

### Credential Management & Security
- [MCP Server Security: Auth Best Practices 2026](https://medium.com/data-science-collective/why-your-mcp-server-is-a-security-disaster-waiting-to-happen-660577d8077c)
- [Managing Secrets in MCP Servers](https://infisical.com/blog/managing-secrets-mcp-servers)
- [Securely Storing Credentials in Python with Keyring](https://medium.com/@forsytheryan/securely-storing-credentials-in-python-with-keyring-d8972c3bd25f)
- [keyring · PyPI](https://pypi.org/project/keyring/)
- [10 Python Keyring Best Practices](https://climbtheladder.com/10-python-keyring-best-practices/)

### Jira Integration
- [Basic auth for REST APIs - Atlassian](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/)
- [Manage API tokens for your Atlassian account](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/)
- [jira · PyPI (pycontribs/jira)](https://pypi.org/project/jira/)
- [atlassian-python-api · PyPI](https://pypi.org/project/atlassian-python-api/)
- [How to Use Python Jira Library to Retrieve Data](https://community.atlassian.com/forums/Jira-articles/How-to-Use-Python-Jira-Library-to-Retrieve-Data/ba-p/2935853)

### GitHub Integration
- [Authenticating to the REST API - GitHub Docs](https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api)
- [Managing your personal access tokens - GitHub Docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [PyGithub · PyPI](https://pypi.org/project/PyGithub/)
- [PyGithub 2.9.0 documentation](https://pygithub.readthedocs.io/)

### APScheduler & Asyncio
- [apscheduler.schedulers.asyncio — APScheduler 3.11.2 documentation](https://apscheduler.readthedocs.io/en/3.x/modules/schedulers/asyncio.html)
- [Python APScheduler: Exploring the Power of AsyncIOScheduler](https://coderslegacy.com/python-apscheduler-asyncioscheduler/)
- [Job Scheduling in Python with APScheduler - Better Stack](https://betterstack.com/community/guides/scaling-python/apscheduler-scheduled-tasks/)
- [Asynchronous Scheduling with APScheduler](https://ryanhaas.us/post/asynchronous-scheduling-with-apscheduler/)

---
*Architecture research for: v3.0 MCP Integration Architecture*
*Researched: 2026-04-10*
*Confidence: HIGH*
