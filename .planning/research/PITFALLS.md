# Pitfalls Research

**Domain:** Adding tile-based UI, calendar integration, and agentic features to existing Streamlit + SQLite RAG chatbot
**Researched:** 2026-04-03
**Confidence:** HIGH

## Critical Pitfalls

### Pitfall 1: Widget State Loss Between Multi-Page Navigation

**What goes wrong:**
When users navigate between Streamlit pages (e.g., from chat to tasks page and back), widget values and form inputs are lost. Session state is overridden when you leave a page and return, causing users to lose their work-in-progress.

**Why it happens:**
Streamlit deletes data for any widgets that were not rendered at the end of an app run. Widget-bound state (using a `key` parameter) is tied to the widget's presence on the page. When you navigate away, the widget disappears, and Streamlit clears its state.

**How to avoid:**
Use separate storage keys in `st.session_state` to save values independently from widgets. Use a temporary key pattern with underscore prefix (like `_my_key`) for the widget itself, then copy the value to a persistent key without the underscore. For critical widgets that must persist across pages, consider placing them in the entrypoint file which executes on every rerun.

**Warning signs:**
- Users complain about losing typed text when switching pages
- Task notes disappear when navigating to chat and back
- Form fields reset unexpectedly
- Inconsistent state between what's displayed and what's stored

**Phase to address:**
Phase 1 (Tile UI Redesign) - Establish session state management patterns before building multi-page features.

---

### Pitfall 2: Streamlit Rerun Performance Degradation with Large Session State

**What goes wrong:**
As session state grows (chat history, task lists, calendar events), every Streamlit rerun becomes slower. The entire script re-executes on every interaction, and large session state objects (especially if they contain 10-15 GB of data or extensive message histories) cause noticeable lag and slowdown.

**Why it happens:**
Streamlit's reactive model re-executes the entire script on every user interaction. Large objects in session state are held in memory and processed on each rerun. Without caching, expensive operations (like database queries or LLM calls) are repeated unnecessarily.

**How to avoid:**
1. Use `@st.cache_data` and `@st.cache_resource` aggressively for expensive operations
2. Limit the size of session state - paginate chat history, don't store entire datasets
3. Store large objects in SQLite/ChromaDB, not session state - only cache lightweight references
4. Implement lazy loading - fetch data only when needed, not on every rerun
5. Consider using callbacks instead of manual `st.rerun()` calls for better performance
6. Use containers as an alternative to excessive reruns

**Warning signs:**
- Noticeable delay when clicking buttons or switching pages
- UI feels sluggish or unresponsive
- Browser tab consumes excessive memory
- Streamlit shows "Running..." status for several seconds on simple interactions

**Phase to address:**
Phase 1 (Tile UI Redesign) and Phase 2 (Task Management) - Implement caching and lazy loading patterns early to prevent accumulation of performance debt.

---

### Pitfall 3: Memory Leak from Unclosed Streamlit Sessions

**What goes wrong:**
Session state persists in memory even after users close their browser tabs, causing memory usage to increase over time until the application becomes unstable or crashes.

**Why it happens:**
Streamlit (as of September 2025) has a confirmed bug where session state is never cleaned up after tabs are closed. Each user session allocates memory that is never released, leading to unbounded memory growth.

