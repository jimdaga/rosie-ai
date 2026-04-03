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
    """Insert or replace a message in the database."""
    raise NotImplementedError("RED phase - tests should fail")


def get_message_by_id(conn: sqlite3.Connection, message_id: str) -> dict | None:
    """Get a message by its message_id."""
    raise NotImplementedError("RED phase - tests should fail")


def get_messages_by_thread(conn: sqlite3.Connection, thread_id: str) -> list[dict]:
    """Get all messages for a given thread_id, ordered by date DESC."""
    raise NotImplementedError("RED phase - tests should fail")


def update_sync_state(conn: sqlite3.Connection, last_synced_at: int, last_history_id: str) -> None:
    """Update the sync state with new values."""
    raise NotImplementedError("RED phase - tests should fail")


def get_sync_state(conn: sqlite3.Connection) -> dict:
    """Get the current sync state."""
    raise NotImplementedError("RED phase - tests should fail")
