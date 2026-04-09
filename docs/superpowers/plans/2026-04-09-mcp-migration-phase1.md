# MCP Migration Phase 1: Rosie Tools MCP Server

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extract Rosie's existing tools from the inline query engine into a local MCP server, and convert the query engine into an MCP client. Everything works exactly as before, just restructured.

**Architecture:** The query engine stops defining and executing tools inline. Instead, it connects to the Rosie Tools MCP server via stdio, discovers tools, sends them to Claude, and routes `tool_use` calls back to the MCP server. The Rosie Tools server wraps the existing `storage/models.py` and `embeddings/vectorstore.py` code with the Python MCP SDK's `FastMCP` decorator API.

**Tech Stack:** Python MCP SDK (`mcp` package), FastMCP for server, `ClientSession`/`stdio_client` for client, AnthropicVertex for Claude, existing SQLite + ChromaDB.

**Spec:** `docs/superpowers/specs/2026-04-09-mcp-migration-design.md`

---

## File Structure

| Action | File | Responsibility |
|--------|------|----------------|
| Create | `src/local_agent/mcp/__init__.py` | Package init |
| Create | `src/local_agent/mcp/rosie_server.py` | MCP server exposing todos, notes, RAG search, daily summary |
| Create | `src/local_agent/mcp/client.py` | MCP client that connects to N servers, discovers tools, routes calls |
| Create | `src/local_agent/mcp/config.py` | Load MCP server config from JSON |
| Modify | `src/local_agent/query/engine.py` | Replace inline tools/execution with MCP client |
| Modify | `src/local_agent/resources.py` | Initialize MCP client instead of passing services to query engine |
| Modify | `src/local_agent/pages/chat.py` | Adapt to async MCP client if needed |
| Modify | `pyproject.toml` | Add `mcp` dependency |
| Create | `tests/test_mcp_rosie_server.py` | Tests for the Rosie MCP server tools |
| Create | `tests/test_mcp_client.py` | Tests for the MCP client tool discovery and routing |
| Create | `~/.local-agent/mcp_servers.json` | Default MCP server configuration |

---

### Task 1: Add MCP SDK Dependency

**Files:**
- Modify: `pyproject.toml`

- [ ] **Step 1: Add mcp dependency to pyproject.toml**

In `pyproject.toml`, add `"mcp"` to the `dependencies` list:

```toml
dependencies = [
    "google-api-python-client",
    "google-auth-oauthlib",
    "tenacity",
    "structlog",
    "python-dotenv",
    "beautifulsoup4",
    "lxml",
    "chromadb",
    "sentence-transformers",
    "anthropic[vertex]",
    "rich",
    "streamlit",
    "humanize",
    "watchdog>=6.0.0",
    "mcp",
]
```

- [ ] **Step 2: Install the dependency**

Run: `uv sync` or `.venv/bin/pip install mcp`

Expected: installs successfully, `python -c "import mcp; print('ok')"` prints `ok`.

- [ ] **Step 3: Commit**

```bash
git add pyproject.toml uv.lock
git commit -m "chore: add mcp python sdk dependency"
```

---

### Task 2: Create Rosie Tools MCP Server — Todo Tools

**Files:**
- Create: `src/local_agent/mcp/__init__.py`
- Create: `src/local_agent/mcp/rosie_server.py`
- Create: `tests/test_mcp_rosie_server.py`

- [ ] **Step 1: Write failing tests for todo MCP tools**

Create `tests/test_mcp_rosie_server.py`:

```python
"""Tests for Rosie Tools MCP server."""
import json
import pytest
from unittest.mock import MagicMock, patch
from mcp.server.fastmcp import FastMCP

from local_agent.mcp.rosie_server import create_server


@pytest.fixture
def db(tmp_path):
    """Create a test SQLite database with schema."""
    import sqlite3
    from local_agent.storage.database import init_schema
    conn = sqlite3.connect(str(tmp_path / "test.db"))
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    return conn


@pytest.fixture
def server(db):
    """Create a Rosie MCP server with test database."""
    mock_vector_store = MagicMock()
    mock_vector_store.query.return_value = {
        'documents': [], 'metadatas': [], 'distances': [], 'ids': []
    }
    return create_server(db, mock_vector_store)


class TestTodoTools:
    @pytest.mark.asyncio
    async def test_add_todo(self, server, db):
        """add_todo tool creates a task and returns its ID."""
        result = await server.call_tool("add_todo", {"title": "Test task", "priority": "high"})
        parsed = json.loads(result[0].text)
        assert parsed["success"] is True
        assert parsed["id"] == 1
        assert parsed["title"] == "Test task"
        assert parsed["priority"] == "high"

    @pytest.mark.asyncio
    async def test_add_todo_default_priority(self, server, db):
        """add_todo defaults to medium priority."""
        result = await server.call_tool("add_todo", {"title": "Default task"})
        parsed = json.loads(result[0].text)
        assert parsed["priority"] == "medium"

    @pytest.mark.asyncio
    async def test_list_todos_empty(self, server, db):
        """list_todos_tool returns empty list when no tasks exist."""
        result = await server.call_tool("list_todos_tool", {})
        parsed = json.loads(result[0].text)
        assert parsed == []

    @pytest.mark.asyncio
    async def test_list_todos_with_items(self, server, db):
        """list_todos_tool returns created tasks."""
        await server.call_tool("add_todo", {"title": "Task 1", "priority": "high"})
        await server.call_tool("add_todo", {"title": "Task 2", "priority": "low"})
        result = await server.call_tool("list_todos_tool", {})
        parsed = json.loads(result[0].text)
        assert len(parsed) == 2

    @pytest.mark.asyncio
    async def test_complete_todo(self, server, db):
        """complete_todo marks a task as done."""
        add_result = await server.call_tool("add_todo", {"title": "Finish this"})
        todo_id = json.loads(add_result[0].text)["id"]
        result = await server.call_tool("complete_todo", {"id": todo_id})
        parsed = json.loads(result[0].text)
        assert parsed["success"] is True

    @pytest.mark.asyncio
    async def test_complete_todo_nonexistent(self, server, db):
        """complete_todo returns failure for missing task."""
        result = await server.call_tool("complete_todo", {"id": 999})
        parsed = json.loads(result[0].text)
        assert parsed["success"] is False

    @pytest.mark.asyncio
    async def test_update_todo(self, server, db):
        """update_todo_tool changes title and priority."""
        add_result = await server.call_tool("add_todo", {"title": "Old title"})
        todo_id = json.loads(add_result[0].text)["id"]
        result = await server.call_tool("update_todo_tool", {"id": todo_id, "title": "New title", "priority": "high"})
        parsed = json.loads(result[0].text)
        assert parsed["success"] is True

    @pytest.mark.asyncio
    async def test_delete_todo(self, server, db):
        """delete_todo_tool removes a task."""
        add_result = await server.call_tool("add_todo", {"title": "Delete me"})
        todo_id = json.loads(add_result[0].text)["id"]
        result = await server.call_tool("delete_todo_tool", {"id": todo_id})
        parsed = json.loads(result[0].text)
        assert parsed["success"] is True

    @pytest.mark.asyncio
    async def test_add_note(self, server, db):
        """add_note_tool attaches a note to a task."""
        add_result = await server.call_tool("add_todo", {"title": "Note target"})
        todo_id = json.loads(add_result[0].text)["id"]
        result = await server.call_tool("add_note_tool", {"todo_id": todo_id, "content": "My note"})
        parsed = json.loads(result[0].text)
        assert parsed["success"] is True

    @pytest.mark.asyncio
    async def test_get_todo_detail(self, server, db):
        """get_todo_detail returns task with notes."""
        add_result = await server.call_tool("add_todo", {"title": "Detailed task"})
        todo_id = json.loads(add_result[0].text)["id"]
        await server.call_tool("add_note", {"todo_id": todo_id, "content": "A note"})
        result = await server.call_tool("get_todo_detail", {"id": todo_id})
        parsed = json.loads(result[0].text)
        assert parsed["todo"]["title"] == "Detailed task"
        assert len(parsed["notes"]) == 1
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_mcp_rosie_server.py -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'local_agent.mcp'`

- [ ] **Step 3: Create the MCP package and server with todo tools**

Create `src/local_agent/mcp/__init__.py` (empty file).

Create `src/local_agent/mcp/rosie_server.py`:

```python
"""Rosie Tools MCP server — exposes todos, notes, and RAG search as MCP tools."""
import json
from datetime import datetime, timedelta
from mcp.server.fastmcp import FastMCP


def create_server(conn, vector_store):
    """Create and configure the Rosie MCP server.

    Args:
        conn: SQLite connection for todo operations
        vector_store: VectorStore instance for RAG search

    Returns:
        Configured FastMCP server instance
    """
    from local_agent.storage.models import (
        create_todo, list_todos, update_todo_status, delete_todo,
        update_todo, add_note, list_notes, get_todo_by_id, get_source_url,
    )

    mcp = FastMCP("rosie-tools")

    @mcp.tool()
    def add_todo(title: str, priority: str = "medium") -> str:
        """Add a new task to the user's todo list.

        Args:
            title: The task description or title
            priority: Priority level — high, medium, or low (default: medium)
        """
        todo_id = create_todo(conn, title=title, source="user", priority=priority)
        return json.dumps({"success": True, "id": todo_id, "title": title, "priority": priority})

    @mcp.tool()
    def list_todos_tool(status: str = "") -> str:
        """List the user's current todos.

        Args:
            status: Filter by status — pending or done (empty string for all)
        """
        filter_status = status if status else None
        todos = list_todos(conn, status=filter_status)
        return json.dumps([dict(todo) for todo in todos])

    @mcp.tool()
    def complete_todo(id: int) -> str:
        """Mark a todo as completed.

        Args:
            id: The ID of the todo to complete
        """
        success = update_todo_status(conn, id, "done")
        if success:
            return json.dumps({"success": True, "id": id})
        return json.dumps({"success": False, "error": f"Todo {id} not found"})

    @mcp.tool()
    def update_todo_tool(id: int, title: str = "", priority: str = "") -> str:
        """Update a task's title and/or priority.

        Args:
            id: The ID of the todo to update
            title: New title for the task (empty string to keep current)
            priority: New priority — high, medium, or low (empty string to keep current)
        """
        update_title = title if title else None
        update_priority = priority if priority else None
        success = update_todo(conn, id, title=update_title, priority=update_priority)
        return json.dumps({"success": success, "id": id})

    @mcp.tool()
    def delete_todo_tool(id: int) -> str:
        """Delete a task permanently. Confirm with the user before calling this.

        Args:
            id: The ID of the todo to delete
        """
        success = delete_todo(conn, id)
        return json.dumps({"success": success, "id": id})

    @mcp.tool()
    def add_note_tool(todo_id: int, content: str) -> str:
        """Add a timestamped note to a task.

        Args:
            todo_id: The ID of the todo to add a note to
            content: The note content
        """
        note_id = add_note(conn, todo_id, content, author="ai")
        return json.dumps({"success": True, "note_id": note_id})

    @mcp.tool()
    def get_todo_detail(id: int) -> str:
        """Get full details for a specific task including notes, source provenance, and dates.

        Args:
            id: The ID of the todo to retrieve
        """
        todo = get_todo_by_id(conn, id)
        if todo is None:
            return json.dumps({"error": "Task not found"})
        notes = list_notes(conn, id)
        source_url = get_source_url(todo)
        return json.dumps({
            "todo": dict(todo),
            "notes": [dict(n) for n in notes],
            "source_url": source_url,
        })

    @mcp.tool()
    def search_knowledge(query: str, time_filter: str = "") -> str:
        """Search the knowledge base (emails and meeting notes) for information.

        Use this for broad semantic queries across historical data.
        Use time_filter when the user mentions a time frame.

        Args:
            query: The search query to find relevant information
            time_filter: Filter by recency — today, yesterday, this_week, this_month (empty for all)
        """
        where = None
        if time_filter:
            where = _build_time_filter(time_filter)

        results = vector_store.query(query, n_results=10, where=where)

        if not results['documents']:
            if time_filter:
                return f"No results found for time filter '{time_filter}'. Try a broader search without the time filter."
            return "No relevant information found in the knowledge base."

        return _format_context(results)

    @mcp.tool()
    def daily_summary() -> str:
        """Get pending tasks for a daily briefing."""
        pending = list_todos(conn, status="pending")
        task_list = [{"id": t["id"], "title": t["title"], "priority": t["priority"]} for t in pending[:10]]
        return json.dumps({"pending_tasks": task_list})

    return mcp


def _build_time_filter(time_filter: str) -> dict | None:
    """Convert a time_filter string into a ChromaDB where clause."""
    now = datetime.now()

    if time_filter == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    elif time_filter == "yesterday":
        start = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    elif time_filter == "this_week":
        start = now - timedelta(days=7)
    elif time_filter == "this_month":
        start = now - timedelta(days=30)
    else:
        return None

    return {"date": {"$gte": str(int(start.timestamp()))}}


def _format_context(results: dict) -> str:
    """Format retrieval results into numbered context entries."""
    context_parts = []

    for i, (doc, metadata) in enumerate(zip(results['documents'], results['metadatas']), start=1):
        source_type = metadata.get('source_type', 'unknown')

        if source_type == 'email':
            subject = metadata.get('subject', 'No Subject')
            date = metadata.get('date', 'Unknown Date')
            source_line = f'[{i}] Email: "{subject}" ({date})'
        elif source_type in ('gdoc_summary', 'gdoc_transcript'):
            title = metadata.get('doc_title', 'Untitled Document')
            label = "Transcript" if source_type == 'gdoc_transcript' else "Doc"
            source_line = f'[{i}] {label}: "{title}"'
        else:
            source_line = f'[{i}] Unknown Source'

        context_parts.append(f"{source_line}\n{doc}\n")

    return "\n".join(context_parts)
```

Note: The MCP SDK's `FastMCP.call_tool()` method expects tool names to match the Python function names. We use `list_todos_tool`, `update_todo_tool`, `delete_todo_tool`, and `add_note_tool` as function names to avoid shadowing the imported model functions. The MCP tool names will be these function names.

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_mcp_rosie_server.py -v`

Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/local_agent/mcp/ tests/test_mcp_rosie_server.py
git commit -m "feat: create Rosie Tools MCP server with todo and search tools"
```

---

### Task 3: Create MCP Client — Multi-Server Connection and Tool Discovery

**Files:**
- Create: `src/local_agent/mcp/config.py`
- Create: `src/local_agent/mcp/client.py`
- Create: `tests/test_mcp_client.py`

- [ ] **Step 1: Write failing tests for MCP config loading**

Create `tests/test_mcp_client.py`:

```python
"""Tests for MCP client — config loading, tool discovery, and routing."""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from local_agent.mcp.config import load_mcp_config, get_default_config


class TestMCPConfig:
    def test_load_config_from_file(self, tmp_path):
        """Loads server config from JSON file."""
        config = {
            "rosie-tools": {
                "command": "python",
                "args": ["-m", "local_agent.mcp.rosie_server"],
                "env": {}
            }
        }
        config_path = tmp_path / "mcp_servers.json"
        config_path.write_text(json.dumps(config))

        result = load_mcp_config(config_path)
        assert "rosie-tools" in result
        assert result["rosie-tools"]["command"] == "python"

    def test_load_config_missing_file_returns_default(self, tmp_path):
        """Returns default config when file doesn't exist."""
        config_path = tmp_path / "nonexistent.json"
        result = load_mcp_config(config_path)
        assert "rosie-tools" in result

    def test_default_config_has_rosie_tools(self):
        """Default config includes the rosie-tools server."""
        config = get_default_config()
        assert "rosie-tools" in config
        assert config["rosie-tools"]["command"] == "python"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_mcp_client.py::TestMCPConfig -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'local_agent.mcp.config'`

- [ ] **Step 3: Implement MCP config loader**

Create `src/local_agent/mcp/config.py`:

```python
"""MCP server configuration loader."""
import json
import os
import sys
from pathlib import Path
import structlog

logger = structlog.get_logger()


def get_default_config() -> dict:
    """Return default MCP server configuration with just the Rosie tools server."""
    return {
        "rosie-tools": {
            "command": sys.executable,
            "args": ["-m", "local_agent.mcp.rosie_server"],
            "env": {}
        }
    }


def load_mcp_config(config_path: Path | None = None) -> dict:
    """Load MCP server configuration from JSON file.

    Falls back to default config if file doesn't exist.

    Args:
        config_path: Path to mcp_servers.json. Defaults to ~/.local-agent/mcp_servers.json

    Returns:
        Dict mapping server names to their launch configuration.
    """
    if config_path is None:
        config_path = Path(os.getenv(
            'LOCAL_AGENT_DATA_DIR', '~/.local-agent/data'
        )).expanduser().parent / 'mcp_servers.json'

    if config_path.exists():
        try:
            config = json.loads(config_path.read_text())
            logger.info("mcp_config_loaded", path=str(config_path), servers=list(config.keys()))
            return config
        except (json.JSONDecodeError, OSError) as e:
            logger.warning("mcp_config_load_failed", path=str(config_path), error=str(e))

    logger.info("mcp_config_using_defaults")
    return get_default_config()
```

- [ ] **Step 4: Run config tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_mcp_client.py::TestMCPConfig -v`

Expected: All 3 tests pass.

- [ ] **Step 5: Write failing tests for MCP client**

Append to `tests/test_mcp_client.py`:

```python
from local_agent.mcp.client import MCPClientManager


class TestMCPClientManager:
    def test_convert_mcp_tool_to_claude_format(self):
        """Converts MCP tool schema to Claude's tool format."""
        mcp_tool = MagicMock()
        mcp_tool.name = "add_todo"
        mcp_tool.description = "Add a task"
        mcp_tool.inputSchema = {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Task title"}
            },
            "required": ["title"]
        }

        result = MCPClientManager.mcp_tool_to_claude(mcp_tool)

        assert result["name"] == "add_todo"
        assert result["description"] == "Add a task"
        assert result["input_schema"] == mcp_tool.inputSchema

    def test_build_routing_map(self):
        """Routing map correctly maps tool names to server names."""
        manager = MCPClientManager.__new__(MCPClientManager)
        manager._sessions = {}
        manager._server_tools = {
            "rosie": [MagicMock(name="add_todo"), MagicMock(name="search_knowledge")],
            "workspace": [MagicMock(name="gmail_search"), MagicMock(name="calendar_list")],
        }
        # Fix MagicMock .name attribute (it's special on MagicMock)
        manager._server_tools["rosie"][0].name = "add_todo"
        manager._server_tools["rosie"][1].name = "search_knowledge"
        manager._server_tools["workspace"][0].name = "gmail_search"
        manager._server_tools["workspace"][1].name = "calendar_list"

        routing = manager._build_routing_map()

        assert routing["add_todo"] == "rosie"
        assert routing["search_knowledge"] == "rosie"
        assert routing["gmail_search"] == "workspace"
        assert routing["calendar_list"] == "workspace"
```

- [ ] **Step 6: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_mcp_client.py::TestMCPClientManager -v`

Expected: FAIL with `ModuleNotFoundError` or `ImportError`.

- [ ] **Step 7: Implement MCP client manager**

Create `src/local_agent/mcp/client.py`:

```python
"""MCP client manager — connects to multiple MCP servers, discovers tools, routes calls."""
import asyncio
from contextlib import AsyncExitStack
from pathlib import Path
import structlog

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from local_agent.mcp.config import load_mcp_config

logger = structlog.get_logger()


class MCPClientManager:
    """Manages connections to multiple MCP servers.

    Handles tool discovery across servers and routes tool calls
    to the correct server.
    """

    def __init__(self):
        self._exit_stack = AsyncExitStack()
        self._sessions: dict[str, ClientSession] = {}
        self._server_tools: dict[str, list] = {}
        self._routing_map: dict[str, str] = {}

    async def connect(self, config: dict):
        """Connect to all configured MCP servers.

        Args:
            config: Dict mapping server names to StdioServerParameters-style config.
                    Each entry needs 'command', 'args', and optional 'env'.
        """
        for name, server_config in config.items():
            try:
                params = StdioServerParameters(
                    command=server_config["command"],
                    args=server_config.get("args", []),
                    env=server_config.get("env"),
                )
                transport = await self._exit_stack.enter_async_context(stdio_client(params))
                read_stream, write_stream = transport
                session = await self._exit_stack.enter_async_context(
                    ClientSession(read_stream, write_stream)
                )
                await session.initialize()

                tools_response = await session.list_tools()
                self._sessions[name] = session
                self._server_tools[name] = tools_response.tools

                logger.info("mcp_server_connected", server=name, tools=[t.name for t in tools_response.tools])
            except Exception as e:
                logger.error("mcp_server_connection_failed", server=name, error=str(e))

        self._routing_map = self._build_routing_map()

    def _build_routing_map(self) -> dict[str, str]:
        """Build a map from tool name to server name."""
        routing = {}
        for server_name, tools in self._server_tools.items():
            for tool in tools:
                routing[tool.name] = server_name
        return routing

    def get_claude_tools(self) -> list[dict]:
        """Get all tools from all servers in Claude's tool format."""
        tools = []
        for server_tools in self._server_tools.values():
            for tool in server_tools:
                tools.append(self.mcp_tool_to_claude(tool))
        return tools

    @staticmethod
    def mcp_tool_to_claude(mcp_tool) -> dict:
        """Convert an MCP tool to Claude's tool format.

        Args:
            mcp_tool: MCP Tool object with name, description, inputSchema

        Returns:
            Dict in Claude's tool format with name, description, input_schema
        """
        return {
            "name": mcp_tool.name,
            "description": mcp_tool.description or "",
            "input_schema": mcp_tool.inputSchema,
        }

    async def call_tool(self, tool_name: str, arguments: dict) -> str:
        """Route a tool call to the correct MCP server.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments dict

        Returns:
            Tool result as a string

        Raises:
            ValueError: If tool_name is not found in any server
        """
        server_name = self._routing_map.get(tool_name)
        if server_name is None:
            raise ValueError(f"Unknown tool: {tool_name}")

        session = self._sessions[server_name]
        result = await session.call_tool(tool_name, arguments)

        # Extract text content from MCP result
        text_parts = []
        for content in result.content:
            if hasattr(content, 'text'):
                text_parts.append(content.text)
        return "\n".join(text_parts) if text_parts else ""

    @property
    def connected_servers(self) -> list[str]:
        """List of connected server names."""
        return list(self._sessions.keys())

    async def close(self):
        """Close all server connections."""
        await self._exit_stack.aclose()
        self._sessions.clear()
        self._server_tools.clear()
        self._routing_map.clear()
```

- [ ] **Step 8: Run client tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_mcp_client.py -v`

Expected: All 5 tests pass.

- [ ] **Step 9: Commit**

```bash
git add src/local_agent/mcp/config.py src/local_agent/mcp/client.py tests/test_mcp_client.py
git commit -m "feat: add MCP client manager with config loading, tool discovery, and routing"
```

---

### Task 4: Add Rosie Server Entry Point for stdio

**Files:**
- Modify: `src/local_agent/mcp/rosie_server.py`

The server needs a `__main__` entry point so it can be launched as `python -m local_agent.mcp.rosie_server` by the MCP client.

- [ ] **Step 1: Add the entry point block to rosie_server.py**

Append to the end of `src/local_agent/mcp/rosie_server.py`:

```python
if __name__ == "__main__":
    import os
    from pathlib import Path
    from dotenv import load_dotenv
    from local_agent.embeddings.vectorstore import VectorStore
    from local_agent.storage.database import get_db_connection, init_schema

    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()

    conn = get_db_connection(data_dir / 'emails.db')
    init_schema(conn)

    vector_store = VectorStore(persist_path=str(data_dir / 'chroma_db'))

    server = create_server(conn, vector_store)
    server.run(transport="stdio")
