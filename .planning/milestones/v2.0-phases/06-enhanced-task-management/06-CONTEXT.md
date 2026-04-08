# Phase 6: Enhanced Task Management - Context

**Gathered:** 2026-04-06
**Status:** Ready for planning

<domain>
## Phase Boundary

Dedicated tasks page with side-panel detail view, timestamped notes, source provenance display, and expanded agent tools. Builds on the tasks page created in Phase 5. No new data sources, no calendar linking (Phase 7), no proactive task suggestions (Phase 8).

</domain>

<decisions>
## Implementation Decisions

### Detail view interaction
- **Side panel layout**: Task list on left, detail panel on right — always visible
- When no task is selected, right panel shows "Select a task to view details" placeholder
- Clicking a task in the list highlights it and populates the detail panel
- Detail panel shows: title (editable), priority (editable dropdown), source provenance, creation date, and notes
- **Filter tabs** at top of task list: Pending | Completed | All — default to Pending
- Title and priority are **editable** directly in the detail panel with a Save button

### Notes field design
- **Timestamped entries** — each note is a separate entry with timestamp and author
- Append-only: notes cannot be edited or deleted once added
- Notes show author attribution: "You" for user-added, "Rosie" for AI-added
- Separate `task_notes` table in DB (todo_id, content, author, created_at)
- Add note input at bottom of notes section in detail panel

### Source provenance display
- **Source badge + link** in detail panel: "AI-extracted" with robot icon or "User-created" with person icon
- AI-extracted tasks show clickable link to source email/doc that **opens in new browser tab** (construct Gmail/Docs URL from stored source_doc_id)
- User-created tasks show "Added: [date]"
- Task list (left panel) **keeps existing robot emoji** for AI tasks — quick visual scanning
- Detail panel shows full provenance info (source type, source document, extraction date)

### Expanded agent tools
- Four new tools added to Rosie's chat capabilities:
  - `update_todo` — edit task title and/or priority via chat
  - `delete_todo` — remove a task via chat, **with confirmation before deleting**
  - `add_note` — add a timestamped note to a task via chat (author: "Rosie")
  - `get_todo_detail` — retrieve full task details including notes, source, dates
- `list_todos` stays **compact** (title, priority, status only) — user asks for details via `get_todo_detail`
- Rosie confirms before destructive actions (delete)

### Claude's Discretion
- Exact column widths for list vs detail panel split
- Save button placement and styling in detail panel
- How to handle the transition when switching between filter tabs
- Error handling for missing source documents (deleted emails/docs)
- Notes display ordering (newest first vs oldest first)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project requirements
- `.planning/REQUIREMENTS.md` — TASK-01 (dedicated tasks page), TASK-02 (detail view), TASK-03 (notes), TASK-04 (source provenance)
- `.planning/ROADMAP.md` — Phase 6 success criteria (5 items)

### Prior phase context
- `.planning/phases/05-multi-page-foundation-tile-homepage/05-CONTEXT.md` — Multi-page navigation, session state patterns, tasks page initial implementation, shared resources pattern

### Existing implementation
- `src/local_agent/pages/tasks.py` — Current tasks page (flat list with checkboxes, add form, complete/delete)
- `src/local_agent/storage/models.py` — Todo CRUD functions (create_todo, list_todos, update_todo_status, delete_todo, get_todo_counts)
- `src/local_agent/storage/database.py` — Schema with source, source_ref, source_doc_id columns already defined
- `src/local_agent/query/engine.py` — Current tool definitions (add_todo, list_todos, complete_todo) and execution logic

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `pages/tasks.py` — Current tasks page to be enhanced with side-panel layout and filter tabs
- `storage/models.py` — `create_todo()`, `list_todos()`, `update_todo_status()`, `delete_todo()`, `get_todo_counts()` all ready to use; needs new functions for notes and update_todo
- `storage/database.py` — Schema already has `source`, `source_ref`, `source_doc_id` columns on todos table (unused in UI)
- `query/engine.py` — Tool execution pattern established; new tools follow same pattern
- `resources.py` — Shared resource initialization pattern for DB connection

### Established Patterns
- `@st.cache_resource` for singleton resources
- `st.session_state` for per-page state (selected task, active filter tab)
- `st.columns()` for side-by-side layout
- Tool definitions as list of dicts in `TOOLS` constant in engine.py
- `_execute_tool()` method with if/elif dispatch

### Integration Points
- `pages/tasks.py` — Primary file to enhance with side-panel and detail view
- `storage/database.py` — Add `task_notes` table migration
- `storage/models.py` — Add note CRUD functions, update_todo function
- `query/engine.py` — Add 4 new tool definitions + execution handlers
- `query/prompts.py` — Update system prompt to describe new tools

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

*Phase: 06-enhanced-task-management*
*Context gathered: 2026-04-06*
