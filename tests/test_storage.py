import pytest
import sqlite3
from pathlib import Path
from local_agent.storage.database import get_db_connection, init_schema
from local_agent.storage.models import (
    insert_message,
    get_message_by_id,
    get_messages_by_thread,
    update_sync_state,
    get_sync_state,
)


def test_db_connection_wal_mode(tmp_db_path):
    """Test that get_db_connection returns connection with WAL mode enabled."""
    conn = get_db_connection(tmp_db_path)
    cursor = conn.execute("PRAGMA journal_mode")
    result = cursor.fetchone()[0]
    conn.close()
    assert result.lower() == 'wal'


def test_db_connection_busy_timeout(tmp_db_path):
    """Test that get_db_connection sets busy_timeout to 5000."""
    conn = get_db_connection(tmp_db_path)
    cursor = conn.execute("PRAGMA busy_timeout")
    result = cursor.fetchone()[0]
    conn.close()
    assert result == 5000


def test_db_connection_synchronous(tmp_db_path):
    """Test that get_db_connection sets synchronous to NORMAL."""
    conn = get_db_connection(tmp_db_path)
    cursor = conn.execute("PRAGMA synchronous")
    result = cursor.fetchone()[0]
    conn.close()
    # NORMAL mode is value 1
    assert result == 1


def test_init_schema_creates_messages_table(db_conn):
    """Test that init_schema creates messages table with correct columns."""
    cursor = db_conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='messages'")
    result = cursor.fetchone()
    assert result is not None
    sql = result[0]
    # Check for all required columns
    assert 'message_id' in sql
    assert 'thread_id' in sql
    assert 'from_addr' in sql
    assert 'to_addr' in sql
    assert 'cc_addr' in sql
    assert 'subject' in sql
    assert 'date' in sql
    assert 'body_text' in sql
    assert 'received_at' in sql


def test_init_schema_creates_sync_state_table(db_conn):
    """Test that init_schema creates sync_state table with correct columns."""
    cursor = db_conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='sync_state'")
    result = cursor.fetchone()
    assert result is not None
    sql = result[0]
    assert 'id' in sql
    assert 'last_synced_at' in sql
    assert 'last_history_id' in sql


def test_init_schema_creates_idx_messages_date(db_conn):
    """Test that init_schema creates index on messages(date)."""
    cursor = db_conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name='idx_messages_date'")
    result = cursor.fetchone()
    assert result is not None


def test_init_schema_creates_idx_messages_thread(db_conn):
    """Test that init_schema creates index on messages(thread_id)."""
    cursor = db_conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name='idx_messages_thread'")
    result = cursor.fetchone()
    assert result is not None


def test_sync_state_initialized_with_single_row(db_conn):
    """Test that sync_state has exactly one row with id=1 after init_schema."""
    cursor = db_conn.execute("SELECT COUNT(*) FROM sync_state")
    count = cursor.fetchone()[0]
    assert count == 1

    cursor = db_conn.execute("SELECT id FROM sync_state")
    row_id = cursor.fetchone()[0]
    assert row_id == 1


def test_insert_and_get_message(db_conn):
    """Test that insert_message stores a message and get_message_by_id retrieves it with all fields matching."""
    message_data = {
        'message_id': 'msg123',
        'thread_id': 'thread456',
        'from_addr': 'sender@example.com',
        'to_addr': 'recipient@example.com',
        'cc_addr': 'cc@example.com',
        'subject': 'Test Subject',
        'date': 1672531200,  # Unix timestamp
        'body_text': 'This is a test message body'
    }

    insert_message(
        db_conn,
        message_data['message_id'],
        message_data['thread_id'],
        message_data['from_addr'],
        message_data['to_addr'],
        message_data['cc_addr'],
        message_data['subject'],
        message_data['date'],
        message_data['body_text']
    )

    retrieved = get_message_by_id(db_conn, 'msg123')
    assert retrieved is not None
    assert retrieved['message_id'] == message_data['message_id']
    assert retrieved['thread_id'] == message_data['thread_id']
    assert retrieved['from_addr'] == message_data['from_addr']
    assert retrieved['to_addr'] == message_data['to_addr']
    assert retrieved['cc_addr'] == message_data['cc_addr']
    assert retrieved['subject'] == message_data['subject']
    assert retrieved['date'] == message_data['date']
    assert retrieved['body_text'] == message_data['body_text']


