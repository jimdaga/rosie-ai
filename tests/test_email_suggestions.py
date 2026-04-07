import pytest
import sqlite3
import time
from unittest.mock import MagicMock
from local_agent.storage.database import init_schema
from local_agent.storage.models import create_todo, list_suggestions
from local_agent.indexing.email_suggestions import extract_email_suggestions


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


class TestExtractEmailSuggestions:
    """Tests for extract_email_suggestions function."""

    def test_extracts_high_confidence_suggestions(self, conn):
        """Test that only high confidence (0.8+) suggestions are created."""
        email_body = "Can you review the PR? Also, it would be nice if someone looked at the docs."
        subject = "Code review needed"
        message_id = "msg123"

        response_json = '''[
            {"title": "Review the PR", "priority": "high", "confidence": 0.9, "excerpt": "Can you review the PR?"},
            {"title": "Review documentation", "priority": "low", "confidence": 0.5, "excerpt": "it would be nice if someone looked at the docs."}
        ]'''
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 1

        suggestions = list_suggestions(conn)
        assert len(suggestions) == 1
        assert suggestions[0]['title'] == "Review the PR"
        assert suggestions[0]['priority'] == 'high'
        assert suggestions[0]['confidence'] == 0.9
        assert suggestions[0]['source'] == 'email'
        assert suggestions[0]['source_ref'] == subject
        assert suggestions[0]['source_doc_id'] == message_id

    def test_filters_below_threshold(self, conn):
        """Test that items below 0.8 confidence are filtered out."""
        email_body = "Maybe someone could help with this."
        subject = "Question"
        message_id = "msg456"

        response_json = '''[
            {"title": "Help with task", "priority": "medium", "confidence": 0.7, "excerpt": "Maybe someone could help"},
            {"title": "Review something", "priority": "low", "confidence": 0.6, "excerpt": "Review something"}
        ]'''
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 0

        suggestions = list_suggestions(conn)
        assert len(suggestions) == 0

    def test_deduplicates_against_existing_todo(self, conn):
        """Test that duplicate titles are not created as suggestions."""
        # Create an existing todo with a title that will be similar enough (>= 0.85)
        create_todo(conn, title="Review the pull request", source='user', priority='medium')

        email_body = "Can you review the pull request?"
        subject = "Code review"
        message_id = "msg789"

        response_json = '''[
            {"title": "Review the Pull Request", "priority": "high", "confidence": 0.95, "excerpt": "Can you review the pull request?"}
        ]'''
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 0  # Duplicate detected

        suggestions = list_suggestions(conn)
        assert len(suggestions) == 0

    def test_creates_suggestion_not_todo(self, conn):
        """Test that create_suggestion is called (not create_todo)."""
        email_body = "Please submit the report by Friday."
        subject = "Report deadline"
        message_id = "msg999"

        response_json = '''[
            {"title": "Submit report by Friday", "priority": "high", "confidence": 0.9, "excerpt": "submit the report by Friday"}
        ]'''
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 1

        # Check that it's in suggestions, not todos
        suggestions = list_suggestions(conn)
        assert len(suggestions) == 1
        assert suggestions[0]['title'] == "Submit report by Friday"

        # Verify it's NOT in todos table
        from local_agent.storage.models import list_todos
        todos = list_todos(conn)
        assert len(todos) == 0

    def test_excerpt_truncated_to_200_chars(self, conn):
        """Test that excerpt is truncated to 200 chars."""
        email_body = "Long email content"
        subject = "Test"
        message_id = "msg111"

        long_excerpt = "A" * 250  # 250 chars
        response_json = f'''[
            {{"title": "Task", "priority": "medium", "confidence": 0.85, "excerpt": "{long_excerpt}"}}
        ]'''
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 1

        suggestions = list_suggestions(conn)
        assert len(suggestions) == 1
        assert len(suggestions[0]['excerpt']) == 200

    def test_invalid_json_returns_zero(self, conn):
        """Test that non-JSON response returns 0."""
        email_body = "Some email text"
        subject = "Email"
        message_id = "msg222"

        response_json = 'This is not JSON at all!'
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 0

        suggestions = list_suggestions(conn)
        assert len(suggestions) == 0

    def test_invalid_priority_defaults_to_medium(self, conn):
        """Test that invalid priority defaults to medium."""
        email_body = "Urgent task"
        subject = "Urgent"
        message_id = "msg333"

        response_json = '''[
            {"title": "Urgent task", "priority": "critical", "confidence": 0.9, "excerpt": "Urgent task"}
        ]'''
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 1

        suggestions = list_suggestions(conn)
        assert len(suggestions) == 1
        assert suggestions[0]['priority'] == 'medium'


class TestExtractionTimeout:
    """Tests for extraction timeout behavior."""

    def test_timeout_returns_zero(self, conn):
        """Test that slow extraction times out and returns 0."""
        email_body = "Test email"
        subject = "Test"
        message_id = "msg444"

        # Create mock that sleeps longer than timeout
        mock_client = MagicMock()
        mock_client.messages.create.side_effect = lambda **kwargs: time.sleep(60)

        # Patch EXTRACTION_TIMEOUT for fast test
        from local_agent.indexing import email_suggestions
        original_timeout = email_suggestions.EXTRACTION_TIMEOUT
        email_suggestions.EXTRACTION_TIMEOUT = 0.5  # 500ms timeout

        try:
            count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

            assert count == 0  # Timeout occurred

            suggestions = list_suggestions(conn)
            assert len(suggestions) == 0
        finally:
            # Restore original timeout
            email_suggestions.EXTRACTION_TIMEOUT = original_timeout

    def test_normal_speed_succeeds(self, conn):
        """Test that instant response completes successfully."""
        email_body = "Quick task"
        subject = "Quick"
        message_id = "msg555"

        response_json = '''[
            {"title": "Quick task", "priority": "high", "confidence": 0.9, "excerpt": "Quick task"}
        ]'''
        mock_client = make_mock_client(response_json)

        count = extract_email_suggestions(email_body, subject, message_id, conn, mock_client)

        assert count == 1

        suggestions = list_suggestions(conn)
        assert len(suggestions) == 1
        assert suggestions[0]['title'] == "Quick task"
