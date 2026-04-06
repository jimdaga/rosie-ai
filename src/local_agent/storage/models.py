"""Message data models and database operations."""
import sqlite3


def insert_message(
    conn: sqlite3.Connection,
    message_id: str,
    thread_id: str,
    from_addr: str,
    to_addr: str,
    cc_addr: str | None,
    subject: str,
    date: int,
    body_text: str
) -> None:
    """Insert or replace a message in the database.

    Args:
        conn: SQLite connection
        message_id: Unique message identifier
        thread_id: Thread identifier for grouping related messages
        from_addr: Sender email address
        to_addr: Recipient email address(es)
        cc_addr: CC email address(es), can be None
        subject: Email subject line
        date: Unix timestamp of the message
        body_text: Plain text body of the message
    """
    conn.execute(
        """
        INSERT OR REPLACE INTO messages
        (message_id, thread_id, from_addr, to_addr, cc_addr, subject, date, body_text)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (message_id, thread_id, from_addr, to_addr, cc_addr, subject, date, body_text)
    )
    conn.commit()


def message_exists(conn: sqlite3.Connection, message_id: str) -> bool:
    """Check if a message already exists in the database."""
    cursor = conn.execute(
        "SELECT 1 FROM messages WHERE message_id = ? LIMIT 1",
        (message_id,)
    )
    return cursor.fetchone() is not None


def get_message_by_id(conn: sqlite3.Connection, message_id: str) -> dict | None:
    """Get a message by its message_id.

    Args:
        conn: SQLite connection
        message_id: Unique message identifier

    Returns:
        Message data as dict, or None if not found
    """
    cursor = conn.execute(
        "SELECT * FROM messages WHERE message_id = ?",
        (message_id,)
    )
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(row)


def get_messages_by_thread(conn: sqlite3.Connection, thread_id: str) -> list[dict]:
    """Get all messages for a given thread_id, ordered by date DESC.

    Args:
        conn: SQLite connection
        thread_id: Thread identifier

    Returns:
        List of message dicts, ordered newest first
    """
    cursor = conn.execute(
        "SELECT * FROM messages WHERE thread_id = ? ORDER BY date DESC",
        (thread_id,)
    )
    return [dict(row) for row in cursor.fetchall()]


def update_sync_state(conn: sqlite3.Connection, last_synced_at: int, last_history_id: str) -> None:
    """Update the sync state with new values.

    Args:
        conn: SQLite connection
        last_synced_at: Unix timestamp of last sync
        last_history_id: Gmail history ID from last sync
    """
    conn.execute(
        "UPDATE sync_state SET last_synced_at = ?, last_history_id = ? WHERE id = 1",
        (last_synced_at, last_history_id)
    )
    conn.commit()


def get_sync_state(conn: sqlite3.Connection) -> dict:
    """Get the current sync state.

    Args:
        conn: SQLite connection

    Returns:
        Sync state dict with last_synced_at and last_history_id
    """
    cursor = conn.execute("SELECT * FROM sync_state WHERE id = 1")
    row = cursor.fetchone()
    return dict(row)


def get_all_messages(conn: sqlite3.Connection) -> list[dict]:
    """Get all messages from the database, ordered by date DESC.

    Args:
        conn: SQLite connection

    Returns:
        List of message dicts, ordered newest first
    """
    cursor = conn.execute("SELECT * FROM messages ORDER BY date DESC")
    return [dict(row) for row in cursor.fetchall()]
