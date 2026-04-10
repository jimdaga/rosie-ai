# Phase 10: Settings & Foundation - Context

**Gathered:** 2026-04-10
**Status:** Ready for planning

<domain>
## Phase Boundary

User can securely configure all integrations with encrypted credential storage and per-integration settings pages. Includes repo cleanup (no committed secrets, temp files, or sensitive data). Does NOT include actual Jira/GitHub sync logic — those are Phases 11-12.

</domain>

<decisions>
## Implementation Decisions

### Settings page layout
- Restructure settings page from single scrolling page to **5 horizontal tabs** using `st.tabs`: User, General, Jira, GitHub, Google
- **User tab**: timezone picker, dark mode toggle, chat personality text box
- **General tab**: Rosie MCP server status, Knowledge Base stats (chunk count), any other system-level info
- **Jira tab**: enable/disable toggle at top, credential form (email + API token), board/project config, "Test Connection" result area
- **GitHub tab**: enable/disable toggle at top, PAT credential form, repo list config, "Test Connection" result area
- **Google tab**: OAuth status display, Gmail MCP server status, Calendar MCP server status
- Each integration tab shows a **status badge** at the top: "Connected", "Not configured", or "Disabled"
- MCP server status moves from current single settings view to their respective integration tabs (Gmail MCP → Google tab, etc.)
- When an integration is disabled via toggle, the rest of the form is **grayed out but still visible**

### Credential flow
- **Inline forms** directly on each integration tab — no modals or wizards
- Saved tokens display **masked** (e.g., `ghp_****xYz3`)
- Save button **auto-tests** the connection in one step (no separate "Test Connection" button)
- If test fails, credential is **still saved** with a warning banner: "Saved, but connection failed: [reason]"
- On success: green banner with identity confirmation (e.g., "Connected as user@company.com" or GitHub username)
- On failure: red banner with specific error (401 unauthorized, network error, etc.)
- Credentials encrypted with **Fernet** in SQLite (SETT-03) — never stored in plaintext

### Chat personality config
- **Freeform text area** on the User tab — user types personality instructions
- **Pre-filled default** text (e.g., "Friendly and helpful. Keep responses concise but thorough.")
- Personality text injected into system prompt for chat responses
- **No preview feature** — user saves and sees effect in next chat message
- Simple save, no complexity

### Repo cleanup
- **Delete all** Playwright MCP artifacts (~53 files in `.playwright-mcp/`)
- **Delete all** root screenshot PNGs (~28 files like `sidebar-emoji-*.png`, `tasks-page-*.png`)
- **Full .gitignore audit** — Claude scans repo for anything that shouldn't be committed (IDE files, OS files, data dirs, etc.) and proposes comprehensive .gitignore
- Keep `.planning/` directory **committed** — planning docs are part of project history
- Ensure no secrets (tokens, credentials) are committed

### Claude's Discretion
- Exact Fernet key derivation and storage approach
- SQLite schema for encrypted credentials (migration v4 → v5)
- How to gray out disabled integration forms in Streamlit
- .gitignore specific patterns beyond what's discussed
- Exact wording of pre-filled personality default

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

No external specs — requirements are fully captured in decisions above and in the following project files:

### Requirements
- `.planning/REQUIREMENTS.md` — SETT-01 through SETT-05, REPO-02 requirements for this phase

### Existing code
- `src/local_agent/pages/settings.py` — Current settings page to be restructured
- `src/local_agent/config.py` — Current JSON-based config system (timezone, user prefs)
- `src/local_agent/storage/database.py` — SQLite schema with PRAGMA user_version migrations (currently v4)
- `src/local_agent/app.py` — Streamlit multi-page app entry point, page registration
- `src/local_agent/query/engine.py` — QueryEngine using AnthropicVertex, system prompt injection point for personality
- `src/local_agent/query/prompts.py` — System prompt that personality text will be appended to
- `.gitignore` — Current gitignore to be audited and expanded

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `config.py`: JSON config load/save pattern at `~/.local-agent/config.json` — can extend for personality text and integration toggles
- `database.py`: PRAGMA user_version migration chain (v1→v4) — extend to v5 for credentials table
- `theme.py`: Centralized CSS theming — status badges should use existing blue-slate color palette
- `app.py`: st.navigation page registration — settings page stays as single page entry, tabs are internal

### Established Patterns
- User prefs stored in JSON config file (`config.py`), not in SQLite
- SQLite used for structured/relational data (messages, todos, task_suggestions)
- Schema versioning via PRAGMA user_version with idempotent migrations
- Streamlit `st.cache_resource` for shared singleton services
- AnthropicVertex for Claude API access (not direct Anthropic SDK)

### Integration Points
- `settings_page()` in `pages/settings.py` — complete rewrite to tabbed layout
- `SYSTEM_PROMPT` in `query/prompts.py` — personality text appended here
- `init_schema()` in `database.py` — add v5 migration for credentials table
- `_load_config()` / `_save_config()` in `config.py` — extend for personality and integration enable/disable state
- `.gitignore` — expand with audit results

</code_context>

<specifics>
## Specific Ideas

- MCP server status should live on the tab of the integration it belongs to (Gmail MCP → Google tab), not lumped together
- Rosie MCP and KB stats are system-level, belong on General tab (not Google)
- Save + Test Connection combined into one action — simpler UX
- When test fails, still save the credential so user doesn't lose input on transient network issues

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 10-settings-foundation*
*Context gathered: 2026-04-10*
