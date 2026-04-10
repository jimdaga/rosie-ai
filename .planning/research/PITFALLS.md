# Pitfalls Research

**Domain:** MCP-based AI Assistant with External Integrations (Jira Cloud, GitHub, APScheduler)
**Researched:** 2026-04-08
**Confidence:** HIGH

## Critical Pitfalls

### Pitfall 1: Event Loop Binding for MCP Sessions

**What goes wrong:**
MCP client sessions created with `asyncio.new_event_loop()` are bound to that specific event loop instance. If that loop is closed or if code tries to use those sessions from a different loop context, you get "Event loop is closed" or "Event bound to a different event loop" errors. In Streamlit, this manifests as intermittent failures when the app reruns or when multiple users access the app concurrently.

**Why it happens:**
The current implementation in `resources.py` creates a new event loop in `get_mcp_client()` and runs `client.connect(config)` synchronously via `loop.run_until_complete()`. This loop is cached via `@st.cache_resource` and reused. However, Streamlit may close event loops during normal operation, and APScheduler scheduled jobs running in a different async context will try to call MCP tools using the cached loop, causing conflicts.

**How to avoid:**
1. **Never cache the event loop directly** — only cache the MCP client
2. **Use `asyncio.get_running_loop()` in async contexts** rather than the cached loop
3. For Streamlit+APScheduler: Run scheduled jobs in a **dedicated thread with its own event loop**, separate from Streamlit's execution
4. For MCP tool calls: Check if an event loop is running (`asyncio.get_event_loop()` and test if running), if yes use it, if no create a new one for that call

**Warning signs:**
- `RuntimeError: Event loop is closed` when calling MCP tools
- `RuntimeError: This event loop is already running` when using `loop.run_until_complete()`
- `RuntimeError: Event bound to a different event loop` when accessing cached sessions
- MCP tools work on first page load but fail on subsequent reruns

**Phase to address:**
Phase 1 (Settings Page Overhaul) — Before adding more MCP servers, fix the event loop management pattern. Phase 4 (AI Scheduled Agents) will inherit this fix.

---

### Pitfall 2: MCP Server Crash Without Recovery

**What goes wrong:**
When an MCP server process crashes (unhandled exception, timeout, OOM), all tools from that server become unavailable for the rest of the session. Claude receives tool call failures with cryptic error messages, the conversation degrades, and the user must restart the entire app to recover. With multiple servers (Rosie, Google Workspace, Jira, GitHub), a single server crash can make the assistant unusable.

**Why it happens:**
Current `MCPClientManager` connects to servers once at startup and never attempts reconnection. The `AsyncExitStack` closes all sessions when the manager closes, but there's no health check, no auto-reconnect, and no graceful degradation. MCP servers can crash for many reasons: idle timeout (workspace-mcp exits after 15 min), bad API credentials (Jira/GitHub auth failure), rate limiting, network errors, or bugs in the server code.

**How to avoid:**
1. **Implement health checks**: Periodic `session.list_tools()` calls to detect dead servers
2. **Auto-reconnect on tool call failure**: Catch connection errors, attempt to restart the server process, reinitialize the session, and retry the tool call once
3. **Graceful degradation**: If a server can't be restarted, mark it as unhealthy and continue with remaining servers rather than failing the entire query
4. **Logging and alerting**: Log server crashes to stderr with structured logging, include server name, error type, and timestamp for debugging

**Warning signs:**
- `ValueError: Tool 'X' not found in any connected server` despite server being configured
- MCP server process exits visible in OS process monitor
- Tool calls succeed initially but fail after app runs for hours
- Empty tool list from `session.list_tools()` for a previously working server

**Phase to address:**
Phase 2 (Jira Integration) — Implement before adding external API integrations, since third-party APIs are more failure-prone than internal servers.

---

### Pitfall 3: Tool Name Collisions Across MCP Servers

**What goes wrong:**
Multiple MCP servers can expose tools with identical names (e.g., both Jira and GitHub might have `create_issue`). The current `_build_routing_map()` implementation uses a flat dict where the last server to define a tool name wins, silently overriding earlier tools. Claude receives a tool list with duplicates, attempts to call a tool, and it executes on the wrong server, causing confusing errors or data corruption (creating a Jira issue when you meant GitHub, or vice versa).

**Why it happens:**
The routing map is `dict[str, str]` mapping `tool_name -> server_name` without namespacing. When iterating servers and tools, later entries overwrite earlier ones with the same name. MCP spec doesn't enforce unique tool names across servers, and third-party servers (Jira, GitHub, Linear, Notion) often use generic names like `search`, `create`, `update`, `delete`.

