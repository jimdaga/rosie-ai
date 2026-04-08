# Phase 6: Enhanced Task Management - Research

**Researched:** 2026-04-06
**Domain:** Streamlit UI enhancement, SQLite schema migration, Claude tool definitions
**Confidence:** HIGH

## Summary

Phase 6 enhances the existing tasks page with a side-panel detail view, timestamped notes, source provenance display, and expanded agent tools for task management. The implementation builds on the established Streamlit patterns from Phase 5 and extends the existing SQLite schema with a new `task_notes` table.

**Key technical areas:**
- Streamlit multi-column layouts with session state for selection tracking
- SQLite schema migration using PRAGMA user_version for append-only notes table
- Form patterns with save buttons for inline editing of task title/priority
- Claude tool definitions for update, delete, add_note, and get_todo_detail operations
- URL construction for Gmail/Google Docs source links

**Primary recommendation:** Use st.columns for side-panel layout, st.tabs for filter tabs, st.form for editable fields, and PRAGMA user_version migration pattern for adding task_notes table. Implement Claude tools with confirmation for delete operations.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **Side panel layout**: Task list on left, detail panel on right — always visible
- When no task is selected, right panel shows "Select a task to view details" placeholder
- Clicking a task in the list highlights it and populates the detail panel
- Detail panel shows: title (editable), priority (editable dropdown), source provenance, creation date, and notes
- **Filter tabs** at top of task list: Pending | Completed | All — default to Pending
- Title and priority are **editable** directly in the detail panel with a Save button
- **Timestamped entries** — each note is a separate entry with timestamp and author
- Append-only: notes cannot be edited or deleted once added
- Notes show author attribution: "You" for user-added, "Rosie" for AI-added
- Separate `task_notes` table in DB (todo_id, content, author, created_at)
- Add note input at bottom of notes section in detail panel
- **Source badge + link** in detail panel: "AI-extracted" with robot icon or "User-created" with person icon
- AI-extracted tasks show clickable link to source email/doc that **opens in new browser tab** (construct Gmail/Docs URL from stored source_doc_id)
- User-created tasks show "Added: [date]"
- Task list (left panel) **keeps existing robot emoji** for AI tasks — quick visual scanning
- Detail panel shows full provenance info (source type, source document, extraction date)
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

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| TASK-01 | User can view a dedicated tasks page with full task list | Existing tasks.py provides foundation; side-panel layout via st.columns; filter tabs via st.tabs |
| TASK-02 | User can view task detail with title, priority, source, and creation date | st.form for editable fields; session state for selected task tracking; existing todos table has all needed columns |
| TASK-03 | User can add notes to tasks in the detail view | New task_notes table (migration pattern researched); append-only design with author/timestamp; st.text_area + button for input |
| TASK-04 | Tasks show source provenance (user-created vs AI-extracted, with source doc/email link) | Existing source, source_doc_id columns; Gmail/Docs URL construction patterns; badge display in detail panel |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| streamlit | 1.56.0 | UI framework | Already in use; st.columns, st.tabs, st.form, st.session_state all mature |
| sqlite3 | Built-in | Database | Built-in to Python; existing schema uses WAL mode; proven for local storage |
| pytest | >=9.0.2 | Testing framework | Already in project; fixtures in conftest.py cover DB, mocks |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| humanize | Current | Human-readable dates | Display creation/note timestamps (already in use for sync times) |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| st.columns | st.sidebar | Sidebar is global nav; columns allow side-by-side within page |
| st.tabs | Custom button group | Tabs provide built-in state management and accessibility |
| PRAGMA user_version | Alembic migrations | Alembic adds dependency; user_version is built-in, sufficient for simple migrations |

**Installation:**
No new dependencies required — all libraries already in pyproject.toml.

**Version verification:** Streamlit 1.56.0 confirmed installed (checked 2026-04-06).

## Architecture Patterns

