# Phase 8: Agentic Behavior - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary

Proactive task suggestions from emails and meeting docs, cross-entity provenance linking (email/task/event), and hard safety guardrails for tool loops and token budgets. Calendar tools (query_calendar, daily_summary, meeting_prep, link_task_to_event) are already implemented in Phase 7. No calendar event creation/editing. No new data sources.

</domain>

<decisions>
## Implementation Decisions

### Task suggestion trigger and sources
- Suggestions generated **during sync** — when new emails/docs are processed, not on-demand
- Extends existing `action_items.py` pattern to also scan **email bodies** for action items (currently only Google Docs)
- **High confidence threshold** — only suggest tasks with explicit assignments ("Jim, please do X", "Can you review the PR?"). Fewer false positives, user trusts the suggestions.
- **Deduplication** — before creating a suggestion, check if a similar task already exists (title similarity). Prevents clutter from the same action item appearing in multiple sources.

### Provenance linking
- **Direct links only** — task→email, task→event, task→doc. No bidirectional graph traversal.
- Builds on existing `source_doc_id` column pattern from Phase 6
- **Suggest link, user confirms** — when Rosie detects a task-event connection, she suggests the link ("This task seems related to your 2pm Design Review — link it?"). User approves before link is created.
- **Primary + secondary badges** for multi-source tasks — main source shown prominently ("From: Design Review email"), secondary links below ("Also mentioned in: Sprint Planning doc"). Builds on Phase 6 source provenance badge pattern.

### Safety guardrails
- **Max 5 tool turns per query** — Claude can use up to 5 tool calls per user query before being forced to respond. Currently unlimited in engine.py.
- **Per-query token budget cap** — cap total input+output tokens per query (e.g., 50K). Log warning when approaching limit.
- **Graceful stop on limit** — when hitting max turns or token cap, Claude stops tool use and responds with what it has so far, plus a note like "I reached my limit — here's what I found so far."
- **Per-item sync timeout** — each email/doc gets max 30s for suggestion extraction. If Claude is slow, skip that item and continue. Prevents sync from hanging.

### Suggestion UX
- **Homepage notification** — "New suggestions" count badge on the Tasks tile. Click navigates to tasks page where suggestions are shown.
- **Separate suggestions section** on tasks page (above the task list) showing pending suggestions
- **Inline approve/reject buttons** — each suggestion shows Accept and Dismiss buttons. Accept creates the task, Dismiss hides the suggestion.
- **Source excerpt shown** — each suggestion displays the relevant quote from the email/doc that triggered it (e.g., 'From Bob's email: "Jim, can you review the PR by Friday?"'). Builds trust.
- **Dismissal is permanent** — once dismissed, that suggestion (by content similarity) stays dismissed. No re-suggesting. User can always create the task manually.

### Claude's Discretion
- Exact similarity threshold for deduplication (fuzzy matching approach)
- Token budget cap value (suggested ~50K but Claude can tune)
- How to extract action items from emails vs docs (may need different prompts)
- Storage schema for suggestions (separate table vs status column on todos)
- How to persist dismissed suggestions for the "no re-suggest" policy
- Badge styling for primary vs secondary provenance

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project requirements
- `.planning/REQUIREMENTS.md` — AGNT-01 (proactive suggestions), AGNT-02 (calendar tools — already done in Phase 7), AGNT-03 (provenance linking)
- `.planning/ROADMAP.md` — Phase 8 success criteria (5 items)

### Prior phase context
- `.planning/phases/06-enhanced-task-management/06-CONTEXT.md` — Source provenance display pattern (badge + link), tool confirmation pattern, schema versioning
- `.planning/phases/07-calendar-integration/07-CONTEXT.md` — Calendar tools implementation, task-event linking via event_id, homepage tile layout

### Existing implementation
- `src/local_agent/indexing/action_items.py` — Existing action item extraction from Google Docs using Claude Haiku. Extend this pattern to emails.
- `src/local_agent/query/engine.py` — Tool definitions (TOOLS list), execution dispatch (_execute_tool), and agentic loop. Add turn limits here.
- `src/local_agent/query/prompts.py` — System prompt describing Rosie's tools and behavior rules. Update for suggestion awareness.
- `src/local_agent/storage/models.py` — Todo CRUD with source/source_ref/source_doc_id/event_id columns. Suggestion storage goes here.
- `src/local_agent/storage/database.py` — Schema versioning (PRAGMA user_version, currently v3). New migration for suggestions table.
- `src/local_agent/sync/daemon.py` — SyncDaemon with backoff. Suggestion generation hooks into sync cycle.
- `src/local_agent/pages/home.py` — Homepage tiles (Quick Ask, Calendar, Tasks). Add suggestion count badge to Tasks tile.
- `src/local_agent/pages/tasks.py` — Task list with detail panel. Add suggestions section above task list.

### Blockers flagged in STATE.md
- "Agent cost controls needed before Phase 8 autonomous behavior (Pitfall #2)"

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `indexing/action_items.py` — Full extraction pipeline: Claude Haiku call → JSON parse → create_todo(). Extend to emails with same pattern.
- `query/engine.py` — Agentic tool loop with Phase 1 (tool decision) → Phase 2 (tool execution) → Phase 3 (streaming response). Add turn counter here.
- `storage/models.py` — Todo CRUD with source provenance columns (source, source_ref, source_doc_id, event_id). Suggestion model follows same pattern.
- `pages/tasks.py` — Side-panel layout with filter tabs. Suggestions section slots above the task list.
- `pages/home.py` — Tile layout with stat cards. Badge count pattern can reuse st.metric or custom HTML.

### Established Patterns
- Tool confirmation: "MUST confirm" in tool description for destructive actions
- Source provenance: badge + clickable link opening in new tab
- Schema versioning: PRAGMA user_version for idempotent migrations
- Session state: per-page initialization with defaults
- Action item extraction: Claude Haiku call → JSON parse → validate → create_todo()

### Integration Points
- `action_items.py` — Extend or create parallel `email_action_items.py` for email scanning
- `engine.py` — Add turn counter in agentic loop, token tracking, graceful stop
- `daemon.py` — Add suggestion generation to sync cycle (after email/doc processing)
- `database.py` — Migration v3→v4: suggestions table (or status column on todos)
- `models.py` — Suggestion CRUD: create_suggestion, list_suggestions, approve_suggestion, dismiss_suggestion
- `pages/tasks.py` — Suggestions section with approve/dismiss buttons
- `pages/home.py` — Badge count on Tasks tile
- `prompts.py` — Update system prompt for suggestion awareness and link suggestions

</code_context>

<specifics>
## Specific Ideas

- User chose homepage notification approach: badge on Tasks tile draws attention without cluttering the homepage. The actual suggestion review happens on the tasks page.
- Source excerpt display is important for trust: user wants to see WHY Rosie thinks something is a task before approving.
- Dismissal is permanent — user doesn't want to be nagged. This needs a persistence mechanism (dismissed suggestions table or similar).
- AGNT-02 (calendar tools in chat) is already implemented in Phase 7. Phase 8 may just need to verify/test this requirement is met.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 08-agentic-behavior*
*Context gathered: 2026-04-07*
