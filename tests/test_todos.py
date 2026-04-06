import pytest
import sqlite3
import time
from local_agent.storage.database import init_schema
from local_agent.storage.models import (
    create_todo,
    list_todos,
    update_todo_status,
    delete_todo,
    get_todo_counts,
    doc_already_processed,
    mark_doc_processed,
)


@pytest.fixture
def conn():
    """Create in-memory SQLite connection with schema initialized."""
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    conn.row_factory = sqlite3.Row
    init_schema(conn)
    yield conn
    conn.close()


class TestCreateTodo:
    """Tests for create_todo function."""

    def test_creates_and_returns_id(self, conn):
        """Test that create_todo creates a new todo and returns its id."""
        todo_id = create_todo(conn, "Test todo", "user")
        assert isinstance(todo_id, int)
        assert todo_id > 0

    def test_defaults_to_pending_status(self, conn):
        """Test that newly created todos default to pending status."""
        todo_id = create_todo(conn, "Test todo", "user")
        cursor = conn.execute("SELECT status FROM todos WHERE id = ?", (todo_id,))
        row = cursor.fetchone()
        assert row['status'] == 'pending'

    def test_defaults_to_medium_priority(self, conn):
        """Test that newly created todos default to medium priority."""
        todo_id = create_todo(conn, "Test todo", "user")
        cursor = conn.execute("SELECT priority FROM todos WHERE id = ?", (todo_id,))
        row = cursor.fetchone()
        assert row['priority'] == 'medium'

    def test_user_source(self, conn):
        """Test that user source is correctly set."""
        todo_id = create_todo(conn, "Test todo", "user")
        cursor = conn.execute("SELECT source FROM todos WHERE id = ?", (todo_id,))
        row = cursor.fetchone()
        assert row['source'] == 'user'

    def test_null_refs_by_default(self, conn):
        """Test that source_ref and source_doc_id are null by default."""
        todo_id = create_todo(conn, "Test todo", "user")
        cursor = conn.execute("SELECT source_ref, source_doc_id FROM todos WHERE id = ?", (todo_id,))
        row = cursor.fetchone()
        assert row['source_ref'] is None
        assert row['source_doc_id'] is None

    def test_ai_source_with_ref(self, conn):
        """Test that ai source can be set with references."""
        todo_id = create_todo(
            conn,
            "AI generated todo",
            "ai",
            priority='high',
            source_ref="line 42",
            source_doc_id="doc123"
        )
        cursor = conn.execute(
            "SELECT source, priority, source_ref, source_doc_id FROM todos WHERE id = ?",
            (todo_id,)
        )
        row = cursor.fetchone()
        assert row['source'] == 'ai'
        assert row['priority'] == 'high'
        assert row['source_ref'] == 'line 42'
        assert row['source_doc_id'] == 'doc123'


class TestListTodos:
    """Tests for list_todos function."""

    def test_empty_list(self, conn):
        """Test that list_todos returns empty list when no todos exist."""
        todos = list_todos(conn)
        assert todos == []

    def test_ordered_by_priority(self, conn):
        """Test that todos are ordered by status (pending first), then priority (high>med>low), then created_at desc."""
        # Create todos with different priorities
        id_low = create_todo(conn, "Low priority", "user", priority='low')
        id_high = create_todo(conn, "High priority", "user", priority='high')
        id_med = create_todo(conn, "Medium priority", "user", priority='medium')

        todos = list_todos(conn)

        # Should be ordered: high, medium, low
        assert len(todos) == 3
        assert todos[0]['id'] == id_high
        assert todos[1]['id'] == id_med
        assert todos[2]['id'] == id_low

    def test_filter_by_status(self, conn):
        """Test that list_todos can filter by status."""
        id1 = create_todo(conn, "Todo 1", "user")
        id2 = create_todo(conn, "Todo 2", "user")

        # Mark one as done
        update_todo_status(conn, id2, 'done')

        pending_todos = list_todos(conn, status='pending')
        done_todos = list_todos(conn, status='done')

        assert len(pending_todos) == 1
        assert pending_todos[0]['id'] == id1

        assert len(done_todos) == 1
        assert done_todos[0]['id'] == id2

    def test_filter_by_source(self, conn):
        """Test that list_todos can filter by source."""
        id_user = create_todo(conn, "User todo", "user")
        id_ai = create_todo(conn, "AI todo", "ai")

        user_todos = list_todos(conn, source='user')
        ai_todos = list_todos(conn, source='ai')

        assert len(user_todos) == 1
        assert user_todos[0]['id'] == id_user

        assert len(ai_todos) == 1
        assert ai_todos[0]['id'] == id_ai

    def test_pending_before_done(self, conn):
        """Test that pending todos are listed before done todos."""
        id1 = create_todo(conn, "Todo 1", "user", priority='low')
        id2 = create_todo(conn, "Todo 2", "user", priority='high')

        # Mark the high priority one as done
        update_todo_status(conn, id2, 'done')

        todos = list_todos(conn)

        # Pending (low priority) should come before done (high priority)
        assert len(todos) == 2
        assert todos[0]['id'] == id1
        assert todos[0]['status'] == 'pending'
        assert todos[1]['id'] == id2
        assert todos[1]['status'] == 'done'


