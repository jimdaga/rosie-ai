"""SQLite database connection and schema initialization."""
import sqlite3
from pathlib import Path


def get_db_connection(db_path: Path) -> sqlite3.Connection:
    """Create SQLite connection with WAL mode and performance settings.

    Args:
        db_path: Path to the SQLite database file

    Returns:
        Configured SQLite connection
    """
    conn = sqlite3.connect(db_path, check_same_thread=False)

    # Enable WAL mode (persists in DB file header)
    conn.execute("PRAGMA journal_mode=WAL;")

    # Performance settings
    conn.execute("PRAGMA synchronous=NORMAL;")  # Balance durability/speed
    conn.execute("PRAGMA busy_timeout=5000;")   # Wait 5s for write locks

    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys=ON;")

    # Return dict-like rows instead of tuples
    conn.row_factory = sqlite3.Row

    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    """Create database tables and indexes using version-based migrations.

    Args:
        conn: SQLite connection
    """
    # Get current schema version
    current_version = conn.execute("PRAGMA user_version").fetchone()[0]

    # Version 0 -> 1: Initial schema
    if current_version < 1:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS messages (
                message_id TEXT PRIMARY KEY,
                thread_id TEXT NOT NULL,
                from_addr TEXT NOT NULL,
                to_addr TEXT,
                cc_addr TEXT,
                subject TEXT,
                date INTEGER NOT NULL,
                body_text TEXT,
                received_at INTEGER DEFAULT (strftime('%s', 'now'))
            );

            CREATE INDEX IF NOT EXISTS idx_messages_date
                ON messages(date DESC);

            CREATE INDEX IF NOT EXISTS idx_messages_thread
                ON messages(thread_id, date DESC);

            CREATE TABLE IF NOT EXISTS sync_state (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                last_synced_at INTEGER,
                last_history_id TEXT
            );

            INSERT OR IGNORE INTO sync_state (id, last_synced_at, last_history_id)
                VALUES (1, NULL, NULL);

            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'done')),
                priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('high', 'medium', 'low')),
                source TEXT NOT NULL CHECK (source IN ('user', 'ai')),
                source_ref TEXT,
                source_doc_id TEXT,
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                completed_at INTEGER
            );

            CREATE INDEX IF NOT EXISTS idx_todos_status ON todos(status, priority);

            CREATE TABLE IF NOT EXISTS processed_docs (
                doc_id TEXT PRIMARY KEY,
                processed_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
            );
        """)
        conn.execute("PRAGMA user_version = 1")
        conn.commit()

    # Version 1 -> 2: Add task_notes table
    if current_version < 2:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS task_notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                todo_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                author TEXT NOT NULL CHECK (author IN ('user', 'ai')),
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                FOREIGN KEY (todo_id) REFERENCES todos(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_task_notes_todo ON task_notes(todo_id, created_at DESC);
        """)
        conn.execute("PRAGMA user_version = 2")
        conn.commit()

    # Version 2 -> 3: Add event_id column to todos for calendar linking
    if current_version < 3:
        conn.executescript("""
            ALTER TABLE todos ADD COLUMN event_id TEXT;
        """)
        conn.execute("PRAGMA user_version = 3")
        conn.commit()

    # Version 3 -> 4: Add task_suggestions table
    if current_version < 4:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS task_suggestions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('high', 'medium', 'low')),
                source TEXT NOT NULL CHECK (source IN ('email', 'doc')),
                source_ref TEXT,
                source_doc_id TEXT,
                excerpt TEXT,
                confidence REAL,
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'dismissed')),
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                processed_at INTEGER
            );
            CREATE INDEX IF NOT EXISTS idx_suggestions_status ON task_suggestions(status, created_at DESC);
        """)
        conn.execute("PRAGMA user_version = 4")
        conn.commit()

    # Version 4 -> 5: Add credentials table for encrypted API tokens
    if current_version < 5:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS credentials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service TEXT NOT NULL UNIQUE CHECK (service IN ('jira', 'github')),
                encrypted_data TEXT NOT NULL,
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                updated_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
            );

            CREATE INDEX IF NOT EXISTS idx_credentials_service
                ON credentials(service);
        """)
        conn.execute("PRAGMA user_version = 5")
        conn.commit()

    # Version 5 -> 6: Add 'in_progress' status to todos
    if current_version < 6:
        # SQLite doesn't support ALTER CHECK, so recreate the table
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS todos_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'done')),
                priority TEXT NOT NULL DEFAULT 'medium' CHECK (priority IN ('high', 'medium', 'low')),
                source TEXT NOT NULL CHECK (source IN ('user', 'ai')),
                source_ref TEXT,
                source_doc_id TEXT,
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                completed_at INTEGER,
                event_id TEXT
            );

            INSERT INTO todos_new (id, title, status, priority, source, source_ref, source_doc_id, created_at, completed_at, event_id)
                SELECT id, title, status, priority, source, source_ref, source_doc_id, created_at, completed_at, event_id FROM todos;

            DROP TABLE todos;
            ALTER TABLE todos_new RENAME TO todos;

            CREATE INDEX IF NOT EXISTS idx_todos_status ON todos(status, priority);
        """)
        conn.execute("PRAGMA user_version = 6")
        conn.commit()

    # Version 6 -> 7: Add due_date and description columns to todos
    if current_version < 7:
        conn.executescript("""
            ALTER TABLE todos ADD COLUMN due_date INTEGER;
            ALTER TABLE todos ADD COLUMN description TEXT;
        """)
        conn.execute("PRAGMA user_version = 7")
        conn.commit()

    # Version 7 -> 8: Add conversations and chat_messages tables
    if current_version < 8:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_email TEXT NOT NULL,
                title TEXT,
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                updated_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
            );

            CREATE INDEX IF NOT EXISTS idx_conversations_user
                ON conversations(user_email, updated_at DESC);

            CREATE TABLE IF NOT EXISTS chat_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                meeting_context TEXT,
                created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
                FOREIGN KEY (conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_chat_messages_conversation
                ON chat_messages(conversation_id, created_at);
        """)
        conn.execute("PRAGMA user_version = 8")
        conn.commit()