### Recommended Project Structure
```
src/local_agent/
├── pages/
│   └── tasks.py              # Enhanced with side-panel layout, detail view, notes
├── storage/
│   ├── database.py           # Add schema migration logic, task_notes table
│   └── models.py             # Add note CRUD, update_todo, get_todo_detail functions
├── query/
│   ├── engine.py             # Add 4 new tool definitions + execution handlers
│   └── prompts.py            # Update system prompt to describe new tools
tests/
├── conftest.py               # Extend with note fixtures if needed
├── test_storage.py           # Add tests for note CRUD, update_todo
└── test_tasks_page.py        # NEW: UI tests for side-panel, filters, detail view
```

### Pattern 1: Side-Panel Layout with st.columns
**What:** Two-column layout with task list on left (0.4 width) and detail panel on right (0.6 width), always visible
**When to use:** Anytime you need master-detail view without modal dialogs or navigation
**Example:**
```python
# Source: Streamlit official docs + existing home.py pattern
list_col, detail_col = st.columns([0.4, 0.6], gap="medium")

with list_col:
    st.subheader("Tasks")
    # Filter tabs at top
    active_tab = st.tabs(["Pending", "Completed", "All"])
    # ... render task list based on active tab
    # Each task is clickable, stores selected task ID in session state

with detail_col:
    st.subheader("Details")
    if "selected_task_id" not in st.session_state or st.session_state.selected_task_id is None:
        st.info("Select a task to view details")
    else:
        # Render detail panel with editable form, notes, provenance
        ...
```

### Pattern 2: Filter Tabs with Session State
**What:** st.tabs for Pending/Completed/All filters with on_change to update list
**When to use:** Filtering within a page without page navigation
**Example:**
```python
# Source: Streamlit 2026 release notes - dynamic containers with on_change
# Initialize session state
if "task_filter" not in st.session_state:
    st.session_state.task_filter = "pending"

# Tabs automatically track state when keys provided
tab1, tab2, tab3 = st.tabs(["Pending", "Completed", "All"])

with tab1:
    todos = db_list_todos(conn, status="pending")
    _render_task_list(todos)

with tab2:
    todos = db_list_todos(conn, status="done")
    _render_task_list(todos)

with tab3:
    todos = db_list_todos(conn)
    _render_task_list(todos)
```

### Pattern 3: Editable Form with Save Button
**What:** st.form wrapping editable fields (title, priority) with submit button to batch updates
**When to use:** Multi-field editing that should save atomically, not on every keystroke
**Example:**
```python
# Source: Streamlit official forms documentation
with st.form("edit_task_form"):
    new_title = st.text_input("Title", value=task['title'])
    new_priority = st.selectbox("Priority", ["high", "medium", "low"], index=["high", "medium", "low"].index(task['priority']))
    
    if st.form_submit_button("Save Changes"):
        update_todo(conn, task_id=task['id'], title=new_title, priority=new_priority)
        st.success("Task updated")
        st.rerun()  # Refresh UI with new values
```

### Pattern 4: SQLite Schema Migration with PRAGMA user_version
**What:** Use PRAGMA user_version to track schema version and apply incremental migrations
**When to use:** Adding tables or columns to existing SQLite database
**Example:**
```python
# Source: https://eskerda.com/sqlite-schema-migrations-python/ (verified 2026)
def init_schema(conn: sqlite3.Connection) -> None:
    """Create database tables and indexes, with version-based migrations."""
    # Get current schema version
    cursor = conn.execute("PRAGMA user_version")
    current_version = cursor.fetchone()[0]
    
    # Base schema (version 0 → 1)
    if current_version < 1:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (...);
            CREATE TABLE IF NOT EXISTS todos (...);
            -- ... existing tables
        """)
        conn.execute("PRAGMA user_version = 1")
        conn.commit()
    
    # Migration 1: Add task_notes table (version 1 → 2)
    if current_version < 2:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS task_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                todo_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                author TEXT NOT NULL CHECK (author IN ('user', 'ai')),
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                FOREIGN KEY (todo_id) REFERENCES todos(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_task_notes_todo ON task_notes(todo_id, created_at DESC);
        """)
        conn.execute("PRAGMA user_version = 2")
        conn.commit()
```

