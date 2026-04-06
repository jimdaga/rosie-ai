# Project Research Summary — v2.0 Agentic UI Enhancement

**Project:** Local Agent v2.0 Agentic UI Enhancement
**Domain:** Agentic Personal Assistant with Tile-Based Dashboard, Multi-Page Navigation, Calendar Integration
**Researched:** 2026-04-03
**Confidence:** HIGH

## Executive Summary

This project enhances an existing working Streamlit-based RAG chatbot (Phase 1-3: Gmail sync, Google Docs indexing, basic todo list) with modern UI patterns and richer agentic capabilities. The recommended approach leverages Streamlit 1.56's native multi-page navigation (`st.Page` + `st.navigation`) for a tile-based dashboard homepage, adds Google Calendar integration via the existing OAuth stack, and expands the agent's tool repertoire beyond basic CRUD. This is a conservative evolution, not a rewrite — the validated Phase 1-3 stack (Python 3.13, SQLite WAL, ChromaDB, AnthropicVertex) remains unchanged.

The primary architectural shift is moving from a single-page sidebar layout to a multi-page tile-based dashboard. Streamlit 1.50+ provides official multi-page APIs that eliminate third-party routing libraries. Google Calendar integration reuses the existing `google-auth-oauthlib` OAuth flow by simply adding the `calendar.events` scope. Enhanced agentic behavior expands the existing tool use pattern (currently 4 tools) with calendar awareness and richer todo management, using AnthropicVertex's native tool definitions without requiring the heavyweight `claude-agent-sdk`.

Key risks center on Streamlit's stateful behavior in multi-page apps (widget state loss across navigation), concurrent write conflicts between email and calendar sync (SQLite single-writer limitation), and runaway agent loops (cost explosion from uncapped tool execution). All are mitigable with established patterns: separate session state keys for persistence, WAL mode with retry logic for concurrency, and hard turn limits with budget caps for agent control. The research reveals mature patterns for every proposed feature — this is not bleeding-edge territory, but rather applying 2026 best practices to an existing validated foundation.

## Key Findings

### Recommended Stack

The v2.0 stack builds on the validated Phase 1-3 foundation with minimal additions. Only two new packages are required: upgrading Streamlit to 1.56+ for multi-page navigation with dynamic containers, and adding `google-api-python-client` for Calendar API access. The existing stack (Python 3.13, SQLite WAL, ChromaDB, AnthropicVertex, Gmail/Docs APIs) requires no changes.

**Core technologies:**
- **Streamlit 1.56+** (upgrade from existing): Multi-page navigation via `st.Page` + `st.navigation` API (added 1.50+) eliminates third-party routing; native `st.container(height=...)` provides tile layouts without custom components; dynamic containers (1.55+) enable interactive tiles
- **google-api-python-client 2.x** (new): Official Google Calendar API library, reuses existing `google-auth-oauthlib` + `google-auth-httplib2` OAuth stack — zero new auth complexity; weekly releases track API changes
- **Python 3.13 + uv** (existing): Validated, compatible with all new packages
- **SQLite (WAL mode)** (existing): Local storage for tasks and calendar event cache; WAL mode critical for concurrent email + calendar sync
- **ChromaDB + sentence-transformers** (existing): Vector embeddings for RAG, validated in Phase 1-3
- **AnthropicVertex (Haiku)** (existing): Claude API access via Vertex AI; supports tool definitions natively — no agent SDK needed for v2.0 tool expansion

**Optional (evaluate after testing):**
- `streamlit-extras 1.2.0`: UI component enhancements (card components, badges) ONLY if native containers insufficient for design goals

**Explicitly NOT using:**
- `claude-agent-sdk`: Overkill for v2.0; SDK provides autonomous multi-step execution without approval, but v2.0 needs human-in-loop "suggest actions, await approval" pattern; AnthropicVertex already supports tool definitions natively
- `st-pages`: Deprecated by Streamlit 1.50+ official multi-page API
- Custom CSS injection via `unsafe_allow_html`: Fragile; Streamlit 1.55+ supports CSS custom properties natively

### Expected Features

