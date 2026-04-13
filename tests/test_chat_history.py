"""Tests for chat history persistence (conversations + chat_messages)."""
import json
import time
from local_agent.storage.database import init_schema
from local_agent.storage.models import (
    create_conversation,
    list_conversations,
    delete_conversation,
    update_conversation_title,
)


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


class TestConversationCRUD:
    """CRUD operations for the conversations table."""

    def test_create_conversation_returns_id(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com", title="Test")
        assert isinstance(conv_id, int)
        assert conv_id > 0

    def test_create_conversation_default_title_none(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com")
        row = db_conn.execute(
            "SELECT title FROM conversations WHERE id = ?", (conv_id,)
        ).fetchone()
        assert row["title"] is None

    def test_list_conversations_ordered_by_updated_at(self, db_conn):
        id1 = create_conversation(db_conn, "user@example.com", title="Older")
        db_conn.execute(
            "UPDATE conversations SET updated_at = updated_at - 100 WHERE id = ?",
            (id1,),
        )
        db_conn.commit()
        id2 = create_conversation(db_conn, "user@example.com", title="Newer")

        convos = list_conversations(db_conn, "user@example.com")
        assert len(convos) == 2
        assert convos[0]["id"] == id2
        assert convos[1]["id"] == id1

    def test_list_conversations_scoped_by_email(self, db_conn):
        create_conversation(db_conn, "alice@example.com", title="Alice chat")
        create_conversation(db_conn, "bob@example.com", title="Bob chat")

        alice_convos = list_conversations(db_conn, "alice@example.com")
        assert len(alice_convos) == 1
        assert alice_convos[0]["title"] == "Alice chat"

    def test_delete_conversation(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com", title="To delete")
        result = delete_conversation(db_conn, conv_id)
        assert result is True

        convos = list_conversations(db_conn, "user@example.com")
        assert len(convos) == 0

    def test_delete_conversation_not_found(self, db_conn):
        result = delete_conversation(db_conn, 9999)
        assert result is False

    def test_update_conversation_title(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com", title="Old title")
        update_conversation_title(db_conn, conv_id, "New title")

        row = db_conn.execute(
            "SELECT title FROM conversations WHERE id = ?", (conv_id,)
        ).fetchone()
        assert row["title"] == "New title"