### Pattern 5: Append-Only Notes Table
**What:** Separate table for timestamped notes with no update/delete operations
**When to use:** Audit trail, timestamped comments, change history
**Example:**
```python
# Source: Event sourcing pattern (SQLite Forum 2026)
def add_note(conn: sqlite3.Connection, todo_id: int, content: str, author: str) -> int:
    """Add a note to a task. Notes are append-only."""
    cursor = conn.execute(
        "INSERT INTO task_notes (todo_id, content, author) VALUES (?, ?, ?)",
        (todo_id, content, author)
    )
    conn.commit()
    return cursor.lastrowid

def list_notes(conn: sqlite3.Connection, todo_id: int) -> list[dict]:
    """List notes for a task, ordered newest first."""
    cursor = conn.execute(
        "SELECT * FROM task_notes WHERE todo_id = ? ORDER BY created_at DESC",
        (todo_id,)
    )
    return [dict(row) for row in cursor.fetchall()]
```

### Pattern 6: Claude Tool Definitions
**What:** Add new tools to TOOLS list in query/engine.py with input_schema and execute in _execute_tool
**When to use:** Extending agent capabilities with new actions
**Example:**
```python
# Source: Existing engine.py pattern + Anthropic tool use docs
TOOLS = [
    # ... existing tools
    {
        "name": "update_todo",
        "description": "Update a task's title and/or priority. Use this when the user asks to change, edit, or update a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "The ID of the todo to update"},
                "title": {"type": "string", "description": "New title (optional)"},
                "priority": {"type": "string", "enum": ["high", "medium", "low"], "description": "New priority (optional)"}
            },
            "required": ["id"]
        }
    },
    {
        "name": "delete_todo",
        "description": "Delete a task. IMPORTANT: You must confirm with the user before executing this action.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "The ID of the todo to delete"}
            },
            "required": ["id"]
        }
    },
    {
        "name": "add_note",
        "description": "Add a timestamped note to a task. Use this when the user asks to add a comment or note to a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "todo_id": {"type": "integer", "description": "The ID of the todo to add a note to"},
                "content": {"type": "string", "description": "The note content"}
            },
            "required": ["todo_id", "content"]
        }
    },
    {
        "name": "get_todo_detail",
        "description": "Get full details for a task including notes, source provenance, and dates.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer", "description": "The ID of the todo to retrieve"}
            },
            "required": ["id"]
        }
    }
]

def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
    # ... existing tools
    elif tool_name == "update_todo":
        todo_id = tool_input["id"]
        title = tool_input.get("title")
        priority = tool_input.get("priority")
        success = update_todo(self.conn, todo_id, title=title, priority=priority)
        return json.dumps({"success": success, "id": todo_id})
    
    elif tool_name == "delete_todo":
        # NOTE: Confirmation happens in conversation flow - Claude asks before calling this tool
        todo_id = tool_input["id"]
        success = delete_todo(self.conn, todo_id)
        return json.dumps({"success": success, "id": todo_id})
    
    elif tool_name == "add_note":
        todo_id = tool_input["todo_id"]
        content = tool_input["content"]
        note_id = add_note(self.conn, todo_id, content, author="ai")
        return json.dumps({"success": True, "note_id": note_id})
    
    elif tool_name == "get_todo_detail":
        todo_id = tool_input["id"]
        todo = get_todo_by_id(self.conn, todo_id)
        if not todo:
            return json.dumps({"error": "Task not found"})
        notes = list_notes(self.conn, todo_id)
        return json.dumps({"todo": dict(todo), "notes": [dict(n) for n in notes]})
```

