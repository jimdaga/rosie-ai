"""Tests for QueryEngine tool execution handlers."""
import json
import pytest
from unittest.mock import MagicMock

# Deferred imports pattern from Phase 06-01
def test_update_todo_tool_title(db_conn):
    """Test update_todo tool updates title in DB."""
    from local_agent.storage.models import create_todo, get_todo_by_id
    from local_agent.query.engine import QueryEngine

    # Create a test todo
    todo_id = create_todo(db_conn, "Original title", "ai", source_ref="msg:123", source_doc_id="abc123")

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute update_todo tool
    result = engine._execute_tool("update_todo", {"id": todo_id, "title": "New title"})
    result_data = json.loads(result)

    assert result_data["success"] is True
    assert result_data["id"] == todo_id

    # Verify DB was updated
    updated = get_todo_by_id(db_conn, todo_id)
    assert updated["title"] == "New title"


def test_update_todo_tool_priority(db_conn):
    """Test update_todo tool updates priority in DB."""
    from local_agent.storage.models import create_todo, get_todo_by_id
    from local_agent.query.engine import QueryEngine

    # Create a test todo
    todo_id = create_todo(db_conn, "Test task", "ai", priority="low")

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute update_todo tool
    result = engine._execute_tool("update_todo", {"id": todo_id, "priority": "high"})
    result_data = json.loads(result)

    assert result_data["success"] is True

    # Verify DB was updated
    updated = get_todo_by_id(db_conn, todo_id)
    assert updated["priority"] == "high"


def test_update_todo_tool_not_found(db_conn):
    """Test update_todo tool returns success=False for non-existent task."""
    from local_agent.query.engine import QueryEngine

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute update_todo tool with non-existent ID
    result = engine._execute_tool("update_todo", {"id": 9999})
    result_data = json.loads(result)

    assert result_data["success"] is False


def test_delete_todo_tool(db_conn):
    """Test delete_todo tool removes task from DB."""
    from local_agent.storage.models import create_todo, get_todo_by_id
    from local_agent.query.engine import QueryEngine

    # Create a test todo
    todo_id = create_todo(db_conn, "Task to delete", "user")

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute delete_todo tool
    result = engine._execute_tool("delete_todo", {"id": todo_id})
    result_data = json.loads(result)

    assert result_data["success"] is True
    assert result_data["id"] == todo_id

    # Verify todo was deleted
    deleted = get_todo_by_id(db_conn, todo_id)
    assert deleted is None


def test_delete_todo_tool_not_found(db_conn):
    """Test delete_todo tool returns success=False for non-existent task."""
    from local_agent.query.engine import QueryEngine

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute delete_todo tool with non-existent ID
    result = engine._execute_tool("delete_todo", {"id": 9999})
    result_data = json.loads(result)

    assert result_data["success"] is False


def test_add_note_tool(db_conn):
    """Test add_note tool creates note with author='ai'."""
    from local_agent.storage.models import create_todo, list_notes
    from local_agent.query.engine import QueryEngine

    # Create a test todo
    todo_id = create_todo(db_conn, "Task with notes", "user")

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute add_note tool
    result = engine._execute_tool("add_note", {"todo_id": todo_id, "content": "Test note content"})
    result_data = json.loads(result)

    assert result_data["success"] is True
    assert "note_id" in result_data

    # Verify note was created with correct author
    notes = list_notes(db_conn, todo_id)
    assert len(notes) == 1
    assert notes[0]["content"] == "Test note content"
    assert notes[0]["author"] == "ai"


def test_get_todo_detail_tool(db_conn):
    """Test get_todo_detail tool returns task with notes."""
    from local_agent.storage.models import create_todo, add_note
    from local_agent.query.engine import QueryEngine

    # Create a test todo with notes
    todo_id = create_todo(db_conn, "Detailed task", "ai", source_ref="msg:123", source_doc_id="abc123")
    note_id_1 = add_note(db_conn, todo_id, "First note", "user")
    note_id_2 = add_note(db_conn, todo_id, "Second note", "ai")

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute get_todo_detail tool
    result = engine._execute_tool("get_todo_detail", {"id": todo_id})
    result_data = json.loads(result)

    assert "todo" in result_data
    assert result_data["todo"]["id"] == todo_id
    assert result_data["todo"]["title"] == "Detailed task"

    assert "notes" in result_data
    assert len(result_data["notes"]) == 2

    assert "source_url" in result_data
    assert result_data["source_url"] == f"https://mail.google.com/mail/u/0/#inbox/abc123"


def test_get_todo_detail_tool_not_found(db_conn):
    """Test get_todo_detail tool returns error for non-existent task."""
    from local_agent.query.engine import QueryEngine

    # Create mock client and engine
    mock_client = MagicMock()
    engine = QueryEngine(vector_store=MagicMock(), conn=db_conn, project_id="test", region="test")
    engine.client = mock_client

    # Execute get_todo_detail tool with non-existent ID
    result = engine._execute_tool("get_todo_detail", {"id": 9999})
    result_data = json.loads(result)

    assert "error" in result_data
    assert result_data["error"] == "Task not found"


def test_tools_list_contains_new_tools():
    """Test TOOLS list contains new tool definitions."""
    from local_agent.query.engine import TOOLS

    tool_names = [tool["name"] for tool in TOOLS]

    assert "update_todo" in tool_names
    assert "delete_todo" in tool_names
    assert "add_note" in tool_names
    assert "get_todo_detail" in tool_names


def test_delete_todo_tool_description_has_confirmation():
    """Test delete_todo tool description requires confirmation."""
    from local_agent.query.engine import TOOLS

    delete_tool = next((tool for tool in TOOLS if tool["name"] == "delete_todo"), None)

    assert delete_tool is not None
    description = delete_tool["description"]

    # Check for confirmation language
    assert "MUST confirm" in description or "confirm with the user" in description