The feature landscape is dominated by table stakes (users expect modern dashboard patterns) and differentiators that leverage AI integration rather than manual workflows.

**Must have (table stakes):**
- **Tile-based homepage with 3-5 key functions above the fold** — Modern dashboard standard; F/Z-pattern scanning; users expect modular, scannable layout instead of sidebar-dominated single page
- **Multi-page navigation** — Chat, tasks, settings as separate pages with persistent session state
- **Task detail view with notes field** — Master-detail pattern; users expect to click task for full context, not just list view
- **Calendar event display** — If calendar integrated, showing next 3-5 events is expected (not full calendar UI recreation)
- **Visual distinction from generic Streamlit** — Custom CSS/theming; default Streamlit purple gradients signal "prototype," not "product"
- **Data freshness indicators** — Already built in Phase 1-3; maintain visibility in new tile layout

**Should have (competitive differentiators):**
- **Proactive task suggestions** — AI creates tasks from emails/docs without explicit command (autonomous agent behavior with confidence threshold >80%)
- **Meeting context in tasks** — Tasks linked to calendar events show attendees, meeting notes (cross-references doc/email sources with calendar)
- **Rich tool use beyond CRUD** — Agent searches knowledge base, extracts action items, cross-references calendar availability (expands existing 4-tool setup)
- **Email → Calendar → Task linking** — Visualize provenance: "This task came from Bob's email about the 3pm meeting"
- **Distinctive visual identity** — Avoid AI design clichés (purple gradients, Inter font, nested cards); use sharp gradients, mixed media, characterful typography

**Defer (v2.x or v3.0):**
- **Autonomous calendar notifications** — High complexity (real-time state management in Streamlit); validate calendar integration value first
- **Drag-and-drop task reordering** — Visual polish that can wait; priority + sort is sufficient
- **All-in-one productivity suite** — Feature bloat anti-pattern; defer Jira/Slack/Todoist sync to future milestones
- **Complex task hierarchies** — Subtasks, dependencies, Gantt charts = complexity users won't use; keep tasks flat with tags/priority

### Architecture Approach

The v2.0 architecture refactors presentation layer (single-page → multi-page with tiles) while preserving the validated agent and data layers. The entrypoint file (`app.py`) becomes a router using `st.navigation()` with tile-based homepage; chat UI moves to `pages/chat.py`; new `pages/tasks.py` provides dedicated task management with detail view; new `calendar/` module handles Google Calendar API integration and sync.

**Major components:**
1. **Presentation Layer (Multi-Page)** — `app.py` as entrypoint/router with `st.navigation()` defining pages; tile-based homepage using `st.columns()` + `st.container(height=...)` for dashboard; session state persists across pages for selected task IDs and UI state
2. **Agent Layer (Enhanced Tool Use)** — Existing `QueryEngine` (AnthropicVertex) expanded from 4 tools to 8-10 tools: add calendar tools (`list_events`, `create_event`), enhanced todo tools (`update_todo`, `delete_todo` with notes field); standard tool use pattern (no autonomous execution SDK)
3. **Background Services (Extend Sync)** — Existing `SyncDaemon` (10-min interval, exponential backoff) adds calendar sync alongside Gmail sync; calendar events cached to SQLite `calendar_events` table with time-based indexes; sync token persistence prevents full re-sync on every run
4. **Data Layer (Extended Schema)** — SQLite adds `calendar_events` table (event_id, summary, start_time, end_time, attendees JSON); existing `todos` table adds `notes` column for task details; ChromaDB unchanged (calendar events stored structured in SQLite, not embedded unless they have substantial descriptions)

**Key architectural patterns:**
- **OAuth scope consolidation**: Single `token.json` file stores all scopes (Gmail, Docs, Calendar); adding new scope requires re-auth (delete token.json), but user authorizes once for all
- **Tile layout via native Streamlit**: `st.columns(2)` for grid + `st.container(height=400, border=True)` for fixed-height tiles; avoids custom components and deep column nesting (max 1 level)
- **Shared session state across pages**: `st.session_state` persists user-specific data (selected task ID, chat history); use separate storage keys decoupled from widget keys to survive navigation
- **Incremental calendar sync**: Use `syncToken` for incremental sync after initial full sync; 410 error handling triggers automatic full re-sync fallback