def test_insert_message_duplicate_does_not_raise(db_conn):
    """Test that insert_message with duplicate message_id does not raise (upsert or ignore)."""
    message_data = {
        'message_id': 'msg_duplicate',
        'thread_id': 'thread1',
        'from_addr': 'sender@example.com',
        'to_addr': 'recipient@example.com',
        'cc_addr': None,
        'subject': 'Original Subject',
        'date': 1672531200,
        'body_text': 'Original body'
    }

    # First insert
    insert_message(
        db_conn,
        message_data['message_id'],
        message_data['thread_id'],
        message_data['from_addr'],
        message_data['to_addr'],
        message_data['cc_addr'],
        message_data['subject'],
        message_data['date'],
        message_data['body_text']
    )

    # Second insert with same message_id (should not raise)
    insert_message(
        db_conn,
        message_data['message_id'],
        message_data['thread_id'],
        message_data['from_addr'],
        message_data['to_addr'],
        message_data['cc_addr'],
        'Updated Subject',  # Different subject
        message_data['date'],
        'Updated body'
    )

    # Verify message exists (implementation decides if it's replaced or ignored)
    retrieved = get_message_by_id(db_conn, 'msg_duplicate')
    assert retrieved is not None


def test_get_messages_by_thread(db_conn):
    """Test that get_messages_by_thread returns all messages for a given thread_id ordered by date DESC."""
    # Insert multiple messages in same thread
    messages = [
        ('msg1', 'thread_test', 'sender1@example.com', 'to@example.com', None, 'Subject 1', 1672531200, 'Body 1'),
        ('msg2', 'thread_test', 'sender2@example.com', 'to@example.com', None, 'Subject 2', 1672531300, 'Body 2'),
        ('msg3', 'thread_test', 'sender3@example.com', 'to@example.com', None, 'Subject 3', 1672531100, 'Body 3'),
        ('msg4', 'other_thread', 'sender4@example.com', 'to@example.com', None, 'Subject 4', 1672531400, 'Body 4'),
    ]

    for msg in messages:
        insert_message(db_conn, *msg)

    thread_messages = get_messages_by_thread(db_conn, 'thread_test')

    # Should return 3 messages from thread_test
    assert len(thread_messages) == 3

    # Should be ordered by date DESC (newest first)
    assert thread_messages[0]['message_id'] == 'msg2'  # date: 1672531300
    assert thread_messages[1]['message_id'] == 'msg1'  # date: 1672531200
    assert thread_messages[2]['message_id'] == 'msg3'  # date: 1672531100


def test_update_sync_state(db_conn):
    """Test that update_sync_state updates last_synced_at and last_history_id."""
    new_synced_at = 1672531200
    new_history_id = 'hist123'

    update_sync_state(db_conn, new_synced_at, new_history_id)

    sync_state = get_sync_state(db_conn)
    assert sync_state['last_synced_at'] == new_synced_at
    assert sync_state['last_history_id'] == new_history_id


def test_get_sync_state(db_conn):
    """Test that get_sync_state returns current sync state (last_synced_at, last_history_id)."""
    sync_state = get_sync_state(db_conn)

    # Initial state should have None values
    assert sync_state is not None
    assert 'last_synced_at' in sync_state
    assert 'last_history_id' in sync_state

    # Initially should be None
    assert sync_state['last_synced_at'] is None
    assert sync_state['last_history_id'] is None