```

- [ ] **Step 2: Verify it starts without error**

Run: `echo '{}' | timeout 3 .venv/bin/python -m local_agent.mcp.rosie_server 2>&1 || true`

Expected: Starts and exits cleanly (may print MCP protocol messages to stderr). No ImportError or crash.

- [ ] **Step 3: Commit**

```bash
git add src/local_agent/mcp/rosie_server.py
git commit -m "feat: add stdio entry point for Rosie MCP server"
```

---

### Task 5: Rewrite Query Engine to Use MCP Client

**Files:**
- Modify: `src/local_agent/query/engine.py`

This is the core migration. The query engine drops its inline `TOOLS` list and `_execute_tool()` method, and instead uses `MCPClientManager` to discover and route tools.

- [ ] **Step 1: Write failing test for the new query engine**

Create `tests/test_query_engine_mcp.py`:

```python
"""Tests for query engine using MCP client."""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestMCPQueryEngine:
    def test_query_engine_uses_mcp_tools(self):
        """QueryEngine gets tools from MCP client manager, not inline TOOLS list."""
        from local_agent.query.engine import QueryEngine

        mock_mcp_client = MagicMock()
        mock_mcp_client.get_claude_tools.return_value = [
            {"name": "add_todo", "description": "Add a task", "input_schema": {"type": "object", "properties": {}, "required": []}},
        ]
        mock_mcp_client.call_tool = AsyncMock(return_value='{"success": true}')

        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(
                mcp_client=mock_mcp_client,
                project_id="test",
                region="us-east5",
            )

        tools = engine._get_tools()
        assert any(t["name"] == "add_todo" for t in tools)
        mock_mcp_client.get_claude_tools.assert_called()

    def test_query_engine_routes_tool_via_mcp(self):
        """QueryEngine routes tool_use calls through MCP client."""
        from local_agent.query.engine import QueryEngine
        import asyncio

        mock_mcp_client = MagicMock()
        mock_mcp_client.get_claude_tools.return_value = []
        mock_mcp_client.call_tool = AsyncMock(return_value='{"success": true, "id": 1}')

        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(
                mcp_client=mock_mcp_client,
                project_id="test",
                region="us-east5",
            )

        result = asyncio.get_event_loop().run_until_complete(
            engine._execute_tool("add_todo", {"title": "Test"})
        )
        assert "success" in result
        mock_mcp_client.call_tool.assert_awaited_once_with("add_todo", {"title": "Test"})
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_query_engine_mcp.py -v`

Expected: FAIL — current `QueryEngine.__init__` doesn't accept `mcp_client`.

- [ ] **Step 3: Rewrite the query engine**

Replace the contents of `src/local_agent/query/engine.py` with:

```python
"""Query engine combining MCP tool routing with Claude reasoning via Vertex AI."""
import asyncio
import os
import json
from typing import Generator
from anthropic import AnthropicVertex
import structlog

from local_agent.mcp.client import MCPClientManager
from local_agent.query.prompts import SYSTEM_PROMPT

logger = structlog.get_logger()

# Safety guardrails for agentic loop
MAX_TOOL_TURNS = 5
MAX_TOKENS_PER_QUERY = 50000


class QueryEngine:
    """Agentic query engine using MCP servers for tools and Claude via Vertex AI for reasoning."""

    def __init__(
        self,
        mcp_client: MCPClientManager,
        project_id: str = None,
        region: str = None,
        user_name: str = None,
    ):
        project_id = project_id or os.getenv("ANTHROPIC_VERTEX_PROJECT_ID", "itpc-gcp-hcm-pe-eng-claude")
        region = region or os.getenv("CLOUD_ML_REGION", "us-east5")

        self.client = AnthropicVertex(project_id=project_id, region=region)
        self.mcp_client = mcp_client
        self.conversation_history: list[tuple[str, str]] = []
        self.model = os.getenv("CLAUDE_MODEL", "claude-3-5-haiku@20241022")
        self.system_prompt = SYSTEM_PROMPT
        if user_name:
            self.system_prompt = f"The current user is {user_name}.\n\n{SYSTEM_PROMPT}"

        logger.info("query_engine_initialized", project_id=project_id, region=region, model=self.model)

    def _get_tools(self) -> list[dict]:
        """Get all tools from connected MCP servers in Claude's format."""
        return self.mcp_client.get_claude_tools()

    async def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
        """Route a tool call to the correct MCP server."""
        return await self.mcp_client.call_tool(tool_name, tool_input)

    def query(self, user_question: str) -> Generator[str, None, None]:
        """Query the assistant and stream Claude's response."""
        messages = self._build_messages(user_question)
        tools = self._get_tools()

        turn_count = 0
        total_input_tokens = 0
        total_output_tokens = 0

        # Get or create event loop for async MCP calls
        try:
            loop = asyncio.get_event_loop()
            if loop.is_closed():
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        while True:
            logger.info("query_phase1_tools", question=user_question, turn=turn_count)
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=messages,
                system=self.system_prompt,
                tools=tools,
            )

            total_input_tokens += response.usage.input_tokens
            total_output_tokens += response.usage.output_tokens
            total_tokens = total_input_tokens + total_output_tokens

            if total_tokens > MAX_TOKENS_PER_QUERY:
                logger.warning("token_budget_exceeded", total_tokens=total_tokens, limit=MAX_TOKENS_PER_QUERY)
                for block in response.content:
                    if block.type == "text":
                        yield block.text
                yield f"\n\n[Reached token limit ({total_tokens}/{MAX_TOKENS_PER_QUERY}). Stopping here.]"
                self._add_to_history(user_question, "[token limit reached]")
                return

            tool_use_blocks = [block for block in response.content if block.type == "tool_use"]

            if not tool_use_blocks:
                logger.info("query_final_response", turn=turn_count)
                full_response_text = ""
                for block in response.content:
                    if block.type == "text":
                        full_response_text += block.text
                        yield block.text
                self._add_to_history(user_question, full_response_text)
                return

            turn_count += 1
            if turn_count > MAX_TOOL_TURNS:
                logger.warning("max_turns_exceeded", turns=turn_count, limit=MAX_TOOL_TURNS)
                full_response_text = ""
                for block in response.content:
                    if block.type == "text":
                        full_response_text += block.text
                        yield block.text
                yield f"\n\n[Reached turn limit ({turn_count}/{MAX_TOOL_TURNS}). Here's what I found so far.]"
                self._add_to_history(user_question, full_response_text)
                return

            logger.info("query_executing_tools", num_tools=len(tool_use_blocks), turn=turn_count)
            tool_results = []
            for tool_block in tool_use_blocks:
                logger.info("executing_tool", tool_name=tool_block.name, tool_input=tool_block.input)
                result = loop.run_until_complete(
                    self._execute_tool(tool_block.name, tool_block.input)
                )
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_block.id,
                    "content": result,
                })

            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

    def _build_messages(self, question: str) -> list[dict]:
        """Build messages array with conversation history and current question."""
        messages = []
        for user_q, assistant_a in self.conversation_history[-5:]:
            messages.append({"role": "user", "content": user_q})
            messages.append({"role": "assistant", "content": assistant_a})
        messages.append({"role": "user", "content": question})
        return messages

    def _add_to_history(self, question: str, answer: str):
        """Add Q&A pair to conversation history."""
        self.conversation_history.append((question, answer))
        if len(self.conversation_history) > 50:
            self.conversation_history = self.conversation_history[-50:]

    def reset_history(self):
        """Clear conversation history."""
        self.conversation_history = []
        logger.info("conversation_history_reset")