**How to avoid:**
1. **Namespace all MCP tools** with server prefix: `{server_name}_{tool_name}` (e.g., `jira_create_issue`, `github_create_issue`)
2. **Detect collisions at startup**: Log a warning or error if multiple servers expose the same tool name
3. **Update Claude tool definitions** to include the namespaced name, so Claude's tool_use blocks reference the fully qualified name
4. **Document conventions**: If building custom MCP servers, prefix tool names with the server name by convention

**Warning signs:**
- Tool calls succeed but perform unexpected actions (wrong service)
- Logs show `server_name` mismatches between expected and actual server
- Tool count from `get_claude_tools()` is less than sum of individual server tool counts
- Duplicate tool names visible in `_server_tools` across servers

**Phase to address:**
Phase 1 (Settings Page Overhaul) — Fix before adding Jira/GitHub, since current rosie-tools + google-workspace likely have no collisions, but Jira+GitHub will.

---

### Pitfall 4: Credentials in MCP Config Committed to Git

**What goes wrong:**
MCP server config (`mcp_servers.json` or hardcoded in `get_default_config()`) contains API credentials (Jira token, GitHub PAT, Google OAuth client secret) in plaintext. When publishing the repo to GitHub, these secrets are exposed in commit history, visible to anyone, and cannot be fully removed without rewriting git history. Attackers can use leaked PATs to access private repos, create/delete issues, or impersonate the user.

**Why it happens:**
Current `config.py` reads credentials from environment variables and writes them to `mcp_servers.json` in the env dict. The config file is in `~/.local-agent/` which is user-specific, so developers test locally and it works fine. But when preparing for publication: (1) sample config files are added to the repo, (2) credentials are left as placeholders like `"JIRA_TOKEN": "your-token-here"`, (3) users copy-paste real credentials and accidentally commit them, or (4) CI/CD systems read from config files rather than secrets managers.

**How to avoid:**
1. **Never write credentials to config files** — use environment variables only
2. **Add `mcp_servers.json` to `.gitignore`** immediately
3. **Provide `mcp_servers.example.json`** in the repo with placeholder values and clear comments: `"JIRA_TOKEN": "${JIRA_TOKEN}"`
4. **Load credentials from env vars at runtime**: Config file has `"env": {"JIRA_TOKEN": "${JIRA_TOKEN}"}`, and Python expands `${VAR}` using `os.path.expandvars()` or a custom loader
5. **Use Streamlit secrets** for the settings page: Store in `~/.streamlit/secrets.toml`, read with `st.secrets`, never write to MCP config
6. **Scan for secrets before commit**: Add pre-commit hook to detect tokens/PATs in committed files

**Warning signs:**
- Config file contains strings like `ghp_`, `jira-token-`, or base64-encoded values
- `.gitignore` missing entries for `*.json` config files
- Environment variables hardcoded as string literals in Python files
- Settings page writes secrets to files rather than env vars or secrets manager

**Phase to address:**
Phase 0 (Repo Cleanup & Publish) — Must fix BEFORE initial publish. Add `.gitignore`, example config, and secrets loading.

---

### Pitfall 5: APScheduler Asyncio Scheduler Conflicts with Streamlit

**What goes wrong:**
When using `AsyncIOScheduler` from APScheduler to run scheduled agents (e.g., daily summary, hourly sync) alongside Streamlit, the scheduler tries to create or attach to an asyncio event loop, but Streamlit already manages its own loop. This causes `RuntimeError: This event loop is already running` when the scheduler starts, or `Event loop is closed` when scheduled jobs execute. Jobs may run on a different event loop than MCP sessions, breaking MCP tool calls.

**Why it happens:**
Streamlit is synchronous by design but uses asyncio internally for some operations. APScheduler's `AsyncIOScheduler` expects to run on an event loop it controls. When both coexist: (1) Streamlit's loop is already running when scheduler calls `loop.run_until_complete()`, (2) scheduler creates a new loop in a background thread, but MCP sessions are bound to the Streamlit-cached loop, (3) `nest_asyncio` may be used as a quick fix but introduces subtle bugs and makes debugging harder.

**How to avoid:**
1. **Use `BackgroundScheduler`** (thread-based) instead of `AsyncIOScheduler` for Streamlit apps
2. **Run scheduled jobs in a separate thread** with its own event loop: `asyncio.new_event_loop()` in the thread, set as the thread's loop via `asyncio.set_event_loop(loop)`
3. **Do NOT use `nest_asyncio`** in production — it masks structural issues and creates debugging nightmares
4. **MCP tool calls from scheduled jobs**: Create a new MCP client instance in the scheduler thread, or use a thread-safe queue to send tool call requests to the Streamlit event loop
5. **Scheduler lifecycle**: Start scheduler in `@st.cache_resource` with a cleanup function to shut it down gracefully

