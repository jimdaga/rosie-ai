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
