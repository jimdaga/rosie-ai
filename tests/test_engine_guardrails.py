"""Tests for query engine safety guardrails (turn limits and token budget)."""
import pytest
from unittest.mock import MagicMock, patch
from local_agent.query.engine import QueryEngine, TOOLS, MAX_TOOL_TURNS, MAX_TOKENS_PER_QUERY


@pytest.fixture
def mock_db_conn():
    """Mock database connection for tests."""
    return MagicMock()


@pytest.fixture
def mock_vector_store():
    """Mock vector store for tests."""
    mock_vs = MagicMock()
    mock_vs.query.return_value = {
        'documents': ['test doc'],
        'metadatas': [{'source_type': 'email', 'subject': 'Test', 'date': '2026-04-01'}],
        'distances': [0.1],
        'ids': ['id1']
    }
    return mock_vs


class TestMaxTurns:
    """Tests for max tool turn limits."""

    def test_stops_after_max_turns(self, mock_vector_store, mock_db_conn):
        """Test that agentic loop stops after MAX_TOOL_TURNS iterations."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            # Mock response that ALWAYS returns tool_use blocks
            mock_tool_block = MagicMock()
            mock_tool_block.type = "tool_use"
            mock_tool_block.name = "search_knowledge"
            mock_tool_block.input = {"query": "test"}
            mock_tool_block.id = "tool_123"

            mock_usage = MagicMock()
            mock_usage.input_tokens = 100
            mock_usage.output_tokens = 50

            mock_response = MagicMock()
            mock_response.content = [mock_tool_block]
            mock_response.usage = mock_usage
            mock_vertex.return_value.messages.create.return_value = mock_response

            engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test", region="us-east5")

            # Execute query (should loop until MAX_TOOL_TURNS hit)
            chunks = list(engine.query("test question"))

            # Verify warning message in output
            output_text = "".join(chunks)
            assert "Reached turn limit" in output_text
            assert f"({MAX_TOOL_TURNS + 1}/{MAX_TOOL_TURNS})" in output_text

            # Verify Claude was called MAX_TOOL_TURNS + 1 times (initial + 5 loops)
            # First call returns tool_use, then 5 more tool_use responses before stop
            assert mock_vertex.return_value.messages.create.call_count == MAX_TOOL_TURNS + 1

    def test_no_limit_when_no_tools(self, mock_vector_store, mock_db_conn):
        """Test that no turn limit warning appears when Claude responds without tools."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            # Claude responds directly without using tools
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Here is my answer"

            mock_usage = MagicMock()
            mock_usage.input_tokens = 100
            mock_usage.output_tokens = 50

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_response.usage = mock_usage
            mock_vertex.return_value.messages.create.return_value = mock_response

            engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test", region="us-east5")

            # Execute query
            chunks = list(engine.query("test question"))

            # Verify no turn limit warning
            output_text = "".join(chunks)
            assert "Reached turn limit" not in output_text
            assert output_text == "Here is my answer"

            # Verify Claude was called only once (no loop)
            assert mock_vertex.return_value.messages.create.call_count == 1


class TestTokenBudget:
    """Tests for token budget limits."""

    def test_stops_when_budget_exceeded(self, mock_vector_store, mock_db_conn):
        """Test that agentic loop stops when token budget is exceeded."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            # Mock response with high token counts
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Partial response"

            mock_usage = MagicMock()
            mock_usage.input_tokens = 30000
            mock_usage.output_tokens = 25000  # Total = 55000 > 50000

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_response.usage = mock_usage
            mock_vertex.return_value.messages.create.return_value = mock_response

            engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test", region="us-east5")

            # Execute query
            chunks = list(engine.query("test question"))

            # Verify token limit warning in output
            output_text = "".join(chunks)
            assert "Reached token limit" in output_text
            assert "(55000/50000)" in output_text
            assert "Partial response" in output_text  # Should include text from the response

    def test_tracks_both_input_and_output(self, mock_vector_store, mock_db_conn):
        """Test that token budget tracks BOTH input and output tokens."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            # Mock first response with tool_use
            mock_tool_block = MagicMock()
            mock_tool_block.type = "tool_use"
            mock_tool_block.name = "search_knowledge"
            mock_tool_block.input = {"query": "test"}
            mock_tool_block.id = "tool_123"

            mock_usage_1 = MagicMock()
            mock_usage_1.input_tokens = 20000
            mock_usage_1.output_tokens = 10000

            mock_response_1 = MagicMock()
            mock_response_1.content = [mock_tool_block]
            mock_response_1.usage = mock_usage_1

            # Mock second response that pushes over budget
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Final answer"

            mock_usage_2 = MagicMock()
            mock_usage_2.input_tokens = 15000
            mock_usage_2.output_tokens = 10000  # Total = 30000 + 25000 = 55000 > 50000

            mock_response_2 = MagicMock()
            mock_response_2.content = [mock_text_block]
            mock_response_2.usage = mock_usage_2

            mock_vertex.return_value.messages.create.side_effect = [mock_response_1, mock_response_2]

            engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test", region="us-east5")

            # Execute query
            chunks = list(engine.query("test question"))

            # Verify cumulative token tracking triggered budget warning
            output_text = "".join(chunks)
            assert "Reached token limit" in output_text
            assert "(55000/50000)" in output_text

    def test_continues_under_budget(self, mock_vector_store, mock_db_conn):
        """Test that query continues normally when under token budget."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            # Mock response with small token counts
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Normal response"

            mock_usage = MagicMock()
            mock_usage.input_tokens = 100
            mock_usage.output_tokens = 50  # Total = 150 << 50000

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_response.usage = mock_usage
            mock_vertex.return_value.messages.create.return_value = mock_response

            engine = QueryEngine(mock_vector_store, mock_db_conn, project_id="test", region="us-east5")

            # Execute query
            chunks = list(engine.query("test question"))

            # Verify no budget warning
            output_text = "".join(chunks)
            assert "Reached token limit" not in output_text
            assert output_text == "Normal response"


class TestCalendarToolsAvailable:
    """Tests to verify calendar tools are available (AGNT-02)."""

    def test_calendar_tools_in_tools_list(self):
        """Verify TOOLS list contains all 4 calendar tools."""
        tool_names = [t['name'] for t in TOOLS]

        # AGNT-02: Calendar tools must be available
        assert 'query_calendar' in tool_names
        assert 'link_task_to_event' in tool_names
        assert 'daily_summary' in tool_names
        assert 'meeting_prep' in tool_names
