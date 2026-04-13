"""Tests for chat history persistence (conversations + chat_messages)."""
import json
import time
from unittest.mock import MagicMock, patch
from local_agent.storage.database import init_schema
from local_agent.storage.models import (
    create_conversation,
    list_conversations,
    delete_conversation,
    update_conversation_title,
    insert_chat_message,
    get_conversation_messages,
)
from local_agent.query.engine import QueryEngine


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


class TestChatMessageCRUD:
    """CRUD operations for the chat_messages table."""

    def test_insert_chat_message_returns_id(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com")
        msg_id = insert_chat_message(db_conn, conv_id, "user", "Hello")
        assert isinstance(msg_id, int)
        assert msg_id > 0

    def test_get_conversation_messages_ordered_by_created_at(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com")
        insert_chat_message(db_conn, conv_id, "user", "First")
        insert_chat_message(db_conn, conv_id, "assistant", "Second")
        insert_chat_message(db_conn, conv_id, "user", "Third")

        msgs = get_conversation_messages(db_conn, conv_id)
        assert len(msgs) == 3
        assert msgs[0]["content"] == "First"
        assert msgs[1]["content"] == "Second"
        assert msgs[2]["content"] == "Third"

    def test_get_conversation_messages_returns_all_fields(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com")
        insert_chat_message(db_conn, conv_id, "user", "Hello")

        msgs = get_conversation_messages(db_conn, conv_id)
        msg = msgs[0]
        assert msg["role"] == "user"
        assert msg["content"] == "Hello"
        assert msg["conversation_id"] == conv_id
        assert "created_at" in msg

    def test_insert_chat_message_with_meeting_context(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com")
        ctx = json.dumps({"title": "Standup", "time": "9:00 AM"})
        insert_chat_message(db_conn, conv_id, "user", "Summarize", meeting_context=ctx)

        msgs = get_conversation_messages(db_conn, conv_id)
        assert msgs[0]["meeting_context"] == ctx
        parsed = json.loads(msgs[0]["meeting_context"])
        assert parsed["title"] == "Standup"

    def test_insert_chat_message_bumps_updated_at(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com")

        # Force updated_at to be older
        db_conn.execute(
            "UPDATE conversations SET updated_at = updated_at - 10 WHERE id = ?",
            (conv_id,),
        )
        db_conn.commit()

        before = db_conn.execute(
            "SELECT updated_at FROM conversations WHERE id = ?", (conv_id,)
        ).fetchone()["updated_at"]

        insert_chat_message(db_conn, conv_id, "user", "Hello")

        after = db_conn.execute(
            "SELECT updated_at FROM conversations WHERE id = ?", (conv_id,)
        ).fetchone()["updated_at"]
        assert after > before

    def test_get_messages_empty_conversation(self, db_conn):
        conv_id = create_conversation(db_conn, "user@example.com")
        msgs = get_conversation_messages(db_conn, conv_id)
        assert msgs == []

    def test_messages_scoped_to_conversation(self, db_conn):
        conv1 = create_conversation(db_conn, "user@example.com")
        conv2 = create_conversation(db_conn, "user@example.com")
        insert_chat_message(db_conn, conv1, "user", "In conv1")
        insert_chat_message(db_conn, conv2, "user", "In conv2")

        msgs1 = get_conversation_messages(db_conn, conv1)
        msgs2 = get_conversation_messages(db_conn, conv2)
        assert len(msgs1) == 1
        assert msgs1[0]["content"] == "In conv1"
        assert len(msgs2) == 1
        assert msgs2[0]["content"] == "In conv2"


class TestGenerateTitle:
    """QueryEngine.generate_title() produces short conversation titles."""

    def test_generate_title_returns_string(self):
        with patch("local_agent.query.engine.AnthropicVertex") as mock_vertex:
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Daily Schedule Review"

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_vertex.return_value.messages.create.return_value = mock_response

            mock_mcp = MagicMock()
            mock_mcp.get_claude_tools.return_value = []
            engine = QueryEngine(
                mcp_client=mock_mcp, project_id="test", region="us-east5"
            )

            title = engine.generate_title("What's on my plate today?", "Here's your schedule...")
            assert title == "Daily Schedule Review"

    def test_generate_title_calls_api_without_tools(self):
        with patch("local_agent.query.engine.AnthropicVertex") as mock_vertex:
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Title"

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_vertex.return_value.messages.create.return_value = mock_response

            mock_mcp = MagicMock()
            mock_mcp.get_claude_tools.return_value = []
            engine = QueryEngine(
                mcp_client=mock_mcp, project_id="test", region="us-east5"
            )

            engine.generate_title("question", "answer")

            call_kwargs = mock_vertex.return_value.messages.create.call_args.kwargs
            assert "tools" not in call_kwargs
            assert call_kwargs["max_tokens"] <= 30

    def test_generate_title_strips_whitespace_and_quotes(self):
        with patch("local_agent.query.engine.AnthropicVertex") as mock_vertex:
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = '  "Some Title"  '

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_vertex.return_value.messages.create.return_value = mock_response

            mock_mcp = MagicMock()
            mock_mcp.get_claude_tools.return_value = []
            engine = QueryEngine(
                mcp_client=mock_mcp, project_id="test", region="us-east5"
            )

            title = engine.generate_title("q", "a")
            assert title == "Some Title"
