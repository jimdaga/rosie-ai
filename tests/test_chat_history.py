"""Tests for chat history persistence (conversations + chat_messages)."""
import json
import time
from local_agent.storage.database import init_schema


class TestChatHistorySchema:
    """Schema migration v8 creates conversations and chat_messages tables."""

    def test_schema_v8_creates_conversations_table(self, db_conn):
        cursor = db_conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='conversations'"
        )
        result = cursor.fetchone()
        assert result is not None
        sql = result[0]
        assert 'user_email' in sql
        assert 'title' in sql
        assert 'created_at' in sql
        assert 'updated_at' in sql

    def test_schema_v8_creates_chat_messages_table(self, db_conn):
        cursor = db_conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='chat_messages'"
        )
        result = cursor.fetchone()
        assert result is not None
        sql = result[0]
        assert 'conversation_id' in sql
        assert 'role' in sql
        assert 'content' in sql
        assert 'meeting_context' in sql

    def test_schema_v8_creates_indexes(self, db_conn):
        cursor = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_conversations_user'"
        )
        assert cursor.fetchone() is not None

        cursor = db_conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_chat_messages_conversation'"
        )
        assert cursor.fetchone() is not None

    def test_schema_v8_sets_user_version(self, db_conn):
        version = db_conn.execute("PRAGMA user_version").fetchone()[0]
        assert version == 8

    def test_schema_v8_idempotent(self, db_conn):
        init_schema(db_conn)
        version = db_conn.execute("PRAGMA user_version").fetchone()[0]
        assert version == 8

    def test_chat_messages_cascade_delete(self, db_conn):
        db_conn.execute(
            "INSERT INTO conversations (user_email, title) VALUES (?, ?)",
            ("test@example.com", "Test chat")
        )
        conv_id = db_conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        db_conn.execute(
            "INSERT INTO chat_messages (conversation_id, role, content) VALUES (?, ?, ?)",
            (conv_id, "user", "hello")
        )
        db_conn.commit()

        db_conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
        db_conn.commit()

        count = db_conn.execute(
            "SELECT COUNT(*) FROM chat_messages WHERE conversation_id = ?", (conv_id,)
        ).fetchone()[0]
        assert count == 0
