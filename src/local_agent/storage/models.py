"""Message data models and database operations."""
import sqlite3
import json
from difflib import SequenceMatcher
from local_agent.storage.encryption import encrypt_token, decrypt_token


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
    if row is None:
        return {'last_synced_at': None, 'last_history_id': None}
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


def create_todo(
    conn: sqlite3.Connection,
    title: str,
    source: str,
    priority: str = 'medium',
    source_ref: str | None = None,
    source_doc_id: str | None = None,
    event_id: str | None = None,
    due_date: int | None = None,
    description: str | None = None
) -> int:
    """Create a new todo item.

    Args:
        conn: SQLite connection
        title: Todo title/description
        source: Source of the todo ('user' or 'ai')
        priority: Priority level ('high', 'medium', or 'low'), defaults to 'medium'
        source_ref: Optional reference to source location (e.g., line number)
        source_doc_id: Optional document ID that generated this todo
        event_id: Optional calendar event ID to link this todo to
        due_date: Optional due date as unix timestamp
        description: Optional detailed description

    Returns:
        ID of the newly created todo
    """
    cursor = conn.execute(
        """
        INSERT INTO todos (title, source, priority, source_ref, source_doc_id, event_id, due_date, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (title, source, priority, source_ref, source_doc_id, event_id, due_date, description)
    )
    conn.commit()
    return cursor.lastrowid


def list_todos(
    conn: sqlite3.Connection,
    status: str | None = None,
    source: str | None = None
) -> list[dict]:
    """List todos with optional filters, ordered by status, priority, and created_at.

    Order: pending first, then done; within each status: high > medium > low priority;
    within same priority: newest first (created_at DESC).

    Args:
        conn: SQLite connection
        status: Optional status filter ('pending', 'in_progress', or 'done')
        source: Optional source filter ('user' or 'ai')

    Returns:
        List of todo dicts matching the filters
    """
    query = """
        SELECT * FROM todos
        WHERE 1=1
    """
    params = []

    if status is not None:
        query += " AND status = ?"
        params.append(status)

    if source is not None:
        query += " AND source = ?"
        params.append(source)

    # Order: pending first, in_progress second, done last;
    # within each status: high > medium > low priority; newest first
    query += """
        ORDER BY
            CASE status WHEN 'pending' THEN 0 WHEN 'in_progress' THEN 1 ELSE 2 END,
            CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 WHEN 'low' THEN 3 END,
            created_at DESC
    """

    cursor = conn.execute(query, params)
    return [dict(row) for row in cursor.fetchall()]


def update_todo_status(conn: sqlite3.Connection, todo_id: int, status: str) -> bool:
    """Update the status of a todo.

    When status is set to 'done', sets completed_at to current timestamp.
    When status is set to 'pending' or 'in_progress', clears completed_at.

    Args:
        conn: SQLite connection
        todo_id: ID of the todo to update
        status: New status ('pending', 'in_progress', or 'done')

    Returns:
        True if todo was updated, False if todo_id does not exist
    """
    if status == 'done':
        cursor = conn.execute(
            """
            UPDATE todos
            SET status = ?, completed_at = strftime('%s', 'now')
            WHERE id = ?
            """,
            (status, todo_id)
        )
    else:  # 'pending' or 'in_progress'
        cursor = conn.execute(
            """
            UPDATE todos
            SET status = ?, completed_at = NULL
            WHERE id = ?
            """,
            (status, todo_id)
        )

    conn.commit()
    return cursor.rowcount > 0


def delete_todo(conn: sqlite3.Connection, todo_id: int) -> bool:
    """Delete a todo by its ID.

    Args:
        conn: SQLite connection
        todo_id: ID of the todo to delete

    Returns:
        True if todo was deleted, False if todo_id does not exist
    """
    cursor = conn.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
    conn.commit()
    return cursor.rowcount > 0


def get_todo_counts(conn: sqlite3.Connection) -> dict:
    """Get counts of todos by status.

    Args:
        conn: SQLite connection

    Returns:
        Dict with 'pending', 'in_progress', and 'done' counts
    """
    cursor = conn.execute(
        """
        SELECT
            SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending,
            SUM(CASE WHEN status = 'in_progress' THEN 1 ELSE 0 END) as in_progress,
            SUM(CASE WHEN status = 'done' THEN 1 ELSE 0 END) as done
        FROM todos
        """
    )
    row = cursor.fetchone()
    # Handle case when table is empty (returns None, None, None)
    return {
        'pending': row[0] if row[0] is not None else 0,
        'in_progress': row[1] if row[1] is not None else 0,
        'done': row[2] if row[2] is not None else 0
    }


def doc_already_processed(conn: sqlite3.Connection, doc_id: str) -> bool:
    """Check if a document has already been processed.

    Args:
        conn: SQLite connection
        doc_id: Document identifier

    Returns:
        True if document has been processed, False otherwise
    """
    cursor = conn.execute(
        "SELECT 1 FROM processed_docs WHERE doc_id = ? LIMIT 1",
        (doc_id,)
    )
    return cursor.fetchone() is not None


def mark_doc_processed(conn: sqlite3.Connection, doc_id: str) -> None:
    """Mark a document as processed.

    Args:
        conn: SQLite connection
        doc_id: Document identifier
    """
    conn.execute(
        "INSERT OR IGNORE INTO processed_docs (doc_id) VALUES (?)",
        (doc_id,)
    )
    conn.commit()


def add_note(conn: sqlite3.Connection, todo_id: int, content: str, author: str) -> int:
    """Add a note to a task.

    Args:
        conn: SQLite connection
        todo_id: ID of the task to add note to
        content: Note content
        author: Note author ('user' or 'ai')

    Returns:
        ID of the newly created note
    """
    cursor = conn.execute(
        "INSERT INTO task_notes (todo_id, content, author) VALUES (?, ?, ?)",
        (todo_id, content, author)
    )
    conn.commit()
    return cursor.lastrowid


def list_notes(conn: sqlite3.Connection, todo_id: int) -> list[dict]:
    """List all notes for a task, ordered newest first.

    Args:
        conn: SQLite connection
        todo_id: ID of the task

    Returns:
        List of note dicts, ordered by created_at DESC
    """
    cursor = conn.execute(
        "SELECT * FROM task_notes WHERE todo_id = ? ORDER BY created_at DESC",
        (todo_id,)
    )
    return [dict(row) for row in cursor.fetchall()]


_SENTINEL = object()  # distinguishes "not passed" from None (clear a field)


def update_todo(
    conn: sqlite3.Connection,
    todo_id: int,
    title: str | None = None,
    priority: str | None = None,
    event_id: str | None = None,
    due_date=_SENTINEL,
    description=_SENTINEL
) -> bool:
    """Update a todo's fields. Pass None for due_date/description to clear them.

    Args:
        conn: SQLite connection
        todo_id: ID of the todo to update
        title: New title (optional)
        priority: New priority (optional)
        event_id: New calendar event ID (optional)
        due_date: New due date as unix timestamp, or None to clear
        description: New description text, or None to clear

    Returns:
        True if todo was updated, False if todo_id does not exist
    """
    # Build SET clause dynamically from non-None params
    updates = []
    params = []

    if title is not None:
        updates.append("title = ?")
        params.append(title)

    if priority is not None:
        updates.append("priority = ?")
        params.append(priority)

    if event_id is not None:
        updates.append("event_id = ?")
        params.append(event_id)

    if due_date is not _SENTINEL:
        updates.append("due_date = ?")
        params.append(due_date)

    if description is not _SENTINEL:
        updates.append("description = ?")
        params.append(description)

    # If no updates specified, return False
    if not updates:
        return False

    # Add todo_id to params
    params.append(todo_id)

    query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"
    cursor = conn.execute(query, params)
    conn.commit()

    return cursor.rowcount > 0


def get_todo_by_id(conn: sqlite3.Connection, todo_id: int) -> dict | None:
    """Get a single todo by ID.

    Args:
        conn: SQLite connection
        todo_id: ID of the todo

    Returns:
        Todo dict if found, None otherwise
    """
    cursor = conn.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
    row = cursor.fetchone()
    if row is None:
        return None
    return dict(row)


def clear_event_link(conn: sqlite3.Connection, todo_id: int) -> bool:
    """Remove calendar event link from a todo.

    Args:
        conn: SQLite connection
        todo_id: ID of the todo to clear event link from

    Returns:
        True if todo was updated, False if todo_id does not exist
    """
    cursor = conn.execute("UPDATE todos SET event_id = NULL WHERE id = ?", (todo_id,))
    conn.commit()
    return cursor.rowcount > 0


def get_source_url(task: dict) -> str | None:
    """Construct source URL from task metadata.

    Args:
        task: Task dict with source, source_ref, and source_doc_id

    Returns:
        URL to source document, or None if not applicable
    """
    # Only AI tasks have source URLs
    if task.get('source') != 'ai':
        return None

    # Need source_doc_id
    source_doc_id = task.get('source_doc_id')
    if not source_doc_id:
        return None

    source_ref = task.get('source_ref', '')

    # Gmail message
    if source_ref.startswith('msg:'):
        return f"https://mail.google.com/mail/u/0/#inbox/{source_doc_id}"

    # Google Doc
    if source_ref.startswith('doc:'):
        return f"https://docs.google.com/document/d/{source_doc_id}/edit"

    return None


def create_suggestion(
    conn: sqlite3.Connection,
    title: str,
    priority: str,
    source: str,
    source_ref: str | None = None,
    source_doc_id: str | None = None,
    excerpt: str | None = None,
    confidence: float | None = None
) -> int:
    """Create a new task suggestion.

    Args:
        conn: SQLite connection
        title: Suggestion title/description
        priority: Priority level ('high', 'medium', or 'low')
        source: Source of the suggestion ('email' or 'doc')
        source_ref: Optional reference to source location
        source_doc_id: Optional document ID that generated this suggestion
        excerpt: Optional excerpt from the source
        confidence: Optional confidence score (0.0-1.0)

    Returns:
        ID of the newly created suggestion
    """
    cursor = conn.execute(
        """
        INSERT INTO task_suggestions (title, priority, source, source_ref, source_doc_id, excerpt, confidence)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (title, priority, source, source_ref, source_doc_id, excerpt, confidence)
    )
    conn.commit()
    return cursor.lastrowid


