# Phase 4: Production Ready - Context

**Gathered:** 2026-04-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Enable continuous background sync so the knowledge base stays current without manual intervention. The system polls Gmail and re-indexes content on a regular interval, handles errors gracefully, and surfaces data freshness in the web UI. No new data sources or query capabilities — this phase makes existing functionality autonomous.

</domain>

<decisions>
## Implementation Decisions

### Sync loop design
- Background daemon thread inside the same Python process (no separate process or OS scheduler)
- New `local-agent run` CLI command that starts background sync + opens the chat REPL
- Streamlit web UI also auto-starts the sync thread on load
- 5-minute sync interval
- Existing `sync` and `index` CLI commands remain for manual one-off use

### Error resilience
- Exponential backoff on transient failures (rate limits, network errors): start at 30s, double each retry, cap at 5 minutes
- After recovery, reset to normal 5-minute interval
- Auth errors (401/403) treated differently: stop the sync thread, log clearly, user must re-run `local-agent auth` — consistent with Phase 1 decision to not retry auth errors
- On persistent non-auth failures: log with structlog, keep retrying with backoff. No crash, no alert — graceful degradation. User sees staleness via freshness indicator.

### Freshness indicators
- Web UI only (not CLI) — show "Last synced: 2 min ago" in Streamlit sidebar next to existing "Indexed Chunks" metric
- Relative time format, updates on each page interaction
- Dismissible warning banner at top of chat when data is stale (e.g., last sync > 10 minutes ago)

### Sync scope per cycle
- Full pipeline each cycle: Gmail sync → index emails → fetch Gemini docs → index docs
- Incremental indexing (content hashing) already skips unchanged content, so full pipeline is efficient
- Threading lock prevents concurrent sync operations — if background sync is running when user clicks "Sync Now", show "Sync already in progress" message

### Claude's Discretion
- Exact thread lifecycle management (start/stop/join)
- Structlog message formatting for sync events
- Stale threshold for warning banner (suggested 10 minutes, Claude can adjust)
- Whether to show sync count in the freshness indicator

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

No external specs — requirements are fully captured in decisions above and the following project files:

### Project requirements
- `.planning/REQUIREMENTS.md` — INGE-04 is the sole v1 requirement for this phase
- `.planning/ROADMAP.md` — Phase 4 success criteria (5 items)

### Prior phase context
- `.planning/phases/01-foundation-data-access/01-CONTEXT.md` — Auth and sync foundation decisions
- `.planning/phases/03-query-interfaces/03-CONTEXT.md` — CLI and Streamlit UI decisions

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `gmail/sync.py:sync_messages()` — Already handles incremental sync via historyId with full_sync fallback. Ready to call in a loop.
- `indexing/orchestrator.py:run_indexing()` — End-to-end pipeline (emails + Gemini docs). Takes conn, gmail_service, docs_service, vector_store.
- `storage/models.py:get_sync_state()` / `update_sync_state()` — Tracks last_synced_at timestamp and last_history_id. Freshness indicator can read this.
- Tenacity retry decorator already used for HTTP 429/5xx in Gmail client (Phase 1).

### Established Patterns
- `dotenv` + env vars for config (`LOCAL_AGENT_DATA_DIR`, `GOOGLE_CLIENT_SECRETS_PATH`)
- `structlog` for all logging
- `argparse` subcommands for CLI
- `@st.cache_resource` for Streamlit resource caching

### Integration Points
- `cli.py` — Add new `run` subcommand alongside existing `auth`, `sync`, `index`, `chat`
- `app.py` — Start sync thread on Streamlit load, read sync_state for freshness display, add stale banner
- `storage/models.py` — `get_sync_state()` already returns `last_synced_at` for freshness calculation

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 04-production-ready*
*Context gathered: 2026-04-03*