**Warning signs:**
- `RuntimeError: This event loop is already running` when starting scheduler
- Scheduled jobs execute but MCP tool calls fail with event loop errors
- Logs show scheduled jobs running on different thread/loop than main app
- Jobs succeed in CLI but fail in Streamlit UI
- Using `nest_asyncio.apply()` anywhere in the codebase

**Phase to address:**
Phase 4 (AI Scheduled Agents) — Design the scheduler architecture before implementation. Phase 1 (Settings Page) should include scheduler config UI.

---

### Pitfall 6: Jira Cloud Rate Limiting Without Backoff

**What goes wrong:**
Jira Cloud API has rate limits (e.g., 10 requests/second for Cloud REST API). When the assistant makes multiple Jira tool calls in rapid succession (e.g., fetching sprint details, listing issues, updating status), requests return `429 Too Many Requests`, the MCP server crashes or returns errors, Claude hallucinates that the action succeeded, and users experience data loss or inconsistent state (issue not actually updated despite confirmation message).

**Why it happens:**
MCP tools are synchronous request/response. Claude's agentic loop can make 5-10 tool calls per query (validated: `MAX_TOOL_TURNS=5`). If a Jira MCP server makes one API call per tool call, and Claude calls 5 Jira tools in one query, that's 5 API requests in ~2 seconds — under the limit normally, but if multiple users hit the app simultaneously or scheduled agents run concurrently, rate limits are breached. Third-party Jira MCP servers (if used) likely don't implement backoff.

**How to avoid:**
1. **Implement exponential backoff with jitter** in Jira MCP server: Catch 429 responses, wait `2^retry_count * random(0.5, 1.5)` seconds, retry up to 3 times
2. **Rate limit client-side**: Use a token bucket or sliding window to cap Jira tool calls to 8/second (under the 10/sec limit for safety margin)
3. **Batch operations**: If Jira API supports batch endpoints (e.g., bulk issue update), use them instead of individual calls
4. **Tool call coalescing**: If Claude requests the same data twice (e.g., `list_sprint_issues` then `get_issue` for each), cache results in the MCP server for 30 seconds
5. **Monitor rate limit headers**: Jira responses include `X-RateLimit-Remaining`, log when below 20% and warn users

**Warning signs:**
- HTTP 429 errors in MCP server logs
- Jira tool calls succeed individually but fail when Claude makes multiple calls
- `X-RateLimit-Remaining: 0` in response headers
- Scheduled agents fail with Jira errors at predictable times (e.g., every hour on the hour)
- Error messages mention "too many requests" or "rate limit exceeded"

**Phase to address:**
Phase 2 (Jira Integration) — Implement rate limiting in the Jira MCP server from day one, not as a later fix.

---

### Pitfall 7: GitHub PAT Scope Insufficient for Required Operations

**What goes wrong:**
GitHub MCP server attempts to call an API endpoint (e.g., `create_pull_request`, `list_workflow_runs`) but receives `403 Forbidden` because the Personal Access Token lacks the required OAuth scope (e.g., `repo`, `workflow`). The error message is cryptic, Claude interprets it as "permission denied by user" rather than "token needs more scopes", and the user is confused because they provided a token and expect it to work.

**Why it happens:**
GitHub fine-grained PATs require explicit scopes for each operation. Classic PATs have coarse scopes. Users generate a PAT with minimal scopes (e.g., `public_repo` for reading), configure the app, and then request an operation requiring `repo:write` or `admin:org`. The MCP server doesn't validate scopes at startup, only at runtime when the API call fails. Settings page doesn't guide users on which scopes to enable.

**How to avoid:**
1. **Document required scopes** in Settings page UI: "This integration requires the following GitHub PAT scopes: `repo`, `read:org`, `workflow`"
2. **Validate scopes at startup**: GitHub PAT can be introspected via `/user` endpoint which returns scopes in `X-OAuth-Scopes` header. MCP server checks at initialization and logs a warning if required scopes are missing
3. **Graceful degradation**: If PAT lacks `workflow` scope, disable workflow-related tools rather than crashing
4. **User-friendly errors**: When a tool call fails with 403, parse the response to detect scope issues and return a helpful message: "This operation requires the 'repo' scope. Please update your GitHub PAT in Settings."
5. **Settings page scope picker**: UI with checkboxes for common scopes, generates a GitHub PAT creation URL with pre-selected scopes

**Warning signs:**
- HTTP 403 errors from GitHub API despite valid PAT
- Tool calls work for public repos but fail for private repos (indicates `public_repo` scope instead of `repo`)
- Operations like "list repos" succeed but "create issue" fails (indicates read-only scopes)
- Error messages like "Resource not accessible by integration"

**Phase to address:**
Phase 3 (GitHub Integration) — Include scope validation and helpful error messages from the start. Update Phase 1 (Settings Page) design to include scope documentation.