def list_suggestions(
    conn: sqlite3.Connection,
    status: str | None = None
) -> list[dict]:
    """List task suggestions with optional status filter, ordered by created_at DESC.

    Args:
        conn: SQLite connection
        status: Optional status filter ('pending', 'approved', or 'dismissed')

    Returns:
        List of suggestion dicts matching the filter
    """
    query = "SELECT * FROM task_suggestions WHERE 1=1"
    params = []

    if status is not None:
        query += " AND status = ?"
        params.append(status)

    query += " ORDER BY created_at DESC"

    cursor = conn.execute(query, params)
    return [dict(row) for row in cursor.fetchall()]


def get_suggestion_count(
    conn: sqlite3.Connection,
    status: str | None = None
) -> int:
    """Get count of task suggestions with optional status filter.

    Args:
        conn: SQLite connection
        status: Optional status filter ('pending', 'approved', or 'dismissed')

    Returns:
        Count of suggestions matching the filter
    """
    query = "SELECT COUNT(*) FROM task_suggestions WHERE 1=1"
    params = []

    if status is not None:
        query += " AND status = ?"
        params.append(status)

    cursor = conn.execute(query, params)
    return cursor.fetchone()[0]


def approve_suggestion(conn: sqlite3.Connection, suggestion_id: int) -> int:
    """Approve a suggestion and create a corresponding todo.

    Args:
        conn: SQLite connection
        suggestion_id: ID of the suggestion to approve

    Returns:
        ID of the newly created todo

    Raises:
        ValueError: If suggestion_id does not exist
    """
    # Fetch the suggestion
    cursor = conn.execute(
        "SELECT * FROM task_suggestions WHERE id = ?",
        (suggestion_id,)
    )
    row = cursor.fetchone()
    if row is None:
        raise ValueError(f"Suggestion {suggestion_id} does not exist")

    suggestion = dict(row)

    # Create todo with source='ai'
    todo_id = create_todo(
        conn,
        title=suggestion['title'],
        source='ai',
        priority=suggestion['priority'],
        source_ref=suggestion['source_ref'],
        source_doc_id=suggestion['source_doc_id']
    )

    # Update suggestion status
    conn.execute(
        """
        UPDATE task_suggestions
        SET status = 'approved', processed_at = strftime('%s', 'now')
        WHERE id = ?
        """,
        (suggestion_id,)
    )
    conn.commit()

    return todo_id