# ============================================================================
# Phase 6 Wave 0 test stubs - await Plan 01 implementation
# ============================================================================
# NOTE: Imports deferred to test functions to avoid ImportError during collection
# All tests marked xfail until Plan 01 implements the required functions

# Schema migration tests (6 tests)

@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_schema_migration_sets_user_version(db_conn):
    """Test that schema migration sets user_version to 2."""
    user_version = db_conn.execute("PRAGMA user_version").fetchone()[0]
    assert user_version == 2


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_schema_migration_creates_task_notes_table(db_conn):
    """Test that schema migration creates task_notes table with correct columns."""
    cursor = db_conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='task_notes'")
    result = cursor.fetchone()
    assert result is not None, "task_notes table does not exist"

    # Verify columns
    cursor = db_conn.execute("PRAGMA table_info(task_notes)")
    columns = {row[1] for row in cursor.fetchall()}
    assert 'id' in columns
    assert 'todo_id' in columns
    assert 'content' in columns
    assert 'author' in columns
    assert 'created_at' in columns


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_schema_migration_creates_task_notes_index(db_conn):
    """Test that schema migration creates idx_task_notes_todo index."""
    cursor = db_conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND name='idx_task_notes_todo'")
    result = cursor.fetchone()
    assert result is not None, "idx_task_notes_todo index does not exist"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_schema_migration_idempotent(db_conn):
    """Test that schema migration can be run multiple times without error."""
    # Schema already initialized by db_conn fixture
    # Call init_schema again
    from local_agent.storage.database import init_schema
    try:
        init_schema(db_conn)
    except Exception as e:
        pytest.fail(f"init_schema raised exception on second call: {e}")


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_schema_migration_foreign_key_cascade(db_conn):
    """Test that deleting a todo cascades to delete its notes."""
    from local_agent.storage.models import create_todo

    # Create a todo
    todo_id = create_todo(db_conn, title="Test task", source="user")

    # Insert a note via raw SQL
    db_conn.execute(
        "INSERT INTO task_notes (todo_id, content, author, created_at) VALUES (?, ?, ?, datetime('now'))",
        (todo_id, "Test note", "user")
    )
    db_conn.commit()

    # Verify note exists
    cursor = db_conn.execute("SELECT COUNT(*) FROM task_notes WHERE todo_id = ?", (todo_id,))
    count_before = cursor.fetchone()[0]
    assert count_before == 1, "Note was not created"

    # Delete the todo
    from local_agent.storage.models import delete_todo
    delete_todo(db_conn, todo_id)

    # Verify note is also deleted (cascade)
    cursor = db_conn.execute("SELECT COUNT(*) FROM task_notes WHERE todo_id = ?", (todo_id,))
    count_after = cursor.fetchone()[0]
    assert count_after == 0, "Note was not cascaded on delete"


# Note CRUD tests (4 tests)