### Pattern 7: Gmail/Google Docs URL Construction
**What:** Construct clickable URLs from stored source_doc_id for Gmail messages and Google Docs
**When to use:** Source provenance display in detail panel
**Example:**
```python
# Source: Gmail/Docs URL patterns (verified 2026)
def get_source_url(task: dict) -> str | None:
    """Construct source URL based on task source type."""
    if task['source'] != 'ai' or not task['source_doc_id']:
        return None
    
    # Gmail message: https://mail.google.com/mail/u/0/#inbox/message_id
    # Google Doc: https://docs.google.com/document/d/doc_id/edit
    
    # Determine source type from source_ref or heuristic
    if task['source_ref'] and task['source_ref'].startswith('msg:'):
        # Gmail message
        msg_id = task['source_doc_id']
        return f"https://mail.google.com/mail/u/0/#inbox/{msg_id}"
    elif task['source_ref'] and task['source_ref'].startswith('doc:'):
        # Google Doc
        doc_id = task['source_doc_id']
        return f"https://docs.google.com/document/d/{doc_id}/edit"
    else:
        return None

# In detail panel:
source_url = get_source_url(task)
if source_url:
    st.markdown(f"[:robot_face: AI-extracted]({source_url}) from email/doc", unsafe_allow_html=True)
```

### Anti-Patterns to Avoid
- **Nested columns beyond 1 level:** Streamlit docs warn against nesting columns more than once — makes layout brittle
- **Forms without submit button:** Every st.form must contain a st.form_submit_button
- **Callbacks on widgets inside forms:** Only form_submit_button can have a callback inside a form
- **Modifying notes after creation:** Violates append-only constraint; creates audit trail issues
- **Deleting without confirmation:** Anthropic best practices require confirmation for destructive actions

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Schema versioning | Custom migration script runner | PRAGMA user_version + if/elif version checks | Built into SQLite; no dependencies; simple for small projects |
| Confirmation dialogs | Custom modal logic | Claude conversation flow + Anthropic tool use patterns | Claude naturally asks before destructive actions; st.dialog for UI-based confirmation if needed |
| Timestamped records | Manual timestamp fields | DEFAULT (strftime('%s', 'now')) in schema | SQLite handles it; consistent; can't be forgotten |
| Task selection state | Custom query params | st.session_state | Streamlit's built-in state management; persists across reruns |

**Key insight:** SQLite has built-in migration support via PRAGMA user_version. Claude has built-in confirmation patterns for destructive actions. Streamlit has built-in state management. Don't reinvent these — use them.

## Common Pitfalls

### Pitfall 1: Forgetting to Initialize Session State Keys
**What goes wrong:** KeyError when accessing st.session_state["selected_task_id"] on first load or direct URL navigation
**Why it happens:** Streamlit resets session state when navigating to a page via URL or first load
**How to avoid:** Initialize session state keys at top of page function with default values
**Warning signs:** KeyError in logs, blank page on first load, errors when sharing URLs
**Prevention:**
```python
def tasks_page():
    # Initialize session state defaults
    if "selected_task_id" not in st.session_state:
        st.session_state.selected_task_id = None
    if "task_filter" not in st.session_state:
        st.session_state.task_filter = "pending"
    # ... rest of page
```

### Pitfall 2: Not Calling st.rerun() After Database Updates
**What goes wrong:** UI shows stale data after saving edits or adding notes
**Why it happens:** Streamlit caches rendered output; database changes don't automatically trigger refresh
**How to avoid:** Call st.rerun() after any database mutation operation
**Warning signs:** User edits save but UI doesn't update; notes don't appear immediately after adding
**Prevention:**
```python
if st.form_submit_button("Save") and new_title:
    update_todo(conn, task_id, title=new_title, priority=new_priority)
    st.rerun()  # Force refresh to show new values
```