class TestUpdateTodoStatus:
    """Tests for update_todo_status function."""

    def test_mark_done_sets_completed_at(self, conn):
        """Test that marking todo as done sets completed_at timestamp."""
        todo_id = create_todo(conn, "Test todo", "user")

        # Mark as done
        result = update_todo_status(conn, todo_id, 'done')
        assert result is True

        cursor = conn.execute("SELECT status, completed_at FROM todos WHERE id = ?", (todo_id,))
        row = cursor.fetchone()
        assert row['status'] == 'done'
        assert row['completed_at'] is not None
        assert isinstance(row['completed_at'], int)

    def test_mark_pending_clears_completed_at(self, conn):
        """Test that marking todo as pending clears completed_at timestamp."""
        todo_id = create_todo(conn, "Test todo", "user")

        # Mark as done first
        update_todo_status(conn, todo_id, 'done')

        # Mark back to pending
        result = update_todo_status(conn, todo_id, 'pending')
        assert result is True

        cursor = conn.execute("SELECT status, completed_at FROM todos WHERE id = ?", (todo_id,))
        row = cursor.fetchone()
        assert row['status'] == 'pending'
        assert row['completed_at'] is None

    def test_nonexistent_returns_false(self, conn):
        """Test that updating nonexistent todo returns False."""
        result = update_todo_status(conn, 9999, 'done')
        assert result is False


class TestDeleteTodo:
    """Tests for delete_todo function."""

    def test_deletes_todo(self, conn):
        """Test that delete_todo removes the todo from the database."""
        todo_id = create_todo(conn, "Test todo", "user")

        result = delete_todo(conn, todo_id)
        assert result is True

        cursor = conn.execute("SELECT COUNT(*) FROM todos WHERE id = ?", (todo_id,))
        count = cursor.fetchone()[0]
        assert count == 0

    def test_nonexistent_returns_false(self, conn):
        """Test that deleting nonexistent todo returns False."""
        result = delete_todo(conn, 9999)
        assert result is False


class TestGetTodoCounts:
    """Tests for get_todo_counts function."""

    def test_counts_pending_and_done(self, conn):
        """Test that get_todo_counts returns correct counts for pending and done todos."""
        create_todo(conn, "Todo 1", "user")
        create_todo(conn, "Todo 2", "user")
        id3 = create_todo(conn, "Todo 3", "user")

        # Mark one as done
        update_todo_status(conn, id3, 'done')

        counts = get_todo_counts(conn)
        assert counts['pending'] == 2
        assert counts['done'] == 1

    def test_empty_returns_zeros(self, conn):
        """Test that get_todo_counts returns zeros when no todos exist."""
        counts = get_todo_counts(conn)
        assert counts['pending'] == 0
        assert counts['done'] == 0


class TestProcessedDocs:
    """Tests for doc_already_processed and mark_doc_processed functions."""

    def test_not_processed(self, conn):
        """Test that doc_already_processed returns False for unprocessed doc."""
        result = doc_already_processed(conn, "doc123")
        assert result is False

    def test_mark_and_check(self, conn):
        """Test that marking a doc as processed makes doc_already_processed return True."""
        doc_id = "doc123"

        mark_doc_processed(conn, doc_id)

        result = doc_already_processed(conn, doc_id)
        assert result is True

    def test_idempotent(self, conn):
        """Test that marking a doc as processed multiple times is idempotent."""
        doc_id = "doc123"

        mark_doc_processed(conn, doc_id)
        mark_doc_processed(conn, doc_id)  # Second call should not fail

        result = doc_already_processed(conn, doc_id)
        assert result is True
