"""Tests for QueryEngine tool execution."""
import pytest
import json
from unittest.mock import MagicMock
from local_agent.query.engine import QueryEngine
from local_agent.storage.models import create_todo, list_todos, update_todo_status


@pytest.fixture
def db(db_conn):
    """Use db_conn fixture from conftest."""
    return db_conn


class TestExecuteTool:
    """Tests for QueryEngine._execute_tool method."""

    def test_add_todo(self, db):
        """Test that add_todo tool creates a todo and returns confirmation."""
        # Create engine without calling __init__ to avoid AnthropicVertex initialization
        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = None  # Not needed for this test

        # Execute add_todo tool
        tool_input = {
            "title": "Write tests for query engine",
            "priority": "high"
        }
        result = engine._execute_tool("add_todo", tool_input)

        # Verify result is JSON with success confirmation
        result_data = json.loads(result)
        assert result_data["success"] is True
        assert result_data["title"] == "Write tests for query engine"
        assert "id" in result_data

        # Verify todo was created in database
        todos = list_todos(db)
        assert len(todos) == 1
        assert todos[0]["title"] == "Write tests for query engine"
        assert todos[0]["priority"] == "high"
        assert todos[0]["source"] == "user"

    def test_add_todo_defaults_to_medium_priority(self, db):
        """Test that add_todo defaults to medium priority if not specified."""
        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = None

        tool_input = {"title": "Test default priority"}
        result = engine._execute_tool("add_todo", tool_input)

        # Verify todo was created with medium priority
        todos = list_todos(db)
        assert len(todos) == 1
        assert todos[0]["priority"] == "medium"

    def test_list_todos(self, db):
        """Test that list_todos tool returns all todos."""
        # Pre-create some todos
        create_todo(db, "First task", "user", priority="high")
        create_todo(db, "Second task", "ai", priority="low")
        create_todo(db, "Third task", "user", priority="medium")

        # Create engine
        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = None

        # Execute list_todos tool
        tool_input = {}
        result = engine._execute_tool("list_todos", tool_input)

        # Verify result is JSON array
        result_data = json.loads(result)
        assert isinstance(result_data, list)
        assert len(result_data) == 3

        # Verify todos are returned in correct order (high, medium, low)
        assert result_data[0]["title"] == "First task"
        assert result_data[0]["priority"] == "high"
        assert result_data[1]["title"] == "Third task"
        assert result_data[1]["priority"] == "medium"
        assert result_data[2]["title"] == "Second task"
        assert result_data[2]["priority"] == "low"

    def test_list_todos_empty(self, db):
        """Test that list_todos returns empty array when no todos exist."""
        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = None

        tool_input = {}
        result = engine._execute_tool("list_todos", tool_input)

        result_data = json.loads(result)
        assert result_data == []

    def test_list_todos_filters_by_status(self, db):
        """Test that list_todos can filter by status."""
        # Create todos and complete one
        id1 = create_todo(db, "Pending task", "user")
        id2 = create_todo(db, "Completed task", "user")
        update_todo_status(db, id2, "done")

        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = None

        # List only pending todos
        tool_input = {"status": "pending"}
        result = engine._execute_tool("list_todos", tool_input)

        result_data = json.loads(result)
        assert len(result_data) == 1
        assert result_data[0]["title"] == "Pending task"
        assert result_data[0]["status"] == "pending"

    def test_complete_todo(self, db):
        """Test that complete_todo marks a todo as done."""
        # Pre-create a todo
        todo_id = create_todo(db, "Task to complete", "user")

        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = None

        # Execute complete_todo tool
        tool_input = {"id": todo_id}
        result = engine._execute_tool("complete_todo", tool_input)

        # Verify result confirms completion
        result_data = json.loads(result)
        assert result_data["success"] is True
        assert result_data["id"] == todo_id

        # Verify todo is marked as done in database
        todos = list_todos(db, status="done")
        assert len(todos) == 1
        assert todos[0]["id"] == todo_id
        assert todos[0]["status"] == "done"
        assert todos[0]["completed_at"] is not None

    def test_complete_todo_nonexistent(self, db):
        """Test that complete_todo handles nonexistent todo gracefully."""
        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = None

        tool_input = {"id": 9999}
        result = engine._execute_tool("complete_todo", tool_input)

        result_data = json.loads(result)
        assert result_data["success"] is False
        assert "error" in result_data

    def test_search_knowledge(self, db):
        """Test that search_knowledge queries vector store and returns formatted context."""
        # Create mock vector store
        mock_vector_store = MagicMock()
        mock_vector_store.query.return_value = {
            'documents': [
                'Q2 roadmap includes three initiatives.',
                'Alice is leading authentication work.'
            ],
            'metadatas': [
                {'source_type': 'email', 'subject': 'Q2 Planning', 'date': '2026-03-15'},
                {'source_type': 'gdoc_summary', 'doc_title': 'Team Assignments'}
            ]
        }

        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = mock_vector_store

        # Execute search_knowledge tool
        tool_input = {"query": "What is Alice working on?"}
        result = engine._execute_tool("search_knowledge", tool_input)

        # Verify vector store was called with correct query
        mock_vector_store.query.assert_called_once_with("What is Alice working on?", n_results=10, where=None)

        # Verify result contains formatted context with citations
        assert "[1] Email: \"Q2 Planning\" (2026-03-15)" in result
        assert "Q2 roadmap includes three initiatives." in result
        assert "[2] Doc: \"Team Assignments\"" in result
        assert "Alice is leading authentication work." in result

    def test_search_knowledge_no_results(self, db):
        """Test that search_knowledge handles empty results gracefully."""
        mock_vector_store = MagicMock()
        mock_vector_store.query.return_value = {
            'documents': [],
            'metadatas': []
        }

        engine = QueryEngine.__new__(QueryEngine)
        engine.conn = db
        engine.vector_store = mock_vector_store

        tool_input = {"query": "Nonexistent topic"}
        result = engine._execute_tool("search_knowledge", tool_input)

        # Should return a message indicating no results
        assert "no relevant information" in result.lower() or "no results" in result.lower()
