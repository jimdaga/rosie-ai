# Todo List Feature — Design Spec

## Overview

Add a todo list to Rosie that supports three creation paths: user adds via chat, user adds via sidebar button, and AI auto-extracts action items from newly indexed meeting notes. Todos display in the sidebar with priority and source indicators.

## Data Model

New `todos` table in the existing SQLite database (`emails.db`):

```sql
CREATE TABLE IF NOT EXISTS todos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'done')),
    priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('high', 'medium', 'low')),
    source TEXT NOT NULL CHECK (source IN ('user', 'ai')),
    source_ref TEXT,          -- doc title or meeting name (nullable)
    source_doc_id TEXT,       -- Google Doc ID for linking back (nullable)
    created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
    completed_at INTEGER      -- set when status changes to 'done'
);

CREATE INDEX IF NOT EXISTS idx_todos_status ON todos(status, priority);
```

## Components

### 1. Storage Layer

**File:** `src/local_agent/storage/models.py` (extend existing)

Functions:

- `create_todo(conn, title, source, priority='medium', source_ref=None, source_doc_id=None) -> int`
  - Inserts a new todo, returns the new row ID.

- `list_todos(conn, status=None, source=None) -> list[dict]`
  - Returns todos ordered by: status (pending first), then priority (high > medium > low), then created_at desc.
  - Optional filters for status and source.

- `update_todo_status(conn, todo_id, status) -> bool`
  - Sets status to 'pending' or 'done'. If 'done', sets completed_at to now. If 'pending', clears completed_at.
  - Returns True if a row was updated, False if todo_id not found.

- `delete_todo(conn, todo_id) -> bool`
  - Deletes a todo by ID. Returns True if deleted.

- `get_todo_counts(conn) -> dict`
  - Returns `{'pending': N, 'done': N}` for sidebar badge.

### 2. AI Action Item Extraction

**File:** `src/local_agent/indexing/action_items.py` (new)

Extracts action items from Google Doc text using Claude Haiku via Vertex AI.

```python
def extract_action_items(doc_text: str, doc_title: str, doc_id: str, conn, client) -> int:
    """Extract action items from a document and save as todos.

    Args:
        doc_text: Full text of the Google Doc
        doc_title: Document title (for source_ref)
        doc_id: Google Doc ID (for source_doc_id)
        conn: SQLite connection
        client: AnthropicVertex client

    Returns:
        Number of action items extracted
    """
```

**Prompt strategy:** Send the doc text to Claude Haiku with a system prompt:

```
You extract action items from meeting notes. Return a JSON array of objects
with "title" (concise task description, 10 words max) and "priority"
("high", "medium", or "low"). Only include items assigned to or volunteered
by the user (the document owner). If no action items are found, return [].
Return ONLY valid JSON, no other text.
```

**Integration point:** Called from `index_gemini_docs()` in `orchestrator.py` when a new doc is successfully fetched and indexed. Track which doc IDs have been processed in a new `processed_docs` table to avoid re-extraction on re-index:

```sql
CREATE TABLE IF NOT EXISTS processed_docs (
    doc_id TEXT PRIMARY KEY,
    processed_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
);
```

Check before extracting:
```python
if not doc_already_processed(conn, doc_id):
    extract_action_items(doc_text, doc_title, doc_id, conn, client)
    mark_doc_processed(conn, doc_id)
```

### 3. Chat Integration — Tool Use

**File:** `src/local_agent/query/engine.py` (modify)

Convert `QueryEngine.query()` from simple RAG to Claude tool_use. Claude receives three tools:

```python
tools = [
    {
        "name": "search_knowledge",
        "description": "Search the knowledge base (emails, meeting notes) for information.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"}
            },
            "required": ["query"]
        }
    },
    {
        "name": "add_todo",
        "description": "Add a task to the user's todo list.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Task description"},
                "priority": {"type": "string", "enum": ["high", "medium", "low"], "description": "Task priority (default: medium)"}
            },
            "required": ["title"]
        }
    },
    {
        "name": "list_todos",
        "description": "List the user's current todos. Can filter by status or source.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["pending", "done"], "description": "Filter by status"},
                "source": {"type": "string", "enum": ["user", "ai"], "description": "Filter by source"}
            }
        }
    },
    {
        "name": "complete_todo",
        "description": "Mark a todo as done by its ID.",
        "input_schema": {
            "type": "object",
            "properties": {
                "todo_id": {"type": "integer", "description": "ID of the todo to complete"}
            },
            "required": ["todo_id"]
        }
    }
]
```

**Flow change:** Instead of always doing RAG retrieval, Claude decides which tool(s) to call. The query method handles the tool_use response loop:

1. Send user message + tools to Claude
2. If Claude returns tool_use blocks, execute each tool
3. Send tool results back to Claude
4. Claude generates final text response
5. Stream the final response to the user

The `search_knowledge` tool replaces the current hardcoded RAG retrieval, making the existing chat behavior a tool choice rather than the only path.

**Important:** The `query()` method currently returns a generator for streaming. The tool_use flow needs a two-phase approach: first a non-streaming call to get tool decisions, then a streaming call for the final response. If Claude doesn't use any tools (direct response), stream immediately.

### 4. Streamlit UI

**File:** `src/local_agent/app.py` (modify sidebar section)

**Sidebar layout:**

```
Knowledge Base
──────────────
Indexed Chunks: 1912
Last synced: 8 minutes ago
[Sync Now]

Tasks (3 pending)
──────────────
☐ Fix auth bug              high
☐ Review PR #42             med   🤖
☐ Update docs               low   🤖

[View All Tasks]
──────────────
[text input] [Add]
```

**Implementation details:**

- New sidebar section below "Sync Now" button, separated by `st.divider()`
- `st.subheader("Tasks (N pending)")` with count from `get_todo_counts()`
- Show top 5 pending todos, each as a row with:
  - `st.checkbox()` for marking done (key=todo id)
  - Title text
  - Priority as colored text or badge (high=red, medium=yellow, low=gray)
  - 🤖 suffix if `source == 'ai'`
- "View All Tasks" as `st.expander` showing all todos (pending + done)
  - Done items shown with strikethrough styling
  - Delete button per item
- Text input + "Add" button at bottom for quick-add (source='user', priority='medium')

**State management:** Use `st.session_state` for the text input. When a todo is added or status changes, call `st.rerun()` to refresh the sidebar.

## What's NOT Included (v1)

- Due dates
- Todoist integration
- Notifications or reminders
- Drag-and-drop reordering
- Editing todo text after creation
- Multiple todo lists or categories
- Assigning todos to other people

## Dependencies

- Existing: SQLite, Streamlit, AnthropicVertex (Haiku for extraction)
- No new pip packages required

## Testing Strategy

- Unit tests for CRUD operations in models.py
- Unit tests for action item extraction (mock Claude response)
- Integration test for tool_use flow in QueryEngine (mock Claude)
- Manual verification of sidebar UI
