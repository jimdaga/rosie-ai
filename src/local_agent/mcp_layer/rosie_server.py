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
    """Convert a time_filter string into a ChromaDB where clause.

    Args:
        time_filter: One of "today", "yesterday", "this_week", "this_month"

    Returns:
        ChromaDB where dict filtering on the date metadata field, or None
    """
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
    """Format retrieval results into numbered context entries.

    Args:
        results: Dict with documents and metadatas from VectorStore.query()

    Returns:
        Formatted context string with numbered sources
    """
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


if __name__ == "__main__":
    import os
    import sys
    import logging
    import warnings
    from pathlib import Path
    from dotenv import load_dotenv

    # MCP stdio uses stdout for JSON-RPC. Redirect all logging/warnings to stderr
    # so structlog, sentence-transformers, and HuggingFace output don't corrupt the protocol.
    os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
    warnings.filterwarnings("ignore")
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)

    import structlog
    structlog.configure(
        processors=[
            structlog.dev.ConsoleRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(logging.WARNING),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
    )

    from local_agent.embeddings.vectorstore import VectorStore
    from local_agent.storage.database import get_db_connection, init_schema

    load_dotenv()
    data_dir = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()

    conn = get_db_connection(data_dir / 'emails.db')
    init_schema(conn)

    vector_store = VectorStore(persist_path=str(data_dir / 'chroma_db'))

    server = create_server(conn, vector_store)
    server.run(transport="stdio")