def dismiss_suggestion(conn: sqlite3.Connection, suggestion_id: int) -> bool:
    """Dismiss a suggestion.

    Args:
        conn: SQLite connection
        suggestion_id: ID of the suggestion to dismiss

    Returns:
        True if suggestion was dismissed, False if suggestion_id does not exist
    """
    cursor = conn.execute(
        """
        UPDATE task_suggestions
        SET status = 'dismissed', processed_at = strftime('%s', 'now')
        WHERE id = ?
        """,
        (suggestion_id,)
    )
    conn.commit()
    return cursor.rowcount > 0


def is_duplicate_suggestion(
    conn: sqlite3.Connection,
    new_title: str,
    threshold: float = 0.85
) -> bool:
    """Check if a suggestion title is a duplicate of existing todos or suggestions.

    Uses fuzzy matching to detect duplicates even with slightly different wording.

    Args:
        conn: SQLite connection
        new_title: Title to check for duplicates
        threshold: Similarity threshold (0.0-1.0), defaults to 0.85

    Returns:
        True if a duplicate is found, False otherwise
    """
    new_title_lower = new_title.lower()

    # Check against existing todos
    todos = list_todos(conn)
    for todo in todos:
        existing_title_lower = todo['title'].lower()
        similarity = SequenceMatcher(None, new_title_lower, existing_title_lower).ratio()
        if similarity >= threshold:
            return True

    # Check against pending and dismissed suggestions
    for status in ['pending', 'dismissed']:
        suggestions = list_suggestions(conn, status=status)
        for suggestion in suggestions:
            existing_title_lower = suggestion['title'].lower()
            similarity = SequenceMatcher(None, new_title_lower, existing_title_lower).ratio()
            if similarity >= threshold:
                return True

    return False