**How to avoid:**
1. Restart the Streamlit server periodically (daily cron job)
2. Monitor memory usage and set up alerts
3. Implement session timeout mechanisms at the application level
4. Keep session state as small as possible (minimize what's stored)
5. Consider running Streamlit in a containerized environment with memory limits
6. Follow the bug tracker for official fixes: GitHub issue #12506

**Warning signs:**
- Streamlit process memory usage grows continuously
- Out of memory errors after days of uptime
- Performance degrades over time, improving after restart
- `top` or `htop` shows Streamlit process consuming multiple GB of RAM

**Phase to address:**
Phase 0 (Infrastructure Setup) - Implement monitoring and automatic restarts before launch.

---

### Pitfall 4: Claude API Cost Explosion from Runaway Agentic Loops

**What goes wrong:**
Agentic tool use creates infinite loops or excessively long execution chains, consuming 10x to 100x more tokens than typical chat. A single uncapped agentic task can burn through daily budgets in minutes. Users have reported burning through entire 5-hour session limits in under 90 minutes since March 2026.

**Why it happens:**
Agentic loops read files, generate edits, execute commands, and re-read files to verify results. Each turn accumulates more context, making subsequent turns heavier. Without explicit stopping conditions or turn limits, the agent continues indefinitely. Long single-thread sessions are the most expensive way to work with Claude.

**How to avoid:**
1. Configure hard limits in agent settings: maximum turns per session, maximum tokens per request, timeout duration
2. Implement observer loop prevention with multi-layer guards (5-layer guard recommended)
3. Add hooks that can short-circuit the loop by rejecting tool calls before execution
4. Set budget caps in `~/.claude/settings.json` to prevent runaway loops - any cap beats having none
5. For CI/CD pipelines, this is non-negotiable - never run uncapped headless agents triggered on every commit
6. Implement memory throttling and tail sampling to prevent context explosion
7. Monitor token usage in real-time and alert when thresholds are exceeded

**Warning signs:**
- Claude API costs spike unexpectedly
- Single conversations consume thousands of API calls
- Agent appears to repeat similar actions multiple times
- Execution time far exceeds expectations
- Rate limit errors (429) or quota exhaustion

**Phase to address:**
Phase 3 (Agentic Behavior) - Implement cost controls and loop prevention BEFORE enabling autonomous actions.

---

### Pitfall 5: Google Calendar API Sync Token Invalidation Without Fallback

**What goes wrong:**
Your incremental sync breaks with a 410 error ("Sync token is no longer valid"), but the application doesn't handle it, causing calendar integration to stop working silently. Users don't see calendar data and aren't notified of the failure.

**Why it happens:**
Sync tokens can be invalidated by the server for various reasons: token expiration, ACL changes, or internal Google changes. This is a normal part of the API lifecycle. The API returns a 410 ("Gone") status code when this happens, indicating a full sync is required.

**How to avoid:**
1. Implement explicit 410 error handling: catch the error, wipe local sync state, and perform a full re-sync
2. Store the sync token persistently in SQLite, not just in memory
3. Implement a periodic full sync (e.g., once per week) as a safety mechanism, independent of incremental sync
4. Log sync token invalidation events for monitoring
5. Show user-visible status when re-syncing ("Re-syncing calendar...")
6. Test token invalidation scenarios: delete and regenerate sync tokens manually

**Warning signs:**
- Calendar events stop appearing in the UI
- No new events show up even though they exist in Google Calendar
- Logs show 410 errors
- Last successful sync timestamp is old (hours or days)
- Sync token is present but sync isn't working

**Phase to address:**
Phase 4 (Calendar Integration) - Build sync token management and error handling from the start, not as an afterthought.

---

### Pitfall 6: Google OAuth Refresh Token Expiration Without Re-authentication Flow

**What goes wrong:**
After adding calendar scope to an existing app that only had Gmail/Docs access, the refresh token expires or is revoked, but the app doesn't prompt users to re-authenticate. Calendar features silently fail while other features continue working.

**Why it happens:**
Refresh tokens expire if unused for 6 months, or when users change their password (for Gmail scopes). Adding new OAuth scopes to an existing token doesn't automatically grant those scopes - users must re-authenticate. There's also a limit of 50 refresh tokens per user per client; creating a new token invalidates the oldest without warning. If your OAuth consent screen is in "Testing" status, refresh tokens expire in 7 days.

**How to avoid:**
1. Detect expired/invalid refresh tokens: catch OAuth errors (401, invalid_grant) and trigger re-authentication
2. When adding new scopes, implement incremental authorization: request the new scope when needed, not upfront
3. Upgrade OAuth consent screen from "Testing" to "Production" status to prevent 7-day expiration
4. Implement a graceful re-authentication flow: detect the error, explain to the user, redirect to OAuth consent
5. Store and monitor refresh token age - proactively warn users before expiration
6. Test scope addition scenarios: add calendar scope to existing app and verify it triggers re-auth

**Warning signs:**
- Calendar features don't work but Gmail/Docs ingestion continues
- OAuth errors in logs: "Token has been expired or revoked"
- User sees no prompt to authorize calendar access
- Different features have different authentication states
- Testing environment works but production fails (due to Testing vs Production consent screen status)

**Phase to address:**
Phase 4 (Calendar Integration) - Implement incremental authorization and refresh token monitoring before launching calendar features.

---

### Pitfall 7: SQLite Write Conflicts from Concurrent Calendar and Email Ingestion

**What goes wrong:**
Background processes for email ingestion and calendar sync both try to write to SQLite simultaneously, causing "database is locked" errors. One or both processes fail silently, leading to missing data.

**Why it happens:**
SQLite only supports one writer at a time per database file. Without WAL (Write-Ahead Logging) mode, readers block writers and vice versa. With WAL mode, you get concurrent reads but still only one concurrent writer. If calendar sync and email ingestion both write at the same instant, one will fail with SQLITE_BUSY.

**How to avoid:**
1. Enable WAL mode immediately: `PRAGMA journal_mode=WAL` - this allows concurrent reads during writes
2. Implement retry logic with exponential backoff for write operations
3. Use connection pooling with appropriate timeout settings
4. Batch writes where possible to reduce lock contention
5. Consider using a task queue (like Python's `queue.Queue`) to serialize writes
6. Set `busy_timeout` to a reasonable value (e.g., 5000ms) to allow automatic retry
7. Monitor for SQLITE_BUSY errors and alert if frequency is high

**Warning signs:**
- "Database is locked" errors in logs
- Sporadic missing emails or calendar events
- Higher failure rate when both ingestion processes run simultaneously
- SQLITE_BUSY errors correlate with concurrent operations
- Data appears in Google but not in local database

**Phase to address:**
Phase 0 (Infrastructure Setup) - Enable WAL mode and implement retry logic before adding calendar sync.

---

### Pitfall 8: ChromaDB Performance Degradation Under Concurrent Queries

**What goes wrong:**
When multiple users query the RAG system simultaneously (or when background ingestion runs during user queries), ChromaDB response times spike and become inconsistent. The tile-based UI feels slow and unresponsive when multiple tiles load data concurrently.

**Why it happens:**
ChromaDB's underlying SQLite database has single-writer limitations, and concurrent queries can exhaust temporary disk space. When concurrency increases (many tiles loading simultaneously), performance drops sharply due to SQLite's file-level locking.

**How to avoid:**
1. Ensure WAL mode is enabled for ChromaDB's SQLite backend
2. Limit concurrent tile data fetches - load tiles sequentially or in small batches, not all at once
3. Cache ChromaDB query results aggressively using `@st.cache_data`
4. Implement query timeout limits to prevent long-running queries from blocking others
5. Consider pre-computing common queries during ingestion rather than at query time
6. Monitor disk space usage, especially temporary storage during queries
7. For production with heavy concurrency, consider migrating to ChromaDB with an external database backend

**Warning signs:**
- Tile loading times vary wildly (sometimes fast, sometimes slow)
- Performance degrades when multiple users access the app
- Temporary disk space fills up during queries
- ChromaDB query latency spikes during background ingestion
- Users see stale data because queries timeout

**Phase to address:**
Phase 1 (Tile UI Redesign) - Implement query caching and concurrent request limiting before building multi-tile dashboard.

---

### Pitfall 9: Streamlit Tile Layout Breaks on Mobile/Responsive Breakpoints

**What goes wrong:**
The carefully designed tile-based dashboard looks great on desktop but breaks on mobile or different screen sizes. Tiles stack vertically in an unusable way, CSS-customized layouts misalign, or tiles overlap.

**Why it happens:**
Streamlit columns automatically stack vertically on mobile, which breaks grid-based layouts. There's no native control over mobile breakpoints for columns. Custom CSS that works on desktop can cause layouts to break on different screen sizes because Streamlit's responsive behavior is opinionated and hard to override.

**How to avoid:**
1. Test on multiple screen sizes early and often (don't wait until the end)
2. Accept Streamlit's vertical stacking on mobile - design tiles to work well in vertical layout
3. Use percentage-based column widths (`st.columns([3, 1])` ratios) rather than fixed widths
4. Avoid deep nesting of columns (max 1 level) - Streamlit recommends not nesting more than once
5. Use `layout="wide"` and column ratios to control desktop layout without breaking mobile
6. If custom CSS is necessary, test breakpoints explicitly and use media queries
7. Consider progressive enhancement: basic tiles for mobile, enhanced layout for desktop
8. Avoid relying on third-party components like `streamlit-elements` unless mobile support is verified

**Warning signs:**
- Desktop looks good but mobile is unusable
- Tiles overlap or misalign on window resize
- Custom CSS works on your laptop but breaks on different screen sizes
- Column ratios change unexpectedly at certain breakpoints
- Users on smaller screens can't access all features

**Phase to address:**
Phase 1 (Tile UI Redesign) - Design mobile-first or test mobile early, don't retrofit responsive design later.

---

### Pitfall 10: Hallucinated Tool Calls from Claude Without API Verification

**What goes wrong:**
When implementing agentic features, Claude invents tool calls or API methods that don't exist in your codebase, causing runtime errors. The agent confidently calls `get_all_tasks(filter="incomplete")` when your actual function is `list_tasks(status="pending")`.

**Why it happens:**
Claude operates on training data patterns rather than real-time documentation. When asked to implement a feature, it generates what a typical function might look like based on millions of codebases, not your actual API. Without explicit API signatures provided in the prompt, Claude fills in the gaps with plausible-sounding but incorrect code.

**How to avoid:**
1. Provide explicit API signatures in the system prompt before requesting tool use
2. Explicitly state: "Only use these exact methods, do not invent or assume any other methods exist"
3. Implement strict tool validation: verify tool calls against a schema before execution
4. Use Claude's structured output features to enforce tool call schemas
5. Allow Claude to say "I don't know" or "this tool doesn't exist" rather than hallucinating
6. Ask Claude to cite which tools it's using and why before executing
7. Implement a dry-run mode: show what the agent would do before doing it
8. Use Context7 or similar tools to provide real-time documentation if available

**Warning signs:**
- Runtime errors: `AttributeError: 'module' object has no attribute 'function_name'`
- Tool calls with parameters that don't match your function signatures
- Agent claims to have completed actions that didn't actually execute
- Inconsistent tool call patterns (works sometimes, fails other times with same request)
- Logs show attempts to call non-existent endpoints or methods

**Phase to address:**
Phase 3 (Agentic Behavior) - Define strict tool schemas and validation before enabling autonomous actions.

---

### Pitfall 11: Google Calendar API Rate Limit Exceeded Without Exponential Backoff

**What goes wrong:**
Calendar sync hits Google's per-minute quota limits (especially when syncing recurring events or large calendars), receives 403/429 errors, and fails completely instead of retrying gracefully. Users see incomplete calendar data or sync failures.

**Why it happens:**
Google Calendar API has shifted to per-minute rate limiting (as of May 2021). Recurring events can generate many API calls when expanded. Pagination of large calendars requires multiple requests. Without exponential backoff, failed requests are not retried, and the sync process gives up.

**How to avoid:**
1. Implement exponential backoff for all Calendar API calls - this is required for proper rate limiting handling
2. Handle both 403 and 429 error codes as rate limit signals
3. Batch operations where possible to reduce total API calls
4. Use incremental sync (`syncToken`) instead of full sync to minimize API calls
5. For recurring events, fetch unexpanded events and expand locally if possible
6. Monitor API quota usage in Google Cloud Console to understand patterns
7. Implement request throttling client-side to stay under limits proactively
8. Set reasonable pagination limits (don't fetch 1000 events at once)

**Warning signs:**
- 403 or 429 errors in logs with "Calendar limits exceeded" or "Rate limit exceeded"
- Incomplete calendar data (some events missing)
- Sync succeeds for small calendars but fails for large ones
- Sync works when run manually but fails during automated runs (concurrent usage)
- Google Cloud Console shows quota violations

**Phase to address:**
Phase 4 (Calendar Integration) - Implement rate limiting handling from day one, not after hitting limits in production.

---

### Pitfall 12: SQLite WAL Checkpoint Starvation from Long-Running Read Queries

**What goes wrong:**
The SQLite WAL (Write-Ahead Log) file grows without bound, consuming disk space and degrading read performance. Database operations become slower over time, and eventually the disk fills up.

**Why it happens:**
If there's always at least one active read transaction, checkpoints cannot complete, and the WAL file grows indefinitely. The most common cause is long-running read transactions - when a prepared SELECT statement remains open without being reset or finalized. Streamlit's caching can inadvertently hold connections open across reruns.

**How to avoid:**
1. Always close database connections and cursors explicitly
2. Use context managers (`with` statements) for database operations to ensure cleanup
3. Avoid holding cursors open across Streamlit reruns
4. Set `PRAGMA wal_autocheckpoint` to a reasonable threshold (default is 1000 pages)
5. Implement manual checkpointing on a schedule (e.g., hourly)
6. Monitor WAL file size and alert if it exceeds thresholds
7. Use connection pooling with maximum connection lifetime limits
8. Test with realistic concurrency patterns to detect checkpoint starvation

**Warning signs:**
- `-wal` file size grows continuously
- Read performance degrades over time
- Disk space consumed by SQLite files increases unexpectedly
- Checkpoints visible in logs but not completing
- Database operations slow down as uptime increases

**Phase to address:**
Phase 0 (Infrastructure Setup) - Configure WAL properly and implement monitoring before adding concurrent operations.

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Storing entire chat history in session state | Quick to implement, no DB queries | Memory bloat, slow reruns, memory leak exacerbation | MVP only - migrate to DB storage by Phase 2 |
| Using st.rerun() instead of callbacks | Simpler logic flow | Performance degradation, harder to debug | Never for production - refactor to callbacks |
| Skipping sync token persistence | Faster initial implementation | Full re-sync on every restart, API quota waste | Testing only - implement persistence before launch |
| Polling Calendar API instead of incremental sync | Simpler code, no token management | Excessive API usage, rate limiting, slower sync | Never - incremental sync is required for production |
| Single database connection shared across features | Avoids connection overhead | Write conflicts, deadlocks, hard to debug concurrency issues | Never - use connection pooling from the start |
| Hardcoding OAuth scopes as "all Calendar access" | Works for everything | Fails verification, privacy concerns, users hesitate to authorize | Testing only - use minimal scopes in production |
| Disabling WAL mode for "simplicity" | Easier to understand | Concurrency failures, poor performance | Never - enable WAL mode from day one |
| Storing calendar events in session state only | No database schema needed | Lost on session restart, no historical queries possible | MVP prototype only - persist to DB by Phase 4 |
| Using st.columns() without planning mobile layout | Faster desktop development | Broken mobile experience, hard to retrofit | Never - design mobile-first or test mobile early |
| No rate limiting on agentic tool calls | Simpler agent code | Cost explosion, runaway loops, production disasters | Never - implement limits before enabling autonomy |

## Integration Gotchas

Common mistakes when connecting to external services.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| Google Calendar API | Assuming sync tokens never expire | Implement 410 error handling with automatic full re-sync fallback |
| Google Calendar API | Fetching recurring events without pagination | Use pagination, handle `nextPageToken`, implement rate limit backoff |
| Google OAuth | Adding new scopes without re-authentication | Implement incremental authorization flow and detect scope mismatches |
| Google OAuth | Testing-status consent screen in production | Upgrade to Production status to avoid 7-day token expiration |
| Claude API (tool_use) | Letting Claude invent tool signatures | Provide explicit schemas in system prompt, validate before execution |
| Claude API (tool_use) | No turn limits or timeout on agentic loops | Configure hard limits, implement circuit breakers, monitor token usage |
| Claude via Vertex AI | Assuming same rate limits as direct API | Check Vertex AI specific quotas, which may differ from Anthropic's direct API |
| ChromaDB | Assuming unlimited concurrent queries | Enable WAL mode, implement query caching, limit concurrent requests |
| SQLite (general) | Opening connections without closing them | Use context managers, set connection timeouts, implement pooling |
| Streamlit session state | Treating it like a persistent database | Store only lightweight references, persist data to SQLite/ChromaDB |
| Streamlit multi-page | Assuming widget state persists across navigation | Use separate storage keys, decouple widget keys from data keys |

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Loading entire chat history on every page load | Slow page loads, high memory usage | Paginate history (last 50 messages), lazy load older messages | >500 messages in history |
| Running ChromaDB queries on every tile render without caching | Slow dashboard load, inconsistent tile timing | Use `@st.cache_data` with TTL, pre-compute common queries | >3 concurrent users or >10k documents |
| Syncing full calendar every time instead of incremental | API quota exhaustion, slow sync times | Use `syncToken` for incremental sync, full sync only on 410 error | >100 calendar events |
| Storing embeddings in session state | Memory leak amplification, MB per session | Store in ChromaDB only, cache query results not raw embeddings | Any production use |
| No connection pooling for SQLite | Write conflicts, SQLITE_BUSY errors | Implement connection pool with timeouts and retry logic | >2 concurrent write processes |
| Uncontrolled agentic loop depth | Token explosion, API cost spike, timeout | Hard limit of 10-20 turns, timeout at 2-5 minutes | First autonomous task |
| Rendering all tiles simultaneously | Slow initial load, API burst | Lazy load tiles, progressive rendering, stagger data fetches | >4 tiles on dashboard |
| No WAL checkpoint management | Disk space exhaustion, read degradation | Auto-checkpoint at 1000 pages, manual checkpoint hourly | >1 week uptime with write-heavy workload |

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Storing OAuth refresh tokens in session state only | Tokens lost on restart, exposed in logs/dumps | Persist tokens encrypted in SQLite, use OS keychain for encryption key |
| Granting excessive Calendar API scopes | Users hesitate to authorize, verification delays | Use minimal scopes (.events.readonly if read-only), incremental authorization |
| No validation of Claude tool call parameters | SQL injection via agent-generated queries | Validate all parameters against schema, use parameterized queries, whitelist allowed values |
| Storing user email content unencrypted | Data exposure if disk is compromised | Encrypt sensitive fields at rest, consider full disk encryption |
| Sharing SQLite database file via network mount | Corruption risk, security exposure | Keep database local only, use API layer for remote access if needed |
| No rate limiting on user-initiated agent tasks | Cost attack vector (malicious user triggers expensive loops) | Per-user rate limits, budget caps, audit logging of agent invocations |
| Logging full OAuth tokens or API keys | Credential exposure in log files | Redact tokens in logs, use structured logging with secret filtering |
| No authentication on Streamlit app | Anyone with URL can access user's email/calendar data | Implement authentication (Streamlit's built-in auth or OAuth), not just obscurity |

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| No loading indicators during slow operations | User doesn't know if app is working or frozen | Use `st.spinner()`, progress bars, or skeleton loaders for all >1s operations |
| Sync failures that fail silently | Users see stale data without knowing why | Show sync status prominently, toast notifications for failures, retry UI |
| Lost form data when switching pages | Frustration, wasted effort | Persist form data to session state with separate keys, warn before navigation |
| Tiles that load at different speeds without indication | Dashboard feels broken or incomplete | Show loading state per tile, progressive loading with placeholder content |
| Error messages that don't explain how to fix | User stuck when OAuth expires or sync fails | Actionable errors: "Calendar sync failed - click here to re-authorize" with button |
| No indication when agent is running autonomously | User doesn't know if their request is being processed | Real-time status updates, show which tools are being executed, progress indication |
| Calendar events without context of source data | User can't trust or verify information | Link calendar events to source emails/docs, show RAG sources |
| No way to interrupt runaway agent tasks | User watches as costs pile up | Prominent "Stop" button, show token usage in real-time, confirm expensive operations |
| Chat history that scrolls unexpectedly when new tiles load | Disorienting, breaks user's focus | Lock scroll position when user is reading, scroll to bottom only on new message |
| Mobile-broken layouts without graceful degradation | Mobile users can't use the app | Detect mobile, show simplified UI or mobile-specific message |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **Calendar Sync:** Often missing 410 error handling - verify token invalidation scenario is tested and recovers automatically
- [ ] **OAuth Integration:** Often missing incremental authorization flow - verify adding new scopes triggers re-auth, not silent failure
- [ ] **Agentic Tool Use:** Often missing turn limits and cost caps - verify agent stops after N turns and enforces budget limits
- [ ] **Multi-Page Navigation:** Often missing widget state persistence - verify form data survives navigation across all page combinations
- [ ] **SQLite Database:** Often missing WAL mode enablement - verify `PRAGMA journal_mode` returns 'wal', not 'delete'
- [ ] **ChromaDB Queries:** Often missing caching - verify query results are cached with appropriate TTL, not re-computed every render
- [ ] **Tile Dashboard:** Often missing mobile testing - verify layout works on 320px, 768px, and 1024px+ widths
- [ ] **Background Sync:** Often missing write conflict handling - verify email and calendar sync can run concurrently without SQLITE_BUSY errors
- [ ] **Session State:** Often missing size monitoring - verify session state stays under reasonable size (measure MB), doesn't grow unbounded
- [ ] **Error Handling:** Often missing user-actionable errors - verify OAuth/sync failures show how to fix, not just technical error messages
- [ ] **Rate Limiting:** Often missing exponential backoff - verify Calendar API 429 errors trigger retry with increasing delays
- [ ] **Memory Leaks:** Often missing session cleanup - verify memory usage after 10+ browser tab open/close cycles

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| Widget state lost across pages | LOW | Implement separate session state keys for critical widgets, migrate data preservation pattern |
| Session state bloat causing slowness | MEDIUM | Add pagination to chat history, move large objects to database, implement session state size monitoring |
| Memory leak from unclosed sessions | LOW | Restart Streamlit server, implement automatic daily restart, add memory monitoring |
| Runaway agent loop cost explosion | HIGH | Immediately cancel API session, implement turn limits and timeout, review and refund costs |
| Sync token invalidation (410 error) | LOW | Wipe sync token, trigger full re-sync automatically, no user action needed if implemented correctly |
| OAuth refresh token expiration | MEDIUM | Detect and trigger re-authentication flow, explain to user what happened and why |
| SQLite write conflicts (SQLITE_BUSY) | LOW | Enable WAL mode if not already, add retry logic with backoff, investigate concurrent write patterns |
| ChromaDB performance degradation | MEDIUM | Enable WAL mode, reduce concurrent queries, add caching, consider query optimization or external DB |
| Mobile layout broken | HIGH | Requires UI redesign - test mobile early to avoid this recovery scenario |
| Hallucinated tool calls | MEDIUM | Add tool call validation, update system prompt with explicit schemas, implement dry-run mode |
| Calendar API rate limiting | LOW | Implement exponential backoff, reduce sync frequency temporarily, use incremental sync |
| WAL file unbounded growth | LOW | Manually checkpoint, close long-running connections, implement automatic checkpointing |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| Widget state loss | Phase 1: Tile UI Redesign | Navigate between all page pairs, verify form data persists |
| Rerun performance degradation | Phase 1: Tile UI Redesign | Load dashboard with 100+ chat messages, measure render time <2s |
| Memory leak from unclosed sessions | Phase 0: Infrastructure Setup | Monitor memory over 24h with 20+ session cycles, verify no unbounded growth |
| Agent cost explosion | Phase 3: Agentic Behavior | Trigger intentional infinite loop scenario, verify stops at configured limit |
| Sync token invalidation | Phase 4: Calendar Integration | Manually invalidate token, verify automatic full re-sync without user action |
| OAuth token expiration | Phase 4: Calendar Integration | Expire token manually, verify re-auth flow triggers with clear messaging |
| SQLite write conflicts | Phase 0: Infrastructure Setup | Run concurrent email + calendar sync, verify no SQLITE_BUSY errors |
| ChromaDB concurrency issues | Phase 1: Tile UI Redesign | Load 4+ tiles concurrently, verify consistent <1s query times |
| Mobile layout breakage | Phase 1: Tile UI Redesign | Test on 320px, 768px, 1024px+ viewports throughout development |
| Hallucinated tool calls | Phase 3: Agentic Behavior | Request agent to use non-existent tool, verify validation rejects it |
| Calendar rate limiting | Phase 4: Calendar Integration | Sync large calendar (500+ events), verify exponential backoff on 429 |
| WAL checkpoint starvation | Phase 0: Infrastructure Setup | Run write-heavy workload for 48h, verify WAL file stays <50MB |

## Sources

### Official Documentation
- [Streamlit Session State](https://docs.streamlit.io/develop/concepts/architecture/session-state)
- [Streamlit Multi-Page Apps Widgets](https://docs.streamlit.io/develop/concepts/multipage-apps/widgets)
- [Google Calendar API Sync](https://developers.google.com/workspace/calendar/api/guides/sync)
- [Google Calendar API Error Handling](https://developers.google.com/workspace/calendar/api/guides/errors)
- [Google OAuth 2.0](https://developers.google.com/identity/protocols/oauth2)
- [Claude API Rate Limits](https://platform.claude.com/docs/en/api/rate-limits)
- [SQLite WAL Mode](https://www.sqlite.org/wal.html)
- [ChromaDB Troubleshooting](https://docs.trychroma.com/troubleshooting)

### Community Discussions & Known Issues
- [Streamlit Session State Multi-Page Preservation](https://discuss.streamlit.io/t/preserving-page-state-in-streamlit-app-with-multiple-pages/50097)
- [Streamlit Widget State Issue #5813](https://github.com/streamlit/streamlit/issues/5813)
- [Streamlit Memory Leak Issue #12506](https://github.com/streamlit/streamlit/issues/12506)
- [ChromaDB Performance](https://www.altexsoft.com/blog/chroma-pros-and-cons/)
- [SQLite Concurrency Patterns](https://medium.com/@gwendal.roue/four-different-ways-to-handle-sqlite-concurrency-db3bcc74d00e)

### Recent Updates & Reports (2026)
- [Claude Code Cost Issues March 2026](https://medium.com/@0xmega/claude-code-is-eating-your-budget-7-fixes-that-cut-costs-without-killing-output-f8dbb3b8a04d)
- [Anthropic Admits Claude Quotas Running Out Fast](https://www.theregister.com/2026/03/31/anthropic_claude_code_limits/)
- [Claude API Hallucination Prevention](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations)
- [Agentic AI Autonomous Decision Making 2026](https://www.ibm.com/think/topics/agentic-ai)
- [SQLite in Production 2026](https://dev.to/pockit_tools/the-sqlite-renaissance-why-the-worlds-most-deployed-database-is-taking-over-production-in-2026-3jcc)

---
*Pitfalls research for: Adding tile UI, calendar integration, and agentic features to Streamlit + SQLite RAG chatbot*
*Researched: 2026-04-03*
