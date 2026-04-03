"""Tests for query engine with AnthropicVertex streaming."""
import pytest
from unittest.mock import MagicMock, patch
from local_agent.query.engine import QueryEngine
from local_agent.query.prompts import SYSTEM_PROMPT, NO_INFO_RESPONSE


def test_query_with_retrieval(mock_vector_store):
    """QueryEngine.query() retrieves top 5 chunks and streams Claude response."""
    # Mock vector store to return results
    mock_vector_store.query.return_value = {
        'documents': ['chunk 1', 'chunk 2', 'chunk 3'],
        'metadatas': [
            {'source_type': 'email', 'subject': 'Test Email', 'date': '2026-04-01'},
            {'source_type': 'email', 'subject': 'Another Email', 'date': '2026-04-02'},
            {'source_type': 'gdoc', 'title': 'Test Doc'}
        ],
        'distances': [0.1, 0.2, 0.3],
        'ids': ['id1', 'id2', 'id3']
    }

    # Mock AnthropicVertex client
    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        mock_stream_ctx = MagicMock()
        mock_stream_ctx.__enter__ = MagicMock(return_value=mock_stream_ctx)
        mock_stream_ctx.__exit__ = MagicMock(return_value=False)
        mock_stream_ctx.text_stream = iter(["Hello", " world"])
        mock_stream_ctx.get_final_message.return_value = MagicMock(
            content=[MagicMock(text="Hello world")]
        )
        mock_vertex.return_value.messages.stream.return_value = mock_stream_ctx

        engine = QueryEngine(mock_vector_store, project_id="test-project", region="us-east5")

        # Execute query
        chunks = list(engine.query("What is Bob working on?"))

        # Verify retrieval called with n_results=5
        mock_vector_store.query.assert_called_once_with("What is Bob working on?", n_results=5)

        # Verify streaming output
        assert chunks == ["Hello", " world"]

        # Verify Claude API was called
        mock_vertex.return_value.messages.stream.assert_called_once()


def test_conversation_history(mock_vector_store):
    """After 6 Q&A turns, only last 5 are included in Claude messages."""
    mock_vector_store.query.return_value = {
        'documents': ['chunk'],
        'metadatas': [{'source_type': 'email', 'subject': 'Test', 'date': '2026-04-01'}],
        'distances': [0.1],
        'ids': ['id1']
    }

    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        mock_stream_ctx = MagicMock()
        mock_stream_ctx.__enter__ = MagicMock(return_value=mock_stream_ctx)
        mock_stream_ctx.__exit__ = MagicMock(return_value=False)
        mock_stream_ctx.text_stream = iter(["answer"])
        mock_stream_ctx.get_final_message.return_value = MagicMock(
            content=[MagicMock(text="answer")]
        )
        mock_vertex.return_value.messages.stream.return_value = mock_stream_ctx

        engine = QueryEngine(mock_vector_store, project_id="test-project", region="us-east5")

        # Simulate 6 Q&A turns
        for i in range(6):
            list(engine.query(f"Question {i}"))

        # Check conversation history length
        assert len(engine.conversation_history) == 6

        # Make one more query to trigger message building
        list(engine.query("Question 6"))

        # Verify Claude was called with only last 5 turns
        call_args = mock_vertex.return_value.messages.stream.call_args
        messages = call_args.kwargs['messages']

        # Should have 5 previous turns (10 messages) + 1 new question = 11 messages
        assert len(messages) == 11


def test_format_context_email(mock_vector_store):
    """_format_context produces numbered email entries."""
    with patch('local_agent.query.engine.AnthropicVertex'):
        engine = QueryEngine(mock_vector_store, project_id="test-project", region="us-east5")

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


def test_format_context_gdoc(mock_vector_store):
    """_format_context produces numbered doc entries."""
    with patch('local_agent.query.engine.AnthropicVertex'):
        engine = QueryEngine(mock_vector_store, project_id="test-project", region="us-east5")

        results = {
            'documents': ['Doc content'],
            'metadatas': [
                {'source_type': 'gdoc', 'title': 'Team Roadmap'}
            ],
            'distances': [0.1],
            'ids': ['id1']
        }

        context = engine._format_context(results)

        assert '[1] Doc: "Team Roadmap"' in context
        assert 'Doc content' in context


def test_empty_retrieval(mock_vector_store):
    """When vector_store.query returns empty documents, return no-info message."""
    mock_vector_store.query.return_value = {
        'documents': [],
        'metadatas': [],
        'distances': [],
        'ids': []
    }

    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        engine = QueryEngine(mock_vector_store, project_id="test-project", region="us-east5")

        chunks = list(engine.query("What is Bob working on?"))

        # Should yield NO_INFO_RESPONSE without calling Claude
        assert chunks == [NO_INFO_RESPONSE]

        # Verify Claude API was NOT called
        mock_vertex.return_value.messages.stream.assert_not_called()


def test_vertex_client_init(mock_vector_store):
    """QueryEngine uses AnthropicVertex with project_id and region, NOT Anthropic with api_key."""
    with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
        engine = QueryEngine(mock_vector_store, project_id="my-project", region="us-central1")

        # Verify AnthropicVertex was initialized with correct params
        mock_vertex.assert_called_once_with(project_id="my-project", region="us-central1")

        # Verify client is stored
        assert engine.client == mock_vertex.return_value


def test_system_prompt_contains_citation_instructions():
    """SYSTEM_PROMPT contains citation format instructions."""
    assert '[1]' in SYSTEM_PROMPT
    assert 'Sources:' in SYSTEM_PROMPT
    assert 'Rosie' in SYSTEM_PROMPT