---

### Pitfall 8: Settings Page Writes Config but MCP Sessions Don't Reload

**What goes wrong:**
User updates Jira credentials or GitHub PAT in the Settings page, the new config is written to `mcp_servers.json` or env vars, but the MCP servers are still using the old credentials because sessions were initialized at app startup and cached via `@st.cache_resource`. Tool calls fail with 401 Unauthorized, and the user must manually restart the app (kill process and relaunch) for changes to take effect. This breaks the UX expectation that settings changes apply immediately.

**Why it happens:**
Streamlit's `@st.cache_resource` caches the result of `get_mcp_client()` for the entire app lifetime. MCP sessions are long-lived — they connect once and persist. There's no mechanism to signal "reload config and reconnect servers". Even if config is reloaded, the cached `MCPClientManager` and sessions are stale. Streamlit's cache invalidation is per-function, but MCP sessions span multiple functions (client, loop, query engine).

**How to avoid:**
1. **Add cache invalidation trigger**: When settings are saved, call `st.cache_resource.clear()` to force re-initialization of MCP client on next query
2. **Dynamic server registration**: Allow adding/removing MCP servers at runtime without full app restart — disconnect old session, connect new session, rebuild routing map
3. **Session reload button**: Settings page includes "Apply Changes" button that clears caches and reconnects MCP servers
4. **Separate env var reload**: Use `os.environ.update()` to update env vars in-process, then reconnect affected servers
5. **Per-server reconnect**: Instead of clearing all caches, add `MCPClientManager.reconnect_server(server_name, new_config)` method to reconnect a single server

**Warning signs:**
- Settings changes require app restart to take effect
- MCP tool calls use old credentials after settings update
- Logs show "mcp_connecting" only at app startup, never after settings change
- User reports "I changed my Jira token but it still says unauthorized"

**Phase to address:**
Phase 1 (Settings Page Overhaul) — Design settings persistence with MCP session reload from the start. Phase 2/3 (Jira/GitHub) will rely on this.

---

### Pitfall 9: Streamlit Multiuser Concurrency and Shared MCP Sessions