@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_add_note(db_conn):
    """Test that add_note creates a note and returns an int > 0."""
    from local_agent.storage.models import create_todo, add_note

    todo_id = create_todo(db_conn, title="Test task", source="user")
    note_id = add_note(db_conn, todo_id, "test note", "user")

    assert isinstance(note_id, int)
    assert note_id > 0


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_add_note_ai_author(db_conn):
    """Test that add_note correctly stores AI author."""
    from local_agent.storage.models import create_todo, add_note

    todo_id = create_todo(db_conn, title="Test task", source="user")
    note_id = add_note(db_conn, todo_id, "ai note", "ai")

    # Verify author via raw SQL
    cursor = db_conn.execute("SELECT author FROM task_notes WHERE id = ?", (note_id,))
    result = cursor.fetchone()
    assert result is not None
    assert result[0] == "ai"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_list_notes_newest_first(db_conn):
    """Test that list_notes returns notes ordered by created_at DESC."""
    from local_agent.storage.models import create_todo, list_notes

    todo_id = create_todo(db_conn, title="Test task", source="user")

    # Insert 2 notes with explicit timestamps for deterministic ordering
    db_conn.execute(
        "INSERT INTO task_notes (todo_id, content, author, created_at) VALUES (?, ?, ?, ?)",
        (todo_id, "older note", "user", "2026-04-01 10:00:00")
    )
    db_conn.execute(
        "INSERT INTO task_notes (todo_id, content, author, created_at) VALUES (?, ?, ?, ?)",
        (todo_id, "newer note", "user", "2026-04-01 11:00:00")
    )
    db_conn.commit()

    notes = list_notes(db_conn, todo_id)
    assert len(notes) >= 2
    # First note should have later timestamp
    assert notes[0]['content'] == "newer note"
    assert notes[1]['content'] == "older note"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_list_notes_empty(db_conn):
    """Test that list_notes returns empty list for todo with no notes."""
    from local_agent.storage.models import create_todo, list_notes

    todo_id = create_todo(db_conn, title="Test task", source="user")
    notes = list_notes(db_conn, todo_id)

    assert notes == []


# update_todo tests (4 tests)

@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_update_todo_title(db_conn):
    """Test that update_todo can update title only."""
    from local_agent.storage.models import create_todo, update_todo

    todo_id = create_todo(db_conn, title="Original title", source="user")
    original_priority = db_conn.execute("SELECT priority FROM todos WHERE id = ?", (todo_id,)).fetchone()[0]

    result = update_todo(db_conn, todo_id, title="New title")
    assert result is True

    # Verify via raw SQL
    cursor = db_conn.execute("SELECT title, priority FROM todos WHERE id = ?", (todo_id,))
    row = cursor.fetchone()
    assert row[0] == "New title"
    assert row[1] == original_priority, "Priority should not have changed"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_update_todo_priority(db_conn):
    """Test that update_todo can update priority only."""
    from local_agent.storage.models import create_todo, update_todo

    todo_id = create_todo(db_conn, title="Test task", source="user")
    original_title = db_conn.execute("SELECT title FROM todos WHERE id = ?", (todo_id,)).fetchone()[0]

    result = update_todo(db_conn, todo_id, priority="high")
    assert result is True

    # Verify via raw SQL
    cursor = db_conn.execute("SELECT title, priority FROM todos WHERE id = ?", (todo_id,))
    row = cursor.fetchone()
    assert row[0] == original_title, "Title should not have changed"
    assert row[1] == "high"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_update_todo_both(db_conn):
    """Test that update_todo can update both title and priority."""
    from local_agent.storage.models import create_todo, update_todo

    todo_id = create_todo(db_conn, title="Original", source="user")
    result = update_todo(db_conn, todo_id, title="Updated", priority="low")
    assert result is True

    # Verify via raw SQL
    cursor = db_conn.execute("SELECT title, priority FROM todos WHERE id = ?", (todo_id,))
    row = cursor.fetchone()
    assert row[0] == "Updated"
    assert row[1] == "low"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_update_todo_not_found(db_conn):
    """Test that update_todo returns False for non-existent todo."""
    from local_agent.storage.models import update_todo

    result = update_todo(db_conn, 9999)
    assert result is False


# get_todo_by_id tests (2 tests)

@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_get_todo_by_id(db_conn):
    """Test that get_todo_by_id returns dict with all required keys."""
    from local_agent.storage.models import create_todo, get_todo_by_id

    todo_id = create_todo(db_conn, title="Test task", source="user")
    todo = get_todo_by_id(db_conn, todo_id)

    assert todo is not None
    assert isinstance(todo, dict)
    assert 'id' in todo
    assert 'title' in todo
    assert 'status' in todo
    assert 'priority' in todo
    assert todo['id'] == todo_id
    assert todo['title'] == "Test task"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_get_todo_by_id_not_found(db_conn):
    """Test that get_todo_by_id returns None for non-existent todo."""
    from local_agent.storage.models import get_todo_by_id

    todo = get_todo_by_id(db_conn, 9999)
    assert todo is None


