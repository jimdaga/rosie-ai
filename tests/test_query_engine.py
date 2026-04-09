"""Tests for query engine with AnthropicVertex streaming."""
import pytest
from unittest.mock import MagicMock, patch
from local_agent.query.engine import QueryEngine
from local_agent.query.prompts import SYSTEM_PROMPT, NO_INFO_RESPONSE


@pytest.fixture
def mock_db_conn():
    """Mock database connection for tests."""
    return MagicMock()


def test_query_with_tool_use_search(mock_vector_store, mock_db_conn):
    """QueryEngine.query() uses search_knowledge tool and yields final response."""
    # Mock vector store to return results
    mock_vector_store.query.return_value = {
        'documents': ['chunk 1', 'chunk 2', 'chunk 3'],
        'metadatas': [
            {'source_type': 'email', 'subject': 'Test Email', 'date': '2026-04-01'},
            {'source_type': 'email', 'subject': 'Another Email', 'date': '2026-04-02'},
            {'source_type': 'gdoc_summary', 'doc_title': 'Test Doc'}
        ],
        'distances': [0.1, 0.2, 0.3],
        'ids': ['id1', 'id2', 'id3']
    }

    # Mock AnthropicVertex client
    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        # First call: Claude decides to use search_knowledge tool
        mock_tool_block = MagicMock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.name = "search_knowledge"
        mock_tool_block.input = {"query": "What is Bob working on?"}
        mock_tool_block.id = "tool_123"

        mock_usage_1 = MagicMock()
        mock_usage_1.input_tokens = 100
        mock_usage_1.output_tokens = 50

        mock_response_1 = MagicMock()
        mock_response_1.content = [mock_tool_block]
        mock_response_1.usage = mock_usage_1

        # Second call: Claude provides final text response after tool results
        mock_text_block = MagicMock()
        mock_text_block.type = "text"
        mock_text_block.text = "Hello world"

        mock_usage_2 = MagicMock()
        mock_usage_2.input_tokens = 200
        mock_usage_2.output_tokens = 75

        mock_response_2 = MagicMock()
        mock_response_2.content = [mock_text_block]
        mock_response_2.usage = mock_usage_2

        # Return both responses in sequence
        mock_vertex.return_value.messages.create.side_effect = [mock_response_1, mock_response_2]

        engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test-project", region="us-east5")

        # Execute query
        chunks = list(engine.query("What is Bob working on?"))

        # Verify retrieval called via tool execution
        mock_vector_store.query.assert_called_once_with("What is Bob working on?", n_results=10, where=None)

        # Verify final output
        assert chunks == ["Hello world"]

        # Verify Claude API was called twice (tool decision + final response)
        assert mock_vertex.return_value.messages.create.call_count == 2


def test_query_direct_response(mock_vector_store, mock_db_conn):
    """QueryEngine.query() yields direct text response when no tools are used."""
    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        # Claude responds directly without using tools
        mock_text_block = MagicMock()
        mock_text_block.type = "text"
        mock_text_block.text = "I don't have enough information to answer that."

        mock_usage = MagicMock()
        mock_usage.input_tokens = 100
        mock_usage.output_tokens = 50

        mock_response = MagicMock()
        mock_response.content = [mock_text_block]
        mock_response.usage = mock_usage
        mock_vertex.return_value.messages.create.return_value = mock_response

        engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test-project", region="us-east5")

        # Execute query
        chunks = list(engine.query("What is Bob working on?"))

        # Verify direct response
        assert chunks == ["I don't have enough information to answer that."]

        # Verify only create was called once (no loop)
        mock_vertex.return_value.messages.create.assert_called_once()


def test_conversation_history(mock_vector_store, mock_db_conn):
    """After 6 Q&A turns, only last 5 are included in Claude messages."""
    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        # Claude responds directly without using tools
        mock_text_block = MagicMock()
        mock_text_block.type = "text"
        mock_text_block.text = "answer"

        mock_usage = MagicMock()
        mock_usage.input_tokens = 100
        mock_usage.output_tokens = 50

        mock_response = MagicMock()
        mock_response.content = [mock_text_block]
        mock_response.usage = mock_usage
        mock_vertex.return_value.messages.create.return_value = mock_response

        engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test-project", region="us-east5")

        # Simulate 6 Q&A turns
        for i in range(6):
            list(engine.query(f"Question {i}"))

        # Check conversation history length
        assert len(engine.conversation_history) == 6

        # Make one more query to trigger message building
        list(engine.query("Question 6"))

        # Verify Claude was called with only last 5 turns
        call_args = mock_vertex.return_value.messages.create.call_args
        messages = call_args.kwargs['messages']

        # Should have 5 previous turns (10 messages) + 1 new question = 11 messages
        assert len(messages) == 11


def test_format_context_email(mock_vector_store, mock_db_conn):
    """_format_context produces numbered email entries."""
    with patch('local_agent.query.engine.AnthropicVertex'):
        engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test-project", region="us-east5")

        results = {
            'documents': ['Email body text'],
            'metadatas': [
                {'source_type': 'email', 'subject': 'Weekly Update', 'date': '2026-04-01'}
            ],
            'distances': [0.1],
            'ids': ['id1']
        }

        context = engine._format_context(results)

        assert '[1] Email: "Weekly Update" (2026-04-01)' in context
        assert 'Email body text' in context


def test_format_context_gdoc(mock_vector_store, mock_db_conn):
    """_format_context produces numbered doc entries."""
    with patch('local_agent.query.engine.AnthropicVertex'):
        engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test-project", region="us-east5")

        results = {
            'documents': ['Doc content'],
            'metadatas': [
                {'source_type': 'gdoc_summary', 'doc_title': 'Team Roadmap'}
            ],
            'distances': [0.1],
            'ids': ['id1']
        }

        context = engine._format_context(results)

        assert '[1] Doc: "Team Roadmap"' in context
        assert 'Doc content' in context


def test_vertex_client_init(mock_vector_store, mock_db_conn):
    """QueryEngine uses AnthropicVertex with project_id and region, NOT Anthropic with api_key."""
    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="my-project", region="us-central1")

        # Verify AnthropicVertex was initialized with correct params
        mock_vertex.assert_called_once_with(project_id="my-project", region="us-central1")

        # Verify client is stored
        assert engine.client == mock_vertex.return_value


def test_system_prompt_contains_citation_instructions():
    """SYSTEM_PROMPT contains citation format instructions."""
    assert '[1]' in SYSTEM_PROMPT
    assert 'Sources section' in SYSTEM_PROMPT
    assert 'Rosie' in SYSTEM_PROMPT
    assert 'search_knowledge' in SYSTEM_PROMPT
    assert 'add_todo' in SYSTEM_PROMPT