### Critical Pitfalls

Research identified 12 critical pitfalls; top 5 most impactful for v2.0:

1. **Widget State Loss Between Multi-Page Navigation** — Streamlit deletes data for widgets not rendered on current page; form inputs and task notes disappear when navigating between chat/tasks pages. **Prevention**: Use separate storage keys in `st.session_state` (e.g., `_temp_key` for widget, copy to persistent key); decouple widget keys from data keys; test all navigation paths early.

2. **Claude API Cost Explosion from Runaway Agentic Loops** — Agentic tool use creates infinite loops or excessively long chains, burning through budgets (users reported 5-hour session limits consumed in <90 minutes since March 2026). **Prevention**: Configure hard limits BEFORE enabling autonomy: max turns per session (10-20), max tokens per request, timeout (2-5 min); implement 5-layer observer loop prevention; set budget caps in `~/.claude/settings.json`.

3. **Google Calendar API Sync Token Invalidation Without Fallback** — Sync token invalidated by server (410 error) causes calendar integration to silently fail; users see no calendar data. **Prevention**: Implement explicit 410 error handling: catch error, wipe sync token, trigger full re-sync automatically; periodic full sync (weekly) as safety mechanism; show user-visible status during re-sync.

4. **SQLite Write Conflicts from Concurrent Email and Calendar Sync** — Background email ingestion and calendar sync both write to SQLite simultaneously, causing "database is locked" errors and missing data. **Prevention**: Enable WAL mode (`PRAGMA journal_mode=WAL`) for concurrent reads during writes; implement retry logic with exponential backoff; set `busy_timeout` to 5000ms; batch writes where possible.

5. **Streamlit Rerun Performance Degradation with Large Session State** — As chat history and task lists grow, every rerun becomes slower; entire script re-executes on every interaction. **Prevention**: Use `@st.cache_data` and `@st.cache_resource` aggressively; paginate chat history (last 50 messages only); store large objects in SQLite/ChromaDB, not session state; implement lazy loading.