**What goes wrong:**
Two users access the Streamlit app simultaneously. User A queries "What Jira tickets are assigned to me?" and User B queries "List my GitHub PRs". Both queries use the same cached `MCPClientManager` and event loop. MCP tool calls from both users execute concurrently on the same MCP sessions, which may not be thread-safe. Results get mixed up (User A sees User B's Jira tickets), or one request blocks the other, or the event loop crashes with concurrency errors.

**Why it happens:**
Streamlit's `@st.cache_resource` is global — shared across all user sessions. The cached MCP client is a single instance. `asyncio.Event Loop` is not thread-safe — concurrent `loop.run_until_complete()` calls from different Streamlit sessions (which run in separate threads) cause race conditions. MCP stdio servers are subprocess-based and may not handle concurrent requests well (single stdin/stdout stream).

**How to avoid:**
1. **Session-specific MCP clients**: Store MCP client in `st.session_state` instead of `@st.cache_resource`, so each user gets their own client instance
2. **Async lock per event loop**: Wrap `loop.run_until_complete()` calls with `asyncio.Lock()` to serialize MCP tool calls
3. **Thread-local event loops**: Use `threading.local()` to store event loops per thread, so each Streamlit session thread has its own loop
4. **Stateless MCP servers**: Ensure MCP servers (Rosie, Jira, GitHub) are stateless — they should not cache user-specific data across tool calls
5. **Test multiuser scenarios**: Automated test that simulates 2-3 concurrent users making queries, verifies results are not mixed

**Warning signs:**
- User receives data belonging to a different user (CRITICAL SECURITY ISSUE)
- Query responses mix content from multiple simultaneous requests
- Event loop errors during concurrent usage but not single-user usage
- MCP tool calls succeed when one user is active but fail with two users
- Logs show interleaved tool calls from different users on the same MCP session

**Phase to address:**
Phase 1 (Settings Page Overhaul) — Fix before v3.0 launch. Critical security/correctness issue. Add multiuser test in Phase 5 (Testing).

---

### Pitfall 10: MCP Server Stdout Pollution Breaking JSON-RPC Protocol

**What goes wrong:**
An MCP server (custom or third-party) writes logs, debug output, warnings, or errors to stdout (e.g., `print()`, unconfigured logger, library warnings from transformers/HuggingFace). These messages corrupt the JSON-RPC protocol stream, causing the client to receive malformed JSON, fail to parse responses, and disconnect the server. All tools from that server become unavailable, with cryptic errors like "JSONDecodeError: Expecting value: line 1 column 1".

**Why it happens:**
MCP stdio transport uses stdout for JSON-RPC messages and stderr for logs. Python's default logging and print statements go to stdout. Libraries like `sentence-transformers` (used in Rosie MCP server) emit progress bars and warnings to stdout unless explicitly suppressed. The custom `rosie_server.py` correctly sets `TRANSFORMERS_VERBOSITY=error` and redirects logging to stderr, but third-party MCP servers (Jira, GitHub) may not follow this convention. Even a single `print()` statement during debugging breaks the protocol.

**How to avoid:**
1. **Redirect all logging to stderr** in MCP server `__main__` block: `logging.basicConfig(stream=sys.stderr)`
2. **Suppress library verbosity**: Set env vars `TRANSFORMERS_VERBOSITY=error`, `HF_HUB_DISABLE_PROGRESS_BARS=1`, `PYTHONWARNINGS=ignore`
3. **Audit third-party MCP servers**: Before using a third-party server, review its source code for stdout pollution, or run it in isolation and monitor stdout for non-JSON output
4. **Wrapper script for third-party servers**: If you can't modify the server, wrap it in a shell script that redirects stdout to stderr and creates a clean stdout pipe for JSON-RPC
5. **Client-side validation**: MCPClientManager could validate that responses are valid JSON before attempting to parse, and log raw stdout if parsing fails (helps debugging)

**Warning signs:**
- `JSONDecodeError` when calling MCP tools
- MCP server process runs but `session.list_tools()` returns empty or fails
- Raw stdout visible in terminal when running MCP server manually
- Connection succeeds initially but disconnects after first tool call
- Logs show non-JSON text in MCP protocol messages

**Phase to address:**
Phase 2/3 (Jira/GitHub Integration) — Audit third-party MCP servers before integration. Add stdout validation to MCPClientManager in Phase 1.

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Use `nest_asyncio` to "fix" event loop conflicts | Eliminates RuntimeError quickly, allows rapid prototyping | Masks structural issues, introduces subtle concurrency bugs, makes debugging harder | Only for throwaway prototypes, never for production |
| Store MCP credentials in config JSON files | Simple to implement, works locally | Security risk when publishing, credentials in git history, violates secrets management best practices | Never — always use env vars or secrets managers |
| Ignore rate limiting in Jira/GitHub MCP servers | Faster initial implementation, no backoff logic needed | API bans, data loss, poor UX when limits hit, unpredictable failures | Never — rate limits are enforced by external APIs |
| Global `@st.cache_resource` for MCP client | Single client instance, works fine for one user | Multiuser concurrency bugs, security risks (data leakage), settings changes don't apply | Acceptable for single-user local apps, never for published apps |
| No MCP server health checks or auto-reconnect | Simpler client code, no retry logic | Manual restarts required on server crash, poor reliability, user frustration | Only in early alpha with manual testing, never for v1.0+ |
| Hardcode MCP config in `get_default_config()` | No config file needed, works out of the box | Can't change config without code changes, no per-user customization, can't disable servers | Acceptable for bundled internal servers (rosie-tools), never for user-configured servers (Jira, GitHub) |

## Integration Gotchas

Common mistakes when connecting to external services.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Jira Cloud | Using Jira Server API endpoints for Jira Cloud | Use Jira Cloud REST API v3, not v2 Server API. URL format: `https://<instance>.atlassian.net/rest/api/3/` |
| Jira Cloud | Storing password instead of API token | Generate API token at id.atlassian.com, use basic auth with `(email, api_token)` not `(username, password)` |
| Jira Cloud | Not handling pagination for large issue lists | Jira API returns max 50/100 results per page. Use `startAt` and `maxResults` params to paginate. Check `total` in response. |
| GitHub PAT | Using classic PAT without expiration | Use fine-grained PATs with 90-day expiration and minimum required scopes. Classic PATs are legacy and overprivileged. |
| GitHub API | Not checking rate limit headers before batch operations | GitHub API has 5000 requests/hour for authenticated users. Check `X-RateLimit-Remaining` header and throttle when low. |
| Google Workspace MCP | Assuming workspace-mcp is always available | workspace-mcp is external uvx package. If uvx or network fails, server won't start. Gracefully degrade if it's missing. |
| APScheduler | Starting AsyncIOScheduler in Streamlit main thread | Use BackgroundScheduler (thread-based) for Streamlit. AsyncIOScheduler conflicts with Streamlit's event loop. |
| MCP stdio servers | Using relative paths in `command` or `args` | MCP client needs absolute paths. Use `sys.executable` for Python, `which node` or `npx` full path for Node.js servers. |

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Loading all Jira issues into memory | MCP tool call hangs or times out when user has 1000+ issues | Paginate Jira API calls, return only first 50-100 issues, provide a `search_issues` tool with filters | 500+ issues per user |
| No caching for GitHub repo metadata | Every query re-fetches repo list, burning rate limit | Cache `list_repos` results for 5 minutes, invalidate on settings change | 10+ repos or multiple concurrent users |
| Synchronous MCP tool calls block event loop | App becomes unresponsive during long tool calls (e.g., Jira search with 1000 results) | Use async MCP calls with timeout, show progress indicator in UI | Tool calls >2 seconds |
| Scheduled agents run on same thread as UI | UI freezes during scheduled agent execution (e.g., daily summary) | Run scheduler in background thread, use thread-safe queue for results | Scheduled jobs taking >1 second |
| Unbounded conversation history in QueryEngine | Memory usage grows linearly with chat history, LLM context window overflows | Prune history to last 50 turns (already implemented), limit to last 8K tokens | Conversations >100 turns |
| No connection pooling for Jira/GitHub API | Each tool call opens new HTTP connection, slow and wasteful | Use `requests.Session()` or `httpx.AsyncClient()` with connection pooling in MCP server | 10+ API calls per query |

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Storing Jira API tokens in plaintext config files | Token leakage in git commits, attackers can access all Jira data and modify issues | Use env vars or Streamlit secrets, add config files to .gitignore, use `st.secrets` for UI |
| GitHub PAT with `admin:org` scope when only `repo` is needed | Overprivileged token allows deleting repos, managing org members if leaked | Request minimum scopes in Settings page, document required scopes, validate at runtime |
| No input validation in MCP tools (e.g., Jira issue ID) | SQL injection (if MCP server uses raw SQL), command injection, path traversal | Sanitize all tool inputs, use parameterized queries, validate IDs against regex patterns |
| Multiuser MCP session sharing leaks data between users | User A sees User B's Jira tickets, GitHub PRs, or calendar events | Use per-session MCP clients (st.session_state), never cache user-specific data globally |
| MCP server running with user's full OS permissions | Compromised MCP server can read all user files, access SSH keys, modify system | Run MCP servers in sandboxed environment (Docker, restrictive user), principle of least privilege |
| Exposing Claude system prompt with user credentials | Prompt injection can extract user email, API tokens embedded in system prompt | Never include secrets in system prompt, use MCP tool args for user-specific data |
| Logging MCP tool call arguments with sensitive data | Jira passwords, GitHub PATs, meeting notes in logs visible to admins | Redact sensitive fields in logs (`structlog` processors), use log levels (INFO not DEBUG for prod) |

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Settings changes require app restart | Frustration, unclear whether settings saved, manual kill process | Implement cache invalidation + MCP session reload, show "Changes applied" confirmation |
| Cryptic MCP errors shown to user ("Tool 'X' not found") | Confusion, doesn't know how to fix, abandons feature | User-friendly errors: "Jira integration is not configured. Click Settings to add your Jira credentials." |
| No feedback during long MCP tool calls (e.g., Jira search) | User thinks app is frozen, refreshes page, loses context | Show animated thinking dots (already implemented), add timeout with "This is taking longer than expected..." |
| Scheduled agent notifications lost on page reload | User misses daily summary if not on the page when it runs | Persist notifications in SQLite, show unread count badge, notification history page |
| No indication which MCP servers are connected | User doesn't know if Jira/GitHub integrations are working | Settings page shows server status (✓ Connected, ✗ Failed, ⚠ Degraded) with last health check time |
| Error messages don't explain how to fix the issue | User sees "403 Forbidden" but doesn't know it's a PAT scope issue | Parse error responses, detect common issues (rate limit, auth, scopes), show actionable fix steps |
| No way to test Jira/GitHub config after entering credentials | User enters wrong token, doesn't discover until first query fails | Settings page has "Test Connection" button that calls MCP server health check and shows result |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **Jira Integration:** Tool calls work in testing but no rate limiting implemented — verify exponential backoff for 429 responses
- [ ] **GitHub Integration:** PAT auth works but scope validation missing — verify startup scope check and user-friendly errors for 403s
- [ ] **Settings Page:** Config saves to file but MCP sessions don't reload — verify cache invalidation or session reconnect on settings change
- [ ] **APScheduler:** Scheduled jobs execute but use wrong event loop — verify jobs run in separate thread with own loop, not Streamlit's loop
- [ ] **MCP Sessions:** Connections succeed at startup but no crash recovery — verify auto-reconnect on tool call failure and health checks
- [ ] **Multiuser Support:** App works for one user but MCP client is global — verify per-session MCP clients in `st.session_state` not `@st.cache_resource`
- [ ] **Secrets Management:** Env vars used locally but example config has plaintext placeholders — verify `.gitignore` includes config files, example uses `${VAR}` syntax
- [ ] **Error Handling:** Errors logged but not surfaced to user — verify user sees actionable messages, not "Tool call failed"
- [ ] **MCP Stdout:** rosie-server logs to stderr but third-party servers unchecked — verify Jira/GitHub MCP servers don't pollute stdout

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Credentials leaked in git history | HIGH | 1. Revoke leaked tokens immediately (Jira, GitHub, Google). 2. Generate new tokens. 3. Use `git filter-repo` or BFG to purge secrets from history. 4. Force-push cleaned history. 5. Notify users to re-clone if public. |
| Event loop closed, MCP sessions dead | LOW | 1. User restarts app (app.py). 2. Sessions auto-reconnect on startup. OR: Implement auto-reconnect (see Pitfall 2) for zero-downtime recovery. |
| Tool name collision causing wrong tool execution | MEDIUM | 1. Immediately disconnect affected MCP server: `MCPClientManager.close()` for that server. 2. Apply namespacing fix (see Pitfall 3). 3. Restart app to reinitialize with namespaced tools. |
| Rate limit hit, Jira/GitHub tools failing | LOW | 1. Wait for rate limit window to reset (1 hour for GitHub, 1 minute for Jira). 2. Implement backoff (see Pitfall 6). 3. Cache responses to reduce API calls. |
| Multiuser data leakage detected | CRITICAL | 1. Immediately take app offline (stop Streamlit). 2. Audit logs for affected users/data. 3. Implement per-session MCP clients (see Pitfall 9). 4. Test multiuser isolation before relaunching. 5. Notify affected users if necessary. |
| MCP stdout pollution breaking protocol | MEDIUM | 1. Identify offending server from logs (last server before JSONDecodeError). 2. Disable that server temporarily. 3. Fix stdout pollution (see Pitfall 10). 4. Re-enable server and verify with manual test. |
| APScheduler conflicts with Streamlit loop | MEDIUM | 1. Switch to BackgroundScheduler (thread-based). 2. Stop existing AsyncIOScheduler. 3. Restart app with new scheduler type. 4. Verify scheduled jobs execute without errors. |
| Settings change didn't apply (cached sessions) | LOW | 1. User manually restarts app. 2. For faster fix: add `st.cache_resource.clear()` button in Settings page. 3. Long-term: implement dynamic session reload (see Pitfall 8). |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Event Loop Binding (Pitfall 1) | Phase 1: Settings Page Overhaul | Verify: MCP tools work on first AND second page load. Logs show correct loop reuse. No "Event loop closed" errors. |
| MCP Server Crash Recovery (Pitfall 2) | Phase 2: Jira Integration | Verify: Kill Jira MCP server process mid-query, next tool call auto-reconnects. Health check logs visible. |
| Tool Name Collisions (Pitfall 3) | Phase 1: Settings Page Overhaul | Verify: Add two MCP servers with same tool name, confirm namespaced names in Claude tool list. No silent overwrites. |
| Credentials in Git (Pitfall 4) | Phase 0: Repo Cleanup & Publish | Verify: `.gitignore` includes `mcp_servers.json`. Example config uses `${VAR}` placeholders. No secrets in git history. |
| APScheduler Conflicts (Pitfall 5) | Phase 4: AI Scheduled Agents | Verify: Scheduler runs for 1 hour with queries every 5 minutes. No event loop errors. MCP tools succeed in scheduled jobs. |
| Jira Rate Limiting (Pitfall 6) | Phase 2: Jira Integration | Verify: Simulate 429 response, observe exponential backoff. 10 concurrent Jira queries succeed without rate limit errors. |
| GitHub PAT Scopes (Pitfall 7) | Phase 3: GitHub Integration | Verify: Enter PAT with insufficient scopes, see user-friendly error. Settings page documents required scopes. |
| Settings Reload Issue (Pitfall 8) | Phase 1: Settings Page Overhaul | Verify: Change Jira token in Settings, next query uses new token without app restart. Cache invalidation logs visible. |
| Multiuser Concurrency (Pitfall 9) | Phase 1: Settings Page Overhaul | Verify: Two users query simultaneously, each receives correct user-specific results. No mixed data in logs. |
| MCP Stdout Pollution (Pitfall 10) | Phase 2/3: Jira/GitHub Integration | Verify: Run Jira/GitHub MCP server standalone, check stdout contains only JSON-RPC. Stderr has logs. |

## Sources

### MCP Protocol and Session Lifecycle
- [The 2026 MCP Roadmap | Model Context Protocol Blog](https://blog.modelcontextprotocol.io/posts/2026-mcp-roadmap/)
- [Implementing model context protocol (MCP): Tips, tricks and pitfalls | Nearform](https://nearform.com/digital-community/implementing-model-context-protocol-mcp-tips-tricks-and-pitfalls/)
- [Model Context Protocol (MCP): A Technical Deep Dive](https://dasroot.net/posts/2026/04/model-context-protocol-mcp-technical-deep-dive/)
- [MCP Developer Guide: Build Servers, Connect Tools, Ship Agents (2026)](https://particula.tech/blog/mcp-developer-guide)

### MCP Security and Credential Management
- [MCP Server Security Best Practices to Prevent Risk](https://www.descope.com/blog/post/mcp-server-security-best-practices)
- [Managing Secrets in MCP Servers](https://infisical.com/blog/managing-secrets-mcp-servers)
- [Security Proposal: Adopt Best Practices for Credential Management in MCP Server · Issue #754](https://github.com/modelcontextprotocol/servers/issues/754)
- [MCP Servers in Cursor: Setup, Configuration, and Security (2026 Guide)](https://www.truefoundry.com/blog/mcp-servers-in-cursor-setup-configuration-and-security-guide)
- [Understanding Authorization in MCP - Model Context Protocol](https://modelcontextprotocol.io/docs/tutorials/security/authorization)

### MCP Server Crash Recovery and Session Management
- [MCP servers should auto-reconnect when disconnected mid-session · Issue #36308](https://github.com/anthropics/claude-code/issues/36308)
- [GitHub - duke-of-beans/CONTINUITY: Session state persistence for AI systems](https://github.com/duke-of-beans/CONTINUITY)
- [MCP Server Session Lost in Multi-Worker Environment · Issue #520](https://github.com/modelcontextprotocol/python-sdk/issues/520)
- [Auto-load and auto-restart MCP servers without manual restart · Issue #34696](https://github.com/anthropics/claude-code/issues/34696)

### MCP Tool Name Collisions
- [MCP Tools Name Collision Causing Cross-Service Tool Call Failures - Cursor Forum](https://forum.cursor.com/t/mcp-tools-name-collision-causing-cross-service-tool-call-failures/70946)
- [Tool Name Collisions | The Vulnerable MCP Project](https://vulnerablemcp.info/vuln/tool-name-collisions.html)
- [Duplicate tool names across MCP servers cause errors · Issue #464](https://github.com/openai/openai-agents-python/issues/464)
- [Fixing MCP Tool Name Collisions When Using Multiple MCP Servers](https://www.letsdodevops.com/p/fixing-mcp-tool-name-collisions-when)

### Jira Cloud API Best Practices
- [Basic auth for REST APIs - Jira Cloud](https://developer.atlassian.com/cloud/jira/platform/basic-auth-for-rest-apis/)
- [User API Token Best Practices - Atlassian Community](https://community.atlassian.com/forums/Jira-questions/User-API-Token-Best-Practices/qaq-p/3095043)
- [Manage API tokens for your Atlassian account | Atlassian Support](https://support.atlassian.com/atlassian-account/docs/manage-api-tokens-for-your-atlassian-account/)
- [Jira API login using python jira - Medium](https://medium.com/@haroldfinch01/jira-api-login-using-python-jira-153e681d2472)

### GitHub PAT Security
- [Managing your personal access tokens - GitHub Docs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens)
- [The Complete Guide to GitHub Personal Access Tokens (PATs) | Git-Zen](https://git-zen.com/personal-access-token-guide.html)
- [Unpacking GitHub Personal Access Tokens: A Guide for Developer Productivity and Secure Integrations](https://dev.to/devactivity/unpacking-github-personal-access-tokens-a-guide-for-developer-productivity-and-secure-integrations-2p0e)

### APScheduler and Streamlit Asyncio Conflicts
- [Issues with asyncio and Streamlit: Event bound to a different event loop](https://discuss.streamlit.io/t/issues-with-asyncio-and-streamlit-event-bound-to-a-different-event-loop/66976)
- [Got that asyncio feeling? How to run async code in Streamlit](https://discuss.streamlit.io/t/got-that-asyncio-feeling-how-to-run-async-code-in-streamlit/89314)
- [Native asyncio support · Issue #8488 · streamlit/streamlit](https://github.com/streamlit/streamlit/issues/8488)
- [RuntimeError: There is no current event loop in thread error with Streamlit and Asyncio · Issue #744](https://github.com/streamlit/streamlit/issues/744)

### Streamlit Caching and Asyncio
- [Caching asyncio functions - Streamlit Forum](https://discuss.streamlit.io/t/caching-asyncio-functions/10182)
- [st.cache_resource - Streamlit Docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_resource)
- [st.cache_resource and st.cache_data should support async functions · Issue #8308](https://github.com/streamlit/streamlit/issues/8308)

---
*Pitfalls research for: MCP-based AI Assistant v3.0 (Jira, GitHub, APScheduler integrations)*
*Researched: 2026-04-08*
*Confidence: HIGH (MCP-specific pitfalls verified with official documentation and community reports, API-specific pitfalls verified with official docs)*