### Pitfall 3: Ignoring Foreign Key Constraints
**What goes wrong:** Orphaned notes when tasks are deleted; database integrity issues
**Why it happens:** SQLite foreign keys are off by default in some configurations
**How to avoid:** Use ON DELETE CASCADE in foreign key definition; verify with PRAGMA foreign_keys
**Warning signs:** Notes remain in DB after task deleted; count mismatches
**Prevention:**
```sql
CREATE TABLE task_notes (
    ...
    FOREIGN KEY (todo_id) REFERENCES todos(id) ON DELETE CASCADE
);
```

### Pitfall 4: Missing Migration Path for Existing Databases
**What goes wrong:** Production databases have version 0, new code expects version 2 schema
**Why it happens:** Migration logic only runs on new databases, not existing ones
**How to avoid:** Migration logic checks current version and applies incremental migrations
**Warning signs:** Column not found errors on existing DBs; works on fresh installs only
**Prevention:** Use if current_version < N pattern in init_schema to apply migrations incrementally

### Pitfall 5: Hardcoding Column Widths for Responsive Design
**What goes wrong:** Side-panel layout breaks on narrow screens or different resolutions
**Why it happens:** Fixed pixel widths don't adapt; Streamlit columns use proportional widths
**How to avoid:** Use proportional values like [0.4, 0.6] instead of pixel widths
**Warning signs:** Layout looks good on dev machine, breaks for users with different screen sizes
**Prevention:**
```python
# Good: proportional widths
list_col, detail_col = st.columns([0.4, 0.6], gap="medium")

# Bad: pixel widths (Streamlit doesn't support this)
# list_col, detail_col = st.columns([400, 600])
```

### Pitfall 6: Claude Confirmation Not Enforced in Tool Execution
**What goes wrong:** Claude deletes tasks without asking user first
**Why it happens:** Tool description says "confirm" but execution doesn't enforce it
**How to avoid:** Tool description must clearly state confirmation requirement; rely on Claude's training to ask first
**Warning signs:** Tasks deleted unexpectedly; user complaints about data loss
**Prevention:**
```python
{
    "name": "delete_todo",
    "description": "Delete a task. IMPORTANT: You MUST confirm with the user before executing this action. Ask 'Are you sure you want to delete task X?' and wait for confirmation.",
    # ...
}
```

## Code Examples

Verified patterns from official sources:

### Creating Clickable Source Links That Open in New Tab
```python
# Source: Standard HTML/Markdown pattern
def render_source_provenance(task: dict):
    """Render source badge and link in detail panel."""
    if task['source'] == 'user':
        st.caption(f":material/person: User-created on {humanize.naturaldate(datetime.fromtimestamp(task['created_at']))}")
    else:  # AI-extracted
        source_url = get_source_url(task)
        if source_url:
            # Use HTML target="_blank" to open in new tab
            st.markdown(
                f"<a href='{source_url}' target='_blank' rel='noopener noreferrer'>"
                f":robot_face: AI-extracted from source</a>",
                unsafe_allow_html=True
            )
        else:
            st.caption(":robot_face: AI-extracted (source unavailable)")
```

### Rendering Notes with Author Attribution
```python
# Source: Existing home.py pattern for task display
def render_notes_section(conn: sqlite3.Connection, todo_id: int):
    """Render notes section in detail panel."""
    st.subheader("Notes")
    
    notes = list_notes(conn, todo_id)
    
    if notes:
        for note in notes:
            timestamp = datetime.fromtimestamp(note['created_at'])
            author_label = "You" if note['author'] == 'user' else "Rosie"
            
            with st.container(border=True):
                st.caption(f"{author_label} • {humanize.naturaltime(timestamp)}")
                st.write(note['content'])
    else:
        st.info("No notes yet. Add one below.")
    
    # Add note form at bottom
    with st.form("add_note_form", clear_on_submit=True):
        note_content = st.text_area("Add a note", label_visibility="collapsed", placeholder="Type your note...")
        if st.form_submit_button("Add Note") and note_content:
            add_note(conn, todo_id, note_content, author="user")
            st.rerun()
```

