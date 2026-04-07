import pytest
import sqlite3
from local_agent.storage.database import init_schema
from local_agent.storage.models import (
    create_suggestion,
    list_suggestions,
    get_suggestion_count,
    approve_suggestion,
    dismiss_suggestion,
    is_duplicate_suggestion,
    create_todo,
    list_todos,
)


@pytest.fixture
def conn():
    """Create in-memory SQLite connection with schema initialized."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    yield conn
    conn.close()


class TestSuggestionCRUD:
    """Tests for suggestion CRUD operations."""

    def test_create_suggestion_returns_id(self, conn):
        """Test that create_suggestion returns int > 0."""
        suggestion_id = create_suggestion(
            conn,
            title="Review the PR",
            priority="high",
            source="email",
            source_ref="msg:123",
            source_doc_id="email123"
        )
        assert isinstance(suggestion_id, int)
        assert suggestion_id > 0

    def test_list_suggestions_empty(self, conn):
        """Test that list_suggestions returns [] on empty table."""
        suggestions = list_suggestions(conn)
        assert suggestions == []

    def test_list_suggestions_filters_by_status(self, conn):
        """Test that list_suggestions can filter by status."""
        # Create 2 suggestions
        id1 = create_suggestion(conn, "Suggestion 1", "high", "email")
        id2 = create_suggestion(conn, "Suggestion 2", "medium", "doc")

        # Dismiss one
        dismiss_suggestion(conn, id2)

        # List pending
        pending = list_suggestions(conn, status='pending')
        assert len(pending) == 1
        assert pending[0]['id'] == id1
        assert pending[0]['status'] == 'pending'

        # List dismissed
        dismissed = list_suggestions(conn, status='dismissed')
        assert len(dismissed) == 1
        assert dismissed[0]['id'] == id2
        assert dismissed[0]['status'] == 'dismissed'

    def test_get_suggestion_count_pending(self, conn):
        """Test that get_suggestion_count returns correct count."""
        # Create 3 suggestions
        create_suggestion(conn, "Suggestion 1", "high", "email")
        create_suggestion(conn, "Suggestion 2", "medium", "doc")
        id3 = create_suggestion(conn, "Suggestion 3", "low", "email")

        # Dismiss one
        dismiss_suggestion(conn, id3)

        # Count pending
        pending_count = get_suggestion_count(conn, status='pending')
        assert pending_count == 2

        # Count dismissed
        dismissed_count = get_suggestion_count(conn, status='dismissed')
        assert dismissed_count == 1

        # Count all
        total_count = get_suggestion_count(conn)
        assert total_count == 3

    def test_approve_creates_todo(self, conn):
        """Test that approve_suggestion creates a todo with source='ai'."""
        # Create suggestion
        suggestion_id = create_suggestion(
            conn,
            title="Review design doc",
            priority="high",
            source="doc",
            source_ref="Design Review",
            source_doc_id="doc123"
        )

        # Approve it
        todo_id = approve_suggestion(conn, suggestion_id)
        assert isinstance(todo_id, int)
        assert todo_id > 0

        # Check that todo was created
        todos = list_todos(conn)
        assert len(todos) == 1
        assert todos[0]['id'] == todo_id
        assert todos[0]['title'] == "Review design doc"
        assert todos[0]['source'] == 'ai'
        assert todos[0]['priority'] == 'high'
        assert todos[0]['source_ref'] == "Design Review"
        assert todos[0]['source_doc_id'] == "doc123"

        # Check that suggestion status changed
        suggestions = list_suggestions(conn, status='approved')
        assert len(suggestions) == 1
        assert suggestions[0]['id'] == suggestion_id
        assert suggestions[0]['status'] == 'approved'
        assert suggestions[0]['processed_at'] is not None

    def test_dismiss_marks_dismissed(self, conn):
        """Test that dismiss_suggestion marks status as dismissed."""
        # Create suggestion
        suggestion_id = create_suggestion(conn, "Low priority task", "low", "email")

        # Dismiss it
        result = dismiss_suggestion(conn, suggestion_id)
        assert result is True

        # Check status
        suggestions = list_suggestions(conn, status='dismissed')
        assert len(suggestions) == 1
        assert suggestions[0]['id'] == suggestion_id
        assert suggestions[0]['status'] == 'dismissed'
        assert suggestions[0]['processed_at'] is not None

    def test_dismiss_nonexistent_returns_false(self, conn):
        """Test that dismiss_suggestion returns False for nonexistent ID."""
        result = dismiss_suggestion(conn, 999)
        assert result is False


class TestDeduplication:
    """Tests for suggestion deduplication."""

    def test_exact_duplicate_detected(self, conn):
        """Test that exact duplicate titles are detected."""
        # Create a todo
        create_todo(conn, "Review PR", "user")

        # Check for duplicate
        is_dup = is_duplicate_suggestion(conn, "Review PR")
        assert is_dup is True

    def test_fuzzy_duplicate_detected(self, conn):
        """Test that fuzzy matches are detected with 0.85+ threshold."""
        # Create a todo
        create_todo(conn, "Review the design document", "user")

        # Check for fuzzy match (similarity should be >= 0.85)
        is_dup = is_duplicate_suggestion(conn, "Review design document")
        assert is_dup is True

    def test_different_title_not_duplicate(self, conn):
        """Test that different titles are not detected as duplicates."""
        # Create a todo
        create_todo(conn, "Review PR", "user")

        # Check for different title
        is_dup = is_duplicate_suggestion(conn, "Deploy to prod")
        assert is_dup is False

    def test_checks_dismissed_suggestions(self, conn):
        """Test that deduplication checks dismissed suggestions."""
        # Create and dismiss a suggestion
        suggestion_id = create_suggestion(conn, "Review design doc", "high", "doc")
        dismiss_suggestion(conn, suggestion_id)

        # Check for duplicate (should still detect dismissed suggestion)
        is_dup = is_duplicate_suggestion(conn, "Review design doc")
        assert is_dup is True

    def test_checks_pending_suggestions(self, conn):
        """Test that deduplication checks pending suggestions."""
        # Create a pending suggestion
        create_suggestion(conn, "Review architecture", "medium", "email")

        # Check for duplicate
        is_dup = is_duplicate_suggestion(conn, "Review architecture")
        assert is_dup is True
