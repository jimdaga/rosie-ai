# Phase 1: Foundation & Data Access - Context

**Gathered:** 2026-04-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Establish Google Workspace authentication via OAuth2 and build the data ingestion pipeline for Gmail messages. Users can authenticate, and the agent can fetch and store emails in a local SQLite database with tokens that persist and auto-refresh.

</domain>

<decisions>
## Implementation Decisions

### OAuth & token storage
- Store OAuth tokens as plain JSON file (Google's standard credentials pattern) — no encryption needed for a personal local tool
- Use Google's official client libraries: google-auth-oauthlib + google-api-python-client
- On token expiry with auto-refresh failure: automatically re-open browser OAuth consent flow
- Include a setup guide for creating the GCP project, enabling Gmail API, and downloading OAuth client credentials

### Gmail fetch scope
- Fetch all inbox emails (no label filtering) — let Phase 2's RAG layer handle relevance
- Initial sync pulls last 30 days of history
- Store individual messages, not grouped threads — thread_id stored for linking but each message is independent
- Ignore attachments entirely — only store email text body

### Database schema design
- Core fields: message_id, thread_id, from, to, cc, subject, date, body_text
- Plain text only — no HTML storage (text is what gets embedded/searched in Phase 2)
- Separate sync_state table to track last_synced_at, last_history_id for incremental sync
- Database location: ~/.local-agent/data/

### Project structure
- Python 3.12+ minimum
- uv for dependency and virtual environment management
- src/ layout: src/local_agent/ package directory
- pytest with tests/ directory set up from the start

### Claude's Discretion
- Exact SQLite column types and constraints
- Error handling patterns and logging approach
- Config file format and location
- Gmail API pagination strategy

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

No external specs — requirements are fully captured in decisions above and in `.planning/REQUIREMENTS.md` (AUTH-01, AUTH-02, AUTH-03, INGE-01, INGE-05).

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield project, no existing code

### Established Patterns
- None — patterns will be established in this phase

### Integration Points
- OAuth credentials file (client_secret.json) — user-provided from GCP Console
- ~/.local-agent/data/ — data directory for SQLite database and token storage

</code_context>

<specifics>
## Specific Ideas

No specific requirements — open to standard approaches. User is new to agent development and learning as they go.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-foundation-data-access*
*Context gathered: 2026-04-03*