def save_credential(conn: sqlite3.Connection, service: str, data: dict):
    """Save encrypted credential for service (jira or github).

    Encrypts the entire data dict as JSON, then stores in credentials table.
    Uses INSERT ... ON CONFLICT for upsert behavior.

    Args:
        conn: SQLite connection
        service: 'jira' or 'github'
        data: dict with service-specific fields (e.g., {"email": "...", "token": "..."})
    """
    encrypted_json = encrypt_token(json.dumps(data))
    conn.execute("""
        INSERT INTO credentials (service, encrypted_data, updated_at)
        VALUES (?, ?, strftime('%s', 'now'))
        ON CONFLICT(service) DO UPDATE SET
            encrypted_data = excluded.encrypted_data,
            updated_at = strftime('%s', 'now')
    """, (service, encrypted_json))
    conn.commit()


def get_credential(conn: sqlite3.Connection, service: str) -> dict | None:
    """Get decrypted credential for service.

    Returns:
        dict with service-specific fields, or None if not found
    """
    cursor = conn.execute(
        "SELECT encrypted_data FROM credentials WHERE service = ?",
        (service,)
    )
    row = cursor.fetchone()
    if not row:
        return None
    decrypted_json = decrypt_token(row[0] if isinstance(row[0], str) else row['encrypted_data'])
    return json.loads(decrypted_json)


def delete_credential(conn: sqlite3.Connection, service: str) -> bool:
    """Delete credential for service.

    Returns:
        True if deleted, False if service not found
    """
    cursor = conn.execute("DELETE FROM credentials WHERE service = ?", (service,))
    conn.commit()
    return cursor.rowcount > 0


def create_conversation(
    conn: sqlite3.Connection,
    user_email: str,
    title: str | None = None,
) -> int:
    """Create a new conversation and return its ID."""
    cursor = conn.execute(
        "INSERT INTO conversations (user_email, title) VALUES (?, ?)",
        (user_email, title),
    )
    conn.commit()
    return cursor.lastrowid


def list_conversations(
    conn: sqlite3.Connection,
    user_email: str,
) -> list[dict]:
    """List all conversations for a user, newest first."""
    cursor = conn.execute(
        "SELECT * FROM conversations WHERE user_email = ? ORDER BY updated_at DESC",
        (user_email,),
    )
    return [dict(row) for row in cursor.fetchall()]


def update_conversation_title(
    conn: sqlite3.Connection,
    conversation_id: int,
    title: str,
) -> None:
    """Update a conversation's title."""
    conn.execute(
        "UPDATE conversations SET title = ? WHERE id = ?",
        (title, conversation_id),
    )
    conn.commit()


def delete_conversation(conn: sqlite3.Connection, conversation_id: int) -> bool:
    """Delete a conversation and its messages (CASCADE). Returns True if found."""
    cursor = conn.execute(
        "DELETE FROM conversations WHERE id = ?", (conversation_id,)
    )
    conn.commit()
    return cursor.rowcount > 0


def insert_chat_message(
    conn: sqlite3.Connection,
    conversation_id: int,
    role: str,
    content: str,
    meeting_context: str | None = None,
) -> int:
    """Insert a chat message and bump the conversation's updated_at."""
    cursor = conn.execute(
        "INSERT INTO chat_messages (conversation_id, role, content, meeting_context) "
        "VALUES (?, ?, ?, ?)",
        (conversation_id, role, content, meeting_context),
    )
    conn.execute(
        "UPDATE conversations SET updated_at = strftime('%s', 'now') WHERE id = ?",
        (conversation_id,),
    )
    conn.commit()
    return cursor.lastrowid


def get_conversation_messages(
    conn: sqlite3.Connection,
    conversation_id: int,
) -> list[dict]:
    """Get all messages for a conversation, oldest first."""
    cursor = conn.execute(
        "SELECT * FROM chat_messages WHERE conversation_id = ? ORDER BY created_at ASC",
        (conversation_id,),
    )
    return [dict(row) for row in cursor.fetchall()]