### Handling Missing Source Documents Gracefully
```python
# Source: Error handling best practice
def get_source_url(task: dict) -> str | None:
    """Construct source URL, returning None if source data incomplete."""
    if task['source'] != 'ai':
        return None
    
    if not task.get('source_doc_id'):
        # Source doc ID missing - task may have been created before provenance tracking
        return None
    
    # Construct URL based on source_ref hint
    source_ref = task.get('source_ref', '')
    if 'email' in source_ref.lower() or source_ref.startswith('msg:'):
        return f"https://mail.google.com/mail/u/0/#inbox/{task['source_doc_id']}"
    elif 'doc' in source_ref.lower() or source_ref.startswith('doc:'):
        return f"https://docs.google.com/document/d/{task['source_doc_id']}/edit"
    else:
        # Unknown source type - log and return None
        logger.warning("unknown_source_type", source_ref=source_ref, task_id=task['id'])
        return None
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| st.experimental_rerun() | st.rerun() | Streamlit 1.27+ | API stabilized; no breaking change |
| Nesting st.form for validation | Single form with conditional logic | 2024-2025 | Streamlit forms don't nest; use session state for multi-step |
| Custom tab implementation | st.tabs with on_change | Streamlit 1.56 (2026) | Dynamic containers with programmatic control |
| Manual foreign key enforcement | ON DELETE CASCADE in schema | SQLite 3.6.19+ (always available) | Automatic cleanup; fewer bugs |

**Deprecated/outdated:**
- `st.experimental_dialog`: Now `st.dialog` (stable API as of Streamlit 1.40+)
- Manual confirmation dialogs for Claude: Claude 2026 guidance emphasizes built-in confirmation in tool descriptions rather than custom UI logic

## Open Questions

1. **Notes ordering preference**
   - What we know: Can order by created_at ASC or DESC
   - What's unclear: User preference for chronological (oldest first) vs reverse-chronological (newest first)
   - Recommendation: Default to newest first (DESC) like chat/comment UIs; user can request change if needed

2. **Column width split for side-panel**
   - What we know: st.columns accepts proportional values; 0.4/0.6 or 0.5/0.5 common
   - What's unclear: Optimal width for task list vs detail panel on various screen sizes
   - Recommendation: Start with [0.4, 0.6] (list, detail); iterate based on task title lengths and detail content density

3. **Error handling for deleted source documents**
   - What we know: Gmail messages can be deleted, Google Docs can be trashed
   - What's unclear: Whether to show broken link, hide link, or show "source unavailable" message
   - Recommendation: Show "source unavailable" caption if URL construction fails or source_doc_id missing; prevents broken links

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2+ |
| Config file | pyproject.toml ([tool.pytest.ini_options]) |
| Quick run command | `pytest tests/test_storage.py -x` |
| Full suite command | `pytest tests/ -v` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TASK-01 | Side-panel layout renders with filter tabs | unit | `pytest tests/test_tasks_ui.py::test_side_panel_layout -x` | ❌ Wave 0 |
| TASK-01 | Filter tabs filter task list correctly | unit | `pytest tests/test_tasks_ui.py::test_filter_tabs -x` | ❌ Wave 0 |
| TASK-02 | Detail view shows task fields when selected | unit | `pytest tests/test_tasks_ui.py::test_detail_view_display -x` | ❌ Wave 0 |
| TASK-02 | Save button updates task title/priority | integration | `pytest tests/test_tasks_ui.py::test_edit_task_form -x` | ❌ Wave 0 |
| TASK-03 | Add note creates timestamped entry in DB | unit | `pytest tests/test_storage.py::test_add_note -x` | ❌ Wave 0 |
| TASK-03 | Notes display in detail view with author attribution | unit | `pytest tests/test_tasks_ui.py::test_notes_display -x` | ❌ Wave 0 |
| TASK-04 | Source provenance badge displays correctly | unit | `pytest tests/test_tasks_ui.py::test_source_provenance -x` | ❌ Wave 0 |
| TASK-04 | Source URL construction for Gmail/Docs | unit | `pytest tests/test_storage.py::test_get_source_url -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_storage.py -x` (< 5 seconds - DB operations only)
- **Per wave merge:** `pytest tests/ -v --cov=src/local_agent` (< 30 seconds - full suite with coverage)
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_storage.py::test_add_note` — covers TASK-03 (note creation)
- [ ] `tests/test_storage.py::test_list_notes` — covers TASK-03 (note retrieval)
- [ ] `tests/test_storage.py::test_update_todo` — covers TASK-02 (update function)
- [ ] `tests/test_storage.py::test_get_todo_by_id` — covers TASK-02, TASK-04 (detail retrieval)
- [ ] `tests/test_storage.py::test_get_source_url` — covers TASK-04 (URL construction)
- [ ] `tests/test_storage.py::test_schema_migration_v2` — covers migration from v1 to v2 (task_notes table)
- [ ] `tests/test_tasks_ui.py` — NEW FILE: covers UI rendering, forms, session state (TASK-01, TASK-02, TASK-03, TASK-04)
- [ ] Framework already present: pytest in pyproject.toml with [tool.pytest.ini_options]
- [ ] Existing conftest.py provides db_conn fixture — extend with note fixtures if needed