**Additional critical pitfalls:**
- **Memory leak from unclosed Streamlit sessions** — Confirmed bug (#12506) where session state persists in memory after tabs close; mitigate with daily restarts and memory monitoring
- **Google OAuth refresh token expiration** — Adding new scopes or 6-month inactivity expires tokens; implement incremental authorization flow and refresh token monitoring
- **Google Calendar API rate limiting** — Per-minute quotas require exponential backoff on 403/429 errors; use incremental sync and batch operations
- **Streamlit tile layout breaks on mobile** — Columns stack vertically on mobile; test multiple screen sizes early (320px, 768px, 1024px+); avoid deep column nesting

## Implications for Roadmap

Based on research, suggested phase structure follows dependency order: multi-page foundation → enhanced task management → calendar integration → visual polish. This ordering validates the multi-page architecture before adding calendar complexity, and establishes enhanced tool use patterns before autonomous behaviors.

### Phase 0: Infrastructure Setup (CRITICAL FIRST)
**Rationale:** Several pitfalls require infrastructure changes BEFORE feature development. WAL mode, monitoring, and session management must be in place to prevent cascading failures as features are added.

**Delivers:** 
- SQLite WAL mode enabled with checkpoint monitoring
- Memory usage monitoring and automatic daily restarts
- OAuth refresh token monitoring
- Session state size limits and cleanup

**Avoids:** 
- Write conflicts between concurrent sync processes (Pitfall #4)
- Memory leaks from unclosed sessions (Pitfall #6)
- WAL checkpoint starvation (Pitfall #12)

### Phase 1: Multi-Page Foundation with Tile Homepage
**Rationale:** Refactoring presentation layer from single-page to multi-page must come first — all other features depend on this foundation. Validates that session state, caching, and navigation work with existing QueryEngine/DB before adding calendar complexity.

**Delivers:** 
- `app.py` refactored as router with `st.navigation()`
- Tile-based homepage with chat, tasks, placeholder calendar tiles
- `pages/chat.py` (extracted from app.py)
- `pages/settings.py` (sync controls, metrics)
- `components/tiles.py` for reusable tile layouts
- Session state persistence across pages

**Addresses:** 
- Tile-based homepage (table stakes)
- Multi-page navigation (table stakes)
- Visual distinction from generic Streamlit (competitive)

**Avoids:** 
- Widget state loss across navigation (Pitfall #1) — establish patterns early
- Rerun performance degradation (Pitfall #2) — implement caching foundation
- Mobile layout breakage (Pitfall #9) — test responsive design throughout

### Phase 2: Enhanced Task Management
**Rationale:** Builds on Phase 1 multi-page structure; validates enhanced tool use (expand from 4 to 6-8 tools) before adding calendar tool complexity. Task detail view with notes is table stakes and less complex than calendar integration.

**Delivers:** 
- `pages/tasks.py` with list view and master-detail pattern
- Task detail view with notes field (multi-line text area)
- SQLite `todos` table adds `notes` column
- Enhanced todo tools: `update_todo`, `delete_todo` (added to QueryEngine)
- Priority visualization (color-coded tiles)
- Source tracking UI enhancement ("Created by AI from email: [subject]")

**Addresses:** 
- Task detail view with notes (table stakes)
- Task priority visualization (competitive)
- Enhanced tool use (validates pattern before calendar tools)

**Avoids:** 
- Hallucinated tool calls (Pitfall #10) — define strict tool schemas early
- Widget state loss (Pitfall #1) — verify notes field persists across navigation

### Phase 3: Google Calendar Integration
**Rationale:** Most complex integration; requires OAuth re-auth and sync token management. Benefits from stable multi-page + tool foundation established in Phases 1-2. Calendar is table stakes IF integrated, so must be production-ready, not prototype.

**Delivers:** 
- Calendar API scope added to `auth/oauth.py` (`calendar.events`)
- `calendar/client.py` (build_calendar_service, list_events, create_event)
- `calendar/sync.py` integrated with existing SyncDaemon (10-min interval)
- SQLite `calendar_events` table (event_id, summary, start_time, end_time, attendees JSON)
- Calendar tools added to QueryEngine (`list_calendar_events`, `create_calendar_event`)
- Calendar summary tile on homepage (next 3-5 events)
- 410 error handling with automatic full re-sync fallback
- Exponential backoff for rate limiting (403/429)

**Addresses:** 
- Calendar event display (table stakes)
- Meeting context in tasks (competitive) — cross-reference events with task sources
- Rich tool use expansion (competitive)

**Avoids:** 
- Sync token invalidation without fallback (Pitfall #3) — implement from day one
- OAuth refresh token expiration (Pitfall #6) — incremental authorization flow
- Calendar API rate limiting (Pitfall #11) — exponential backoff required
- SQLite write conflicts (Pitfall #4) — calendar sync concurrent with email sync

### Phase 4: Agentic Behavior Enhancements
**Rationale:** Most risky feature (cost explosion potential); requires all infrastructure and tooling in place first. Autonomous behavior deferred until human-in-loop patterns validated in Phases 2-3.

**Delivers:** 
- Proactive task suggestions (autonomous agent behavior with confidence threshold >80%)
- Email → Calendar → Task linking (provenance graph visualization)
- Background daemon triggers for autonomous actions (keyword detection, email patterns)
- Hard limits: max turns (10-20), max tokens, timeout (2-5 min)
- Budget caps in `~/.claude/settings.json`
- 5-layer observer loop prevention
- Real-time token usage monitoring and alerts

**Addresses:** 
- Proactive task suggestions (competitive differentiator)
- Email → Calendar → Task linking (competitive differentiator)

**Avoids:** 
- Agent cost explosion (Pitfall #4) — CRITICAL: implement limits BEFORE autonomy
- Hallucinated tool calls (Pitfall #10) — strict validation required

### Phase 5: Visual Polish
**Rationale:** Cosmetic improvements; easiest to iterate; doesn't block functionality. Can be done in parallel with other phases or as final step before launch.

**Delivers:** 
- Custom CSS via `st.set_page_config` + `.streamlit/config.toml` theming
- Distinctive color palette (avoid purple gradients, Inter font, nested cards)
- Icons for navigation and tiles
- Loading states and error handling UI (spinners, progress bars)
- Refined tile layouts based on user feedback
- Mobile responsive testing across breakpoints

**Addresses:** 
- Distinctive visual identity (competitive)
- Visual distinction from generic Streamlit (table stakes)

**Avoids:** 
- Mobile layout breakage (Pitfall #9) — validate across 320px/768px/1024px+ viewports

### Phase Ordering Rationale

- **Phase 0 first**: Infrastructure pitfalls (WAL mode, memory leaks, monitoring) must be addressed before feature development to prevent cascading failures as concurrency increases
- **Phase 1 before 2-4**: Multi-page refactoring is foundation — all features depend on stable navigation and session state management; validates architecture before adding complexity
- **Phase 2 before 3**: Task management validates enhanced tool use pattern (4 → 6-8 tools) with lower complexity than calendar integration; establishes tool schema validation before calendar tools
- **Phase 3 before 4**: Calendar integration adds sync complexity and OAuth scope changes; must be stable before autonomous agent behaviors that depend on calendar awareness
- **Phase 4 deferred**: Agentic behavior has highest cost explosion risk; requires all tooling, limits, and monitoring in place first; autonomous actions come after human-in-loop patterns validated
- **Phase 5 flexible**: Visual polish can be done in parallel or last; doesn't block functionality, easiest to iterate based on user feedback

### Research Flags

**Phases likely needing deeper research during planning:**
- **Phase 3 (Calendar Integration):** Google Calendar API sync patterns require detailed implementation research: incremental sync with `syncToken`, recurring event handling, attendee data modeling, pagination strategies for large calendars. **Action**: Run `/gsd:research-phase` focused on "Google Calendar incremental sync implementation patterns" before detailed planning.
- **Phase 4 (Agentic Behavior):** Autonomous agent loop prevention requires specific implementation patterns: 5-layer observer guards, confidence thresholding, background daemon trigger detection. **Action**: Run `/gsd:research-phase` focused on "Claude API cost control and loop prevention patterns" before implementation.

**Phases with standard patterns (skip research-phase):**
- **Phase 0 (Infrastructure):** SQLite WAL mode, memory monitoring, session cleanup are well-documented with established patterns in PITFALLS.md
- **Phase 1 (Multi-Page Foundation):** Streamlit 1.56 multi-page API is officially documented with extensive examples; tile layouts use native containers
- **Phase 2 (Task Management):** Master-detail UI pattern, SQLite schema changes, and tool definition expansion are standard; research complete
- **Phase 5 (Visual Polish):** Streamlit theming and CSS customization are well-documented; design iteration doesn't need technical research

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | All recommendations verified from official sources (Streamlit 1.56.0 PyPI, Google Calendar API docs, Anthropic tool use docs); versions confirmed current as of March 2026; no deprecated packages; existing Phase 1-3 stack validated |
| Features | MEDIUM-HIGH | Table stakes features validated from multiple 2026 dashboard design guides and productivity app analyses; differentiators based on AI assistant competitive analysis; some uncertainty on which features users will actually value (proactive suggestions vs manual workflows) |
| Architecture | HIGH | Streamlit multi-page patterns, Google OAuth scope consolidation, and SQLite concurrency patterns are officially documented; ChromaDB performance characteristics validated; tool use patterns confirmed in Anthropic docs; architecture builds on validated Phase 1-3 foundation |
| Pitfalls | HIGH | Critical pitfalls sourced from official bug trackers (Streamlit #12506 memory leak, Google Calendar 410 errors), recent community reports (Claude Code cost issues March 2026), and official error handling documentation; all mitigation strategies have documented examples |

**Overall confidence:** HIGH

Research is comprehensive and grounded in official documentation. Stack additions are minimal and low-risk (upgrade Streamlit, add Google Calendar API client). Architecture patterns are mature and widely used. Pitfalls have established prevention strategies. The primary uncertainty is feature value (will users prefer autonomous task suggestions or find them intrusive?), which can be addressed through phased rollout and feedback.

### Gaps to Address

**Gap: Mobile responsive design validation**
- **Issue**: While Streamlit's column stacking behavior is documented, actual user experience on mobile devices needs validation. Research identifies mobile breakage as common pitfall, but provides general guidance rather than specific tile layout patterns for 320px/768px viewports.
- **How to handle**: During Phase 1 implementation, test tile layouts on multiple viewports immediately after building each tile; use browser dev tools responsive mode + actual mobile devices; may need to adjust from 2-column desktop layout to single-column mobile with different tile ordering.

**Gap: Proactive suggestion confidence thresholds**
- **Issue**: Research recommends >80% confidence threshold for autonomous task creation, but provides no guidance on how to measure or calibrate this threshold with AnthropicVertex. No examples of confidence scoring patterns for tool use decisions.
- **How to handle**: During Phase 4 planning, run `/gsd:research-phase` focused on "Claude API confidence scoring for autonomous actions"; alternatively, implement manual approval workflow first (agent suggests, user confirms), defer fully autonomous actions to v2.1 after observing suggestion quality.

**Gap: Streamlit session state memory leak timeline**
- **Issue**: Research confirms memory leak bug (#12506) exists as of September 2025, but unclear if it's been fixed in Streamlit 1.56.0 (March 2026). Mitigation strategies assume bug still exists.
- **How to handle**: During Phase 0, check Streamlit 1.56.0 release notes and GitHub issue #12506 status; if still open, implement daily restart + memory monitoring as documented; if closed, verify fix with uptime testing (20+ session cycles over 24h).

**Gap: Calendar event embedding criteria**
- **Issue**: Architecture research raises question of whether calendar event descriptions should be embedded in ChromaDB for RAG, but defers decision without clear criteria. "Substantial descriptions (>100 chars)" is vague.
- **How to handle**: During Phase 3 implementation, start with calendar events stored ONLY in SQLite (structured data, time-based queries); after Phase 3 launch, analyze user queries to determine if semantic search of calendar content is requested; defer embedding decision to v2.1 based on actual usage patterns.

## Sources

### Primary (HIGH confidence)

**Official Documentation:**
- [Streamlit Multi-page Apps - st.Page and st.navigation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) — Multi-page API, navigation patterns, session state persistence
- [Streamlit Layouts and Containers](https://docs.streamlit.io/develop/api-reference/layout) — Native container API with `height` parameter for tile layouts
- [Streamlit Session State](https://docs.streamlit.io/develop/concepts/architecture/session-state) — Widget state management, persistence across pages
- [Streamlit 2026 Release Notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026) — Version 1.56.0 features, dynamic containers
- [Google Calendar API Python Quickstart](https://developers.google.com/workspace/calendar/api/quickstart/python) — OAuth integration, API client setup
- [Google Calendar API Sync Guide](https://developers.google.com/workspace/calendar/api/guides/sync) — Incremental sync with `syncToken`, 410 error handling
- [Google Calendar API Scopes](https://developers.google.com/workspace/calendar/api/auth) — OAuth scope requirements, security assessments
- [Claude Tool Use Documentation](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) — Tool definitions, execution patterns, parallel tool use
- [Anthropic Programmatic Tool Calling](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling) — Advanced patterns for multi-step workflows
- [SQLite WAL Mode](https://www.sqlite.org/wal.html) — Concurrency patterns, checkpoint management
- [ChromaDB Troubleshooting](https://docs.trychroma.com/troubleshooting) — Performance patterns, concurrency

**Package Sources:**
- [Streamlit PyPI](https://pypi.org/project/streamlit/) — Version 1.56.0 (March 31, 2026)
- [google-api-python-client PyPI](https://pypi.org/project/google-api-python-client) — Weekly releases, Python 3.7-3.14 support
- [streamlit-extras PyPI](https://pypi.org/project/streamlit-extras/) — Version 1.2.0 (March 26, 2026)

**Known Issues:**
- [Streamlit Widget State Issue #5813](https://github.com/streamlit/streamlit/issues/5813) — Widget state loss across pages
- [Streamlit Memory Leak Issue #12506](https://github.com/streamlit/streamlit/issues/12506) — Session state memory leak (confirmed as of Sept 2025)

### Secondary (MEDIUM confidence)

**Dashboard Design & UX Patterns:**
- [Dashboard Builder Guide 2026: No-Code, AI, Best Practices](https://www.weweb.io/blog/dashboard-builder-guide-no-code-ai-best-practices) — Tile layout patterns, F/Z scanning, 3-5 KPIs above fold
- [Dashboard UI Design Principles & Best Practices Guide 2026](https://www.designstudiouiux.com/blog/dashboard-ui-design-guide/) — Visual hierarchy, cognitive load management
- [Dashboard Design UX Patterns Best Practices](https://www.pencilandpaper.io/articles/ux-pattern-analysis-data-dashboards) — Interactive drill-down tiles, data density
- [Responsive Grid Design: Ultimate Guide](https://medium.com/@nitishkmrk/responsive-grid-design-ultimate-guide-7aa41ca7892) — 12-column systems, mobile-first approach

**AI Calendar Assistants:**
- [Best AI Personal Assistant with Calendar Integration in 2026](https://get-alfred.ai/blog/best-ai-assistant-with-calendar) — Proactive intelligence, meeting prep features
- [10 Best AI Planning Assistants in 2026](https://www.morgen.so/blog-posts/best-ai-planning-assistants) — Multi-platform integration, natural language scheduling
- [Reclaim – AI Calendar for Work & Life](https://reclaim.ai/) — Task-calendar linking patterns, deadline suggestions

**Agentic AI Patterns:**
- [Agentic AI Workflows: The Autonomous Enterprise Revolution in 2026](https://damoncote.medium.com/agentic-ai-workflows-the-autonomous-enterprise-revolution-in-2026-dd8bb4930154) — Single-agent with tools, confidence thresholds
- [What is agentic AI: A comprehensive 2026 guide](https://www.tiledb.com/blog/what-is-agentic-ai) — Tool use expansion, proactive vs reactive
- [Proactive AI Agents: Build Systems That Suggest and Act](https://www.emilingemarkarlsson.com/blog/proactive-ai-agents-guide-2025/) — User state awareness, trigger detection

**Cost Control & Pitfalls:**
- [Claude Code Cost Issues March 2026](https://medium.com/@0xmega/claude-code-is-eating-your-budget-7-fixes-that-cut-costs-without-killing-output-f8dbb3b8a04d) — Runaway loops, budget caps, observer guards
- [Anthropic Admits Claude Quotas Running Out Fast](https://www.theregister.com/2026/03/31/anthropic_claude_code_limits/) — Session limit consumption patterns (5-hour limit in <90 min)

**Streamlit Customization:**
- [Professional Streamlit Styling with CSS and st_yled](https://medium.com/@jonathan.alles/professional-streamlit-styling-with-css-and-st-yled-e5c470deaf46) — Custom CSS patterns, component targeting
- [Microsoft Streamlit UI Template](https://github.com/microsoft/Streamlit_UI_Template) — Dashboard layout examples
- [Streamlit Multi-page Session State Discussion](https://discuss.streamlit.io/t/help-with-session-state-multi-page-app/43471) — Community patterns for state persistence

### Tertiary (LOW-MEDIUM confidence)

**Community Reports & Discussions:**
- [SQLite Concurrency Patterns](https://medium.com/@gwendal.roue/four-different-ways-to-handle-sqlite-concurrency-db3bcc74d00e) — Retry logic, connection pooling patterns
- [ChromaDB Performance](https://www.altexsoft.com/blog/chroma-pros-and-cons/) — Concurrency limitations, temporary disk space issues
- [Streamlit Dashboard Layout Examples](https://dev.to/jamesbmour/streamlit-part-6-mastering-layouts-4hci) — Community tile layout patterns
- [Why All-in-One Productivity Apps Keep Failing](https://home.journalit.app/blog/why-productivity-apps-fail) — Feature bloat anti-patterns
- [Aesthetics in the AI era: Visual + web design trends for 2026](https://medium.com/design-bootcamp/aesthetics-in-the-ai-era-visual-web-design-trends-for-2026-5a0f75a10e98) — AI design clichés to avoid (purple gradients, Inter, glassmorphism)

---
*Research completed: 2026-04-03*
*Ready for roadmap: yes*