```

- [ ] **Step 4: Run new tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_query_engine_mcp.py -v`

Expected: Both tests pass.

- [ ] **Step 5: Commit**

```bash
git add src/local_agent/query/engine.py tests/test_query_engine_mcp.py
git commit -m "feat: rewrite query engine as MCP client — tools discovered from MCP servers"
```

---

### Task 6: Update Resources and App Initialization

**Files:**
- Modify: `src/local_agent/resources.py`
- Modify: `src/local_agent/pages/chat.py`

The app initialization needs to start the MCP client and Rosie server, and the chat page needs to work with the new engine.

- [ ] **Step 1: Update resources.py**

Replace `src/local_agent/resources.py` with:

```python
"""Shared cached resources for all pages. Import from here, not app.py."""
import asyncio
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from local_agent.embeddings.vectorstore import VectorStore
from local_agent.storage.database import get_db_connection, init_schema
from local_agent.auth.oauth import get_credentials, check_calendar_scope, get_user_profile
from local_agent.mcp.client import MCPClientManager
from local_agent.mcp.config import load_mcp_config


@st.cache_resource
def get_vector_store():
    """Initialize VectorStore as cached resource."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    chroma_path = str(data_dir / 'chroma_db')
    return VectorStore(persist_path=chroma_path)


@st.cache_resource
def get_services():
    """Initialize DB connection and Google services as cached resources."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    token_path = data_dir / 'token.json'
    db_path = data_dir / 'emails.db'

    creds = get_credentials(secrets_path, token_path)

    # Calendar service only if scope is available
    calendar_service = None
    if check_calendar_scope(creds):
        from local_agent.calendar.client import build_calendar_service
        calendar_service = build_calendar_service(creds)

    conn = get_db_connection(db_path)
    init_schema(conn)
    return conn, calendar_service


@st.cache_resource
def get_user_info():
    """Fetch and cache Google user profile (name, photo URL)."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    token_path = data_dir / 'token.json'
    creds = get_credentials(secrets_path, token_path)
    return get_user_profile(creds)


@st.cache_resource
def get_mcp_client(_conn, _vector_store):
    """Initialize MCP client manager, connect to configured servers."""
    config = load_mcp_config()

    # The Rosie server needs DB and vector store paths, not the objects directly.
    # It launches as a subprocess and initializes its own connections.
    # No special env needed — it reads LOCAL_AGENT_DATA_DIR itself.

    client = MCPClientManager()

    loop = asyncio.new_event_loop()
    loop.run_until_complete(client.connect(config))

    return client


def init_resources():
    """Initialize all shared resources. Call once from app.py."""
    vector_store = get_vector_store()
    conn, calendar_service = get_services()
    mcp_client = get_mcp_client(conn, vector_store)
    return vector_store, conn, calendar_service, mcp_client
```

- [ ] **Step 2: Update app.py initialization**

In `src/local_agent/app.py`, update the `init_resources()` call and remove daemon/gmail/docs references:

Change line 32 from:
```python
vector_store, conn, gmail_service, docs_service, calendar_service, daemon = init_resources()
```
to:
```python
vector_store, conn, calendar_service, mcp_client = init_resources()
```

Remove line 33 (`st.session_state['_calendar_service'] = calendar_service`) only if calendar is no longer needed in session state. Keep it if the calendar page still uses it directly.

- [ ] **Step 3: Update chat.py to use MCP client**

In `src/local_agent/pages/chat.py`, update the QueryEngine initialization to pass the MCP client instead of vector_store, conn, and calendar_service.

Read the current chat.py first to identify what to change, then update the `QueryEngine(...)` constructor call to:

```python
engine = QueryEngine(
    mcp_client=mcp_client,
    user_name=user_info.get('name', ''),
)
```

Remove imports of `get_sync_daemon` and daemon-related code from the chat page.

- [ ] **Step 4: Run the full test suite**

Run: `.venv/bin/python -m pytest tests/ -v`

Note: Some old tests (test_query_engine.py, test_query_tools.py) will fail because they test the old QueryEngine interface. This is expected — we'll update them in the next task.

- [ ] **Step 5: Commit**

```bash
git add src/local_agent/resources.py src/local_agent/app.py src/local_agent/pages/chat.py
git commit -m "feat: wire MCP client into app initialization and chat page"
```

---

### Task 7: Update Old Tests and Clean Up

**Files:**
- Modify: `tests/test_query_engine.py`
- Modify: `tests/test_query_tools.py`
- Modify: `src/local_agent/pages/settings.py`

- [ ] **Step 1: Update test_query_engine.py**

The old tests test the inline TOOLS approach. Update them to test against the MCP-based engine.

Key changes:
- Replace `QueryEngine(vector_store, conn, ...)` with `QueryEngine(mcp_client=mock_mcp_client, ...)`
- Replace `mock_vector_store.query` assertions with `mock_mcp_client.call_tool` assertions
- Update tool format assertions to match MCP-discovered tools

Read the current test file, then rewrite each test to use the new constructor. Keep the same test behaviors (tool use search, direct response, conversation history, format context), just adapted to the MCP interface.

- [ ] **Step 2: Update test_query_tools.py**

Similar to above — the `_execute_tool` tests now go through MCP. Replace the inline tool execution tests with tests that verify MCP routing.

- [ ] **Step 3: Update settings page**

Remove sync daemon references from `src/local_agent/pages/settings.py`. The sync UI from earlier in this session is no longer needed. Replace with a simple MCP server status display:

```python
"""Settings page with MCP status and configuration."""
import streamlit as st


def settings_page():
    """Render settings page with MCP status and appearance config."""
    st.title("Settings")

    # MCP Server Status
    st.subheader("MCP Servers")
    from local_agent.resources import get_mcp_client, get_services, get_vector_store
    vector_store = get_vector_store()
    conn, _calendar_service = get_services()
    mcp_client = get_mcp_client(conn, vector_store)

    servers = mcp_client.connected_servers
    if servers:
        for name in servers:
            st.success(f":material/check_circle: **{name}** — connected")
    else:
        st.warning("No MCP servers connected")

    # RAG Stats
    st.divider()
    st.subheader("Knowledge Base")
    vector_count = vector_store.count()
    st.metric("Indexed Chunks", vector_count)

    # Theme toggle
    st.divider()
    st.subheader("Appearance")
    from pathlib import Path
    _config_path = Path(__file__).parents[3] / ".streamlit" / "config.toml"

    _current = "light"
    if _config_path.exists():
        _config_text = _config_path.read_text()
        if 'base = "dark"' in _config_text:
            _current = "dark"

    theme = st.toggle("Dark mode", value=(_current == "dark"), key="theme_toggle")
    if theme and _current != "dark":
        import toml
        config = toml.loads(_config_path.read_text()) if _config_path.exists() else {}
        config.setdefault("theme", {})["base"] = "dark"
        _config_path.write_text(toml.dumps(config))
        st.info("Switched to dark mode. Refresh the page to apply.")
    elif not theme and _current == "dark":
        import toml
        config = toml.loads(_config_path.read_text()) if _config_path.exists() else {}
        config.get("theme", {}).pop("base", None)
        _config_path.write_text(toml.dumps(config))
        st.info("Switched to light mode. Refresh the page to apply.")
```

- [ ] **Step 4: Run full test suite**

Run: `.venv/bin/python -m pytest tests/ -v`

Expected: All tests pass.

- [ ] **Step 5: Commit**

```bash
git add tests/test_query_engine.py tests/test_query_tools.py src/local_agent/pages/settings.py
git commit -m "chore: update tests and settings page for MCP-based query engine"
```

---

### Task 8: Smoke Test End-to-End

**Files:** None (manual verification)

- [ ] **Step 1: Start the app**

Run: `.venv/bin/streamlit run src/local_agent/app.py`

Expected: App starts without errors. The Rosie MCP server is spawned as a subprocess.

- [ ] **Step 2: Verify Settings page shows MCP status**

Navigate to Settings. Verify:
- "rosie-tools" shows as connected
- Knowledge Base shows indexed chunk count

- [ ] **Step 3: Test chat functionality**

Navigate to Chat. Try these queries:
- "What tasks do I have?" — should call `list_todos_tool` via MCP
- "Add a task: review MCP migration" — should call `add_todo` via MCP
- "Search for emails about China" — should call `search_knowledge` via MCP

Verify that tool calls go through MCP routing and responses are correct.

- [ ] **Step 4: Commit any fixes needed**

If any issues were found and fixed during smoke testing, commit them.

```bash
git add -A
git commit -m "fix: address issues found during MCP migration smoke test"
```