## Sources

### Primary (HIGH confidence)
- [Streamlit st.columns documentation](https://docs.streamlit.io/develop/api-reference/layout/st.columns) - layout patterns
- [Streamlit st.tabs documentation](https://docs.streamlit.io/develop/api-reference/layout/st.tabs) - filter tab implementation
- [Streamlit st.form documentation](https://docs.streamlit.io/develop/api-reference/execution-flow/st.form) - editable fields with save button
- [Streamlit st.dialog documentation](https://docs.streamlit.io/develop/api-reference/execution-flow/st.dialog) - confirmation dialogs
- [Streamlit st.rerun documentation](https://docs.streamlit.io/develop/api-reference/execution-flow/st.rerun) - UI refresh after DB updates
- [Streamlit 2026 release notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026) - dynamic containers, on_change, gap/size values
- [Anthropic Claude tool use documentation](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) - tool definitions
- [Anthropic Claude best practices](https://www.anthropic.com/engineering/claude-code-best-practices) - confirmation patterns for destructive actions
- Existing codebase files: src/local_agent/pages/tasks.py, src/local_agent/storage/models.py, src/local_agent/storage/database.py, src/local_agent/query/engine.py (all read 2026-04-06)

### Secondary (MEDIUM confidence)
- [SQLite migrations with PRAGMA user_version](https://eskerda.com/sqlite-schema-migrations-python/) - migration pattern (2024 blog post, verified still current 2026)
- [Event sourcing with SQLite](https://www.sqliteforum.com/p/event-sourcing-with-sqlite) - append-only table design (SQLite Forum 2026)
- [Track timestamped changes to SQLite table](https://til.simonwillison.net/sqlite/track-timestamped-changes-to-a-table) - timestamped audit trail pattern (Simon Willison TIL)
- [How to Build Streamlit Layouts with st.columns](https://docs.kanaries.net/topics/Streamlit/streamlit-columns) - column layout examples

### Tertiary (LOW confidence)
- None flagged — all findings verified with official docs or existing codebase

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All libraries already in use, versions verified
- Architecture: HIGH - Patterns verified against official Streamlit docs and existing codebase
- Pitfalls: HIGH - Based on official docs, established patterns, and existing Phase 5 learnings
- Validation: HIGH - Pytest already configured, fixtures exist, test structure established

**Research date:** 2026-04-06
**Valid until:** 2026-05-06 (30 days - stable domain, Streamlit/SQLite mature)
