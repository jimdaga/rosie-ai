import pytest
import sqlite3
from unittest.mock import MagicMock
from local_agent.storage.database import init_schema
from local_agent.storage.models import list_todos
from local_agent.indexing.action_items import extract_action_items


def make_mock_client(response_json):
    """Create a mock AnthropicVertex client that returns the given JSON response.

    Args:
        response_json: JSON string to return from the API

    Returns:
        MagicMock configured to return the specified response
    """
    mock_client = MagicMock()
    mock_response = MagicMock()
    mock_content = MagicMock()
    mock_content.text = response_json
    mock_response.content = [mock_content]
    mock_client.messages.create.return_value = mock_response
    return mock_client


@pytest.fixture
def conn():
    """Create in-memory SQLite connection with schema initialized."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    yield conn
    conn.close()


class TestExtractActionItems:
    """Tests for extract_action_items function."""

    def test_extracts_items(self, conn):
        """Test that extract_action_items extracts 2 items and sets correct metadata."""
        doc_text = "Meeting notes about project. Follow up with team. Review the design doc."
        doc_title = "Weekly Sync"
        doc_id = "doc123"

        response_json = '[{"title": "Follow up with team", "priority": "high"}, {"title": "Review design doc", "priority": "low"}]'
        mock_client = make_mock_client(response_json)

        count = extract_action_items(doc_text, doc_title, doc_id, conn, mock_client)

        assert count == 2

        todos = list_todos(conn)
        assert len(todos) == 2

        # Check first todo
        assert todos[0]['title'] == "Follow up with team"
        assert todos[0]['source'] == 'ai'
        assert todos[0]['priority'] == 'high'
        assert todos[0]['source_ref'] == doc_title
        assert todos[0]['source_doc_id'] == doc_id

        # Check second todo
        assert todos[1]['title'] == "Review design doc"
        assert todos[1]['source'] == 'ai'
        assert todos[1]['priority'] == 'low'
        assert todos[1]['source_ref'] == doc_title
        assert todos[1]['source_doc_id'] == doc_id

    def test_empty_extraction(self, conn):
        """Test that empty array returns 0 and creates no todos."""
        doc_text = "Just some notes with no action items."
        doc_title = "Notes"
        doc_id = "doc456"

        response_json = '[]'
        mock_client = make_mock_client(response_json)

        count = extract_action_items(doc_text, doc_title, doc_id, conn, mock_client)

        assert count == 0

        todos = list_todos(conn)
        assert len(todos) == 0

    def test_invalid_json_returns_zero(self, conn):
        """Test that non-JSON response returns 0."""
        doc_text = "Some text"
        doc_title = "Doc"
        doc_id = "doc789"

        response_json = 'This is not JSON at all!'
        mock_client = make_mock_client(response_json)

        count = extract_action_items(doc_text, doc_title, doc_id, conn, mock_client)

        assert count == 0

        todos = list_todos(conn)
        assert len(todos) == 0

    def test_invalid_priority_defaults_to_medium(self, conn):
        """Test that priority 'urgent' (invalid) becomes 'medium'."""
        doc_text = "Meeting notes"
        doc_title = "Meeting"
        doc_id = "doc999"

        response_json = '[{"title": "Urgent task", "priority": "urgent"}]'
        mock_client = make_mock_client(response_json)

        count = extract_action_items(doc_text, doc_title, doc_id, conn, mock_client)

        assert count == 1

        todos = list_todos(conn)
        assert len(todos) == 1
        assert todos[0]['priority'] == 'medium'
        assert todos[0]['title'] == "Urgent task"
