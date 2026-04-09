"""Tests for Rosie Tools MCP server."""
import json
import pytest
from unittest.mock import MagicMock
import sqlite3

from local_agent.storage.database import init_schema


@pytest.fixture
def db():
    """Create a test SQLite database with schema."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    return conn


@pytest.fixture
def mock_vector_store():
    """Create a mock vector store."""
    mock = MagicMock()
    mock.query.return_value = {
        'documents': [],
        'metadatas': [],
        'distances': [],
        'ids': []
    }
    return mock


@pytest.fixture
def server(db, mock_vector_store):
    """Create a Rosie MCP server with test database."""
    from local_agent.mcp.rosie_server import create_server
    return create_server(db, mock_vector_store)


class TestTodoTools:
    """Tests for todo management tools."""

    @pytest.mark.asyncio
    async def test_add_todo(self, server, db):
        """add_todo tool creates a task and returns its ID."""
        result = await server.call_tool("add_todo", {"title": "Test task", "priority": "high"})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is True
        assert parsed["id"] == 1
        assert parsed["title"] == "Test task"
        assert parsed["priority"] == "high"

    @pytest.mark.asyncio
    async def test_add_todo_default_priority(self, server, db):
        """add_todo defaults to medium priority."""
        result = await server.call_tool("add_todo", {"title": "Default task"})
        parsed = json.loads(result[0][0].text)
        assert parsed["priority"] == "medium"

    @pytest.mark.asyncio
    async def test_list_todos_empty(self, server, db):
        """list_todos_tool returns empty list when no tasks exist."""
        result = await server.call_tool("list_todos_tool", {})
        parsed = json.loads(result[0][0].text)
        assert parsed == []

    @pytest.mark.asyncio
    async def test_list_todos_with_items(self, server, db):
        """list_todos_tool returns created tasks."""
        await server.call_tool("add_todo", {"title": "Task 1", "priority": "high"})
        await server.call_tool("add_todo", {"title": "Task 2", "priority": "low"})
        result = await server.call_tool("list_todos_tool", {})
        parsed = json.loads(result[0][0].text)
        assert len(parsed) == 2

    @pytest.mark.asyncio
    async def test_list_todos_filter_pending(self, server, db):
        """list_todos_tool can filter by pending status."""
        add_result = await server.call_tool("add_todo", {"title": "Task 1"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        await server.call_tool("add_todo", {"title": "Task 2"})
        await server.call_tool("complete_todo", {"id": todo_id})

        result = await server.call_tool("list_todos_tool", {"status": "pending"})
        parsed = json.loads(result[0][0].text)
        assert len(parsed) == 1
        assert parsed[0]["title"] == "Task 2"

    @pytest.mark.asyncio
    async def test_list_todos_filter_done(self, server, db):
        """list_todos_tool can filter by done status."""
        add_result = await server.call_tool("add_todo", {"title": "Task 1"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        await server.call_tool("add_todo", {"title": "Task 2"})
        await server.call_tool("complete_todo", {"id": todo_id})

        result = await server.call_tool("list_todos_tool", {"status": "done"})
        parsed = json.loads(result[0][0].text)
        assert len(parsed) == 1
        assert parsed[0]["title"] == "Task 1"

    @pytest.mark.asyncio
    async def test_complete_todo(self, server, db):
        """complete_todo marks a task as done."""
        add_result = await server.call_tool("add_todo", {"title": "Finish this"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        result = await server.call_tool("complete_todo", {"id": todo_id})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is True

    @pytest.mark.asyncio
    async def test_complete_todo_nonexistent(self, server, db):
        """complete_todo returns failure for missing task."""
        result = await server.call_tool("complete_todo", {"id": 999})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is False

    @pytest.mark.asyncio
    async def test_update_todo_title(self, server, db):
        """update_todo_tool changes title."""
        add_result = await server.call_tool("add_todo", {"title": "Old title"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        result = await server.call_tool("update_todo_tool", {"id": todo_id, "title": "New title"})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is True

        # Verify update
        detail_result = await server.call_tool("get_todo_detail", {"id": todo_id})
        detail = json.loads(detail_result[0][0].text)
        assert detail["todo"]["title"] == "New title"

    @pytest.mark.asyncio
    async def test_update_todo_priority(self, server, db):
        """update_todo_tool changes priority."""
        add_result = await server.call_tool("add_todo", {"title": "Test task"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        result = await server.call_tool("update_todo_tool", {"id": todo_id, "priority": "high"})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is True

        # Verify update
        detail_result = await server.call_tool("get_todo_detail", {"id": todo_id})
        detail = json.loads(detail_result[0][0].text)
        assert detail["todo"]["priority"] == "high"

    @pytest.mark.asyncio
    async def test_update_todo_both(self, server, db):
        """update_todo_tool changes both title and priority."""
        add_result = await server.call_tool("add_todo", {"title": "Old title"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        result = await server.call_tool("update_todo_tool", {"id": todo_id, "title": "New title", "priority": "high"})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is True

        # Verify update
        detail_result = await server.call_tool("get_todo_detail", {"id": todo_id})
        detail = json.loads(detail_result[0][0].text)
        assert detail["todo"]["title"] == "New title"
        assert detail["todo"]["priority"] == "high"

    @pytest.mark.asyncio
    async def test_delete_todo(self, server, db):
        """delete_todo_tool removes a task."""
        add_result = await server.call_tool("add_todo", {"title": "Delete me"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        result = await server.call_tool("delete_todo_tool", {"id": todo_id})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is True

        # Verify deletion
        list_result = await server.call_tool("list_todos_tool", {})
        todos = json.loads(list_result[0][0].text)
        assert len(todos) == 0

    @pytest.mark.asyncio
    async def test_add_note(self, server, db):
        """add_note_tool attaches a note to a task."""
        add_result = await server.call_tool("add_todo", {"title": "Note target"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        result = await server.call_tool("add_note_tool", {"todo_id": todo_id, "content": "My note"})
        parsed = json.loads(result[0][0].text)
        assert parsed["success"] is True
        assert "note_id" in parsed

    @pytest.mark.asyncio
    async def test_get_todo_detail(self, server, db):
        """get_todo_detail returns task with notes."""
        add_result = await server.call_tool("add_todo", {"title": "Detailed task"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        await server.call_tool("add_note_tool", {"todo_id": todo_id, "content": "A note"})
        result = await server.call_tool("get_todo_detail", {"id": todo_id})
        parsed = json.loads(result[0][0].text)
        assert parsed["todo"]["title"] == "Detailed task"
        assert len(parsed["notes"]) == 1
        assert parsed["notes"][0]["content"] == "A note"

    @pytest.mark.asyncio
    async def test_get_todo_detail_not_found(self, server, db):
        """get_todo_detail returns error for nonexistent task."""
        result = await server.call_tool("get_todo_detail", {"id": 999})
        parsed = json.loads(result[0][0].text)
        assert "error" in parsed


class TestSearchTool:
    """Tests for search_knowledge tool."""

    @pytest.mark.asyncio
    async def test_search_knowledge_no_results(self, server, mock_vector_store):
        """search_knowledge returns message when no results found."""
        mock_vector_store.query.return_value = {
            'documents': [],
            'metadatas': [],
            'distances': [],
            'ids': []
        }
        result = await server.call_tool("search_knowledge", {"query": "test query"})
        assert "No relevant information found" in result[0][0].text

    @pytest.mark.asyncio
    async def test_search_knowledge_with_results(self, server, mock_vector_store):
        """search_knowledge formats results with numbered citations."""
        mock_vector_store.query.return_value = {
            'documents': ["Email content here", "Doc content here"],
            'metadatas': [
                {'source_type': 'email', 'subject': 'Test Subject', 'date': '2024-01-01'},
                {'source_type': 'gdoc_summary', 'doc_title': 'Test Doc'}
            ],
            'distances': [0.1, 0.2],
            'ids': ['1', '2']
        }
        result = await server.call_tool("search_knowledge", {"query": "test query"})
        text = result[0][0].text
        assert '[1] Email: "Test Subject" (2024-01-01)' in text
        assert '[2] Doc: "Test Doc"' in text
        assert "Email content here" in text
        assert "Doc content here" in text

    @pytest.mark.asyncio
    async def test_search_knowledge_with_time_filter(self, server, mock_vector_store):
        """search_knowledge passes time filter to vector store."""
        mock_vector_store.query.return_value = {
            'documents': [],
            'metadatas': [],
            'distances': [],
            'ids': []
        }
        result = await server.call_tool("search_knowledge", {"query": "test", "time_filter": "today"})

        # Verify the where clause was passed
        call_args = mock_vector_store.query.call_args
        assert call_args[1]['where'] is not None
        assert 'date' in call_args[1]['where']

    @pytest.mark.asyncio
    async def test_search_knowledge_no_results_with_filter(self, server, mock_vector_store):
        """search_knowledge suggests removing filter when no results with time filter."""
        mock_vector_store.query.return_value = {
            'documents': [],
            'metadatas': [],
            'distances': [],
            'ids': []
        }
        result = await server.call_tool("search_knowledge", {"query": "test", "time_filter": "today"})
        text = result[0][0].text
        assert "today" in text
        assert "broader search" in text.lower()

    @pytest.mark.asyncio
    async def test_search_knowledge_transcript_format(self, server, mock_vector_store):
        """search_knowledge formats transcript sources correctly."""
        mock_vector_store.query.return_value = {
            'documents': ["Transcript content"],
            'metadatas': [
                {'source_type': 'gdoc_transcript', 'doc_title': 'Meeting Transcript'}
            ],
            'distances': [0.1],
            'ids': ['1']
        }
        result = await server.call_tool("search_knowledge", {"query": "test"})
        text = result[0][0].text
        assert '[1] Transcript: "Meeting Transcript"' in text


class TestDailySummaryTool:
    """Tests for daily_summary tool."""

    @pytest.mark.asyncio
    async def test_daily_summary_empty(self, server, db):
        """daily_summary returns empty list when no pending tasks."""
        result = await server.call_tool("daily_summary", {})
        parsed = json.loads(result[0][0].text)
        assert parsed["pending_tasks"] == []

    @pytest.mark.asyncio
    async def test_daily_summary_with_tasks(self, server, db):
        """daily_summary returns pending tasks."""
        await server.call_tool("add_todo", {"title": "Task 1", "priority": "high"})
        await server.call_tool("add_todo", {"title": "Task 2", "priority": "low"})
        add_result = await server.call_tool("add_todo", {"title": "Task 3"})
        todo_id = json.loads(add_result[0][0].text)["id"]
        await server.call_tool("complete_todo", {"id": todo_id})

        result = await server.call_tool("daily_summary", {})
        parsed = json.loads(result[0][0].text)
        assert len(parsed["pending_tasks"]) == 2
        assert parsed["pending_tasks"][0]["title"] == "Task 1"
        assert parsed["pending_tasks"][1]["title"] == "Task 2"

    @pytest.mark.asyncio
    async def test_daily_summary_limits_to_ten(self, server, db):
        """daily_summary limits results to 10 tasks."""
        for i in range(15):
            await server.call_tool("add_todo", {"title": f"Task {i+1}"})

        result = await server.call_tool("daily_summary", {})
        parsed = json.loads(result[0][0].text)
        assert len(parsed["pending_tasks"]) == 10