# get_source_url tests (4 tests)

@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_get_source_url_gmail():
    """Test that get_source_url returns Gmail URL for email tasks."""
    from local_agent.storage.models import get_source_url

    task = {
        "source": "ai",
        "source_ref": "msg:123",
        "source_doc_id": "abc"
    }
    url = get_source_url(task)
    assert url == "https://mail.google.com/mail/u/0/#inbox/abc"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_get_source_url_gdoc():
    """Test that get_source_url returns Google Docs URL for doc tasks."""
    from local_agent.storage.models import get_source_url

    task = {
        "source": "ai",
        "source_ref": "doc:123",
        "source_doc_id": "abc"
    }
    url = get_source_url(task)
    assert url == "https://docs.google.com/document/d/abc/edit"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_get_source_url_user_task():
    """Test that get_source_url returns None for user-created tasks."""
    from local_agent.storage.models import get_source_url

    task = {
        "source": "user",
        "source_ref": None,
        "source_doc_id": None
    }
    url = get_source_url(task)
    assert url is None


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 01 implementation")
def test_get_source_url_missing_doc_id():
    """Test that get_source_url returns None when source_doc_id is missing."""
    from local_agent.storage.models import get_source_url

    task = {
        "source": "ai",
        "source_doc_id": None,
        "source_ref": "msg:123"
    }
    url = get_source_url(task)
    assert url is None


# ============================================================================
# Phase 7 Plan 01 - Calendar event_id tests
# ============================================================================


def test_schema_v3_adds_event_id_column(db_conn):
    """Test that schema migration v3 adds event_id column to todos table."""
    # Check that user_version is at least 3 (may be higher due to later migrations)
    user_version = db_conn.execute("PRAGMA user_version").fetchone()[0]
    assert user_version >= 3

    # Verify event_id column exists
    cursor = db_conn.execute("PRAGMA table_info(todos)")
    columns = {row[1] for row in cursor.fetchall()}
    assert 'event_id' in columns


def test_create_todo_with_event_id(db_conn):
    """Test that create_todo with event_id stores and retrieves correctly."""
    from local_agent.storage.models import create_todo, get_todo_by_id

    todo_id = create_todo(
        db_conn,
        title="Prepare presentation",
        source="user",
        event_id="cal_event_123"
    )

    todo = get_todo_by_id(db_conn, todo_id)
    assert todo is not None
    assert todo['event_id'] == 'cal_event_123'


def test_update_todo_with_event_id(db_conn):
    """Test that update_todo can update event_id field."""
    from local_agent.storage.models import create_todo, update_todo, get_todo_by_id

    todo_id = create_todo(db_conn, title="Test task", source="user")

    # Update with event_id
    result = update_todo(db_conn, todo_id, event_id="new_event_456")
    assert result is True

    # Verify
    todo = get_todo_by_id(db_conn, todo_id)
    assert todo['event_id'] == 'new_event_456'


def test_clear_event_link(db_conn):
    """Test that clear_event_link sets event_id to NULL."""
    from local_agent.storage.models import create_todo, clear_event_link, get_todo_by_id

    # Create todo with event_id
    todo_id = create_todo(
        db_conn,
        title="Meeting prep",
        source="user",
        event_id="event_789"
    )

    # Clear the link
    result = clear_event_link(db_conn, todo_id)
    assert result is True

    # Verify event_id is NULL
    todo = get_todo_by_id(db_conn, todo_id)
    assert todo['event_id'] is None


def test_clear_event_link_not_found(db_conn):
    """Test that clear_event_link returns False for non-existent todo."""
    from local_agent.storage.models import clear_event_link

    result = clear_event_link(db_conn, 9999)
    assert result is False
