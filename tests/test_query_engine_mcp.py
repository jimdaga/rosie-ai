"""Tests for query engine MCP integration — tool discovery and routing."""
import pytest
from unittest.mock import MagicMock, AsyncMock, patch
from local_agent.query.engine import QueryEngine, MAX_TOOL_TURNS, MAX_TOKENS_PER_QUERY


@pytest.fixture
def mock_mcp_client():
    """Mock MCPClientManager with tool discovery and routing."""
    client = MagicMock()
    client.get_claude_tools.return_value = [
        {
            "name": "search_knowledge",
            "description": "Search the knowledge base",
            "input_schema": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"]
            }
        },
        {
            "name": "add_todo",
            "description": "Add a task",
            "input_schema": {
                "type": "object",
                "properties": {"title": {"type": "string"}},
                "required": ["title"]
            }
        }
    ]
    # call_tool is async
    client.call_tool = AsyncMock(return_value='{"success": true}')
    return client


class TestMCPToolDiscovery:
    """Tests that QueryEngine discovers tools via MCP client."""

    def test_get_tools_delegates_to_mcp_client(self, mock_mcp_client):
        """_get_tools() calls mcp_client.get_claude_tools()."""
        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")

            tools = engine._get_tools()

            mock_mcp_client.get_claude_tools.assert_called_once()
            assert len(tools) == 2
            assert tools[0]["name"] == "search_knowledge"
            assert tools[1]["name"] == "add_todo"

    def test_query_passes_mcp_tools_to_claude(self, mock_mcp_client):
        """query() passes tools from MCP client to Claude API call."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            # Claude responds directly without using tools
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Hello"

            mock_usage = MagicMock()
            mock_usage.input_tokens = 100
            mock_usage.output_tokens = 50

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_response.usage = mock_usage
            mock_vertex.return_value.messages.create.return_value = mock_response

            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")
            list(engine.query("Hi"))

            # Verify tools from MCP client were passed to Claude
            call_kwargs = mock_vertex.return_value.messages.create.call_args.kwargs
            assert call_kwargs["tools"] == mock_mcp_client.get_claude_tools()


class TestMCPToolRouting:
    """Tests that QueryEngine routes tool calls via MCP client."""

    def test_execute_tool_routes_via_mcp(self, mock_mcp_client):
        """_execute_tool() calls mcp_client.call_tool() with correct args."""
        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")

            import asyncio
            result = asyncio.get_event_loop().run_until_complete(
                engine._execute_tool("add_todo", {"title": "Test task"})
            )

            mock_mcp_client.call_tool.assert_called_once_with("add_todo", {"title": "Test task"})
            assert result == '{"success": true}'

    def test_query_routes_tool_use_via_mcp(self, mock_mcp_client):
        """Full query loop routes tool_use blocks through MCP client."""
        mock_mcp_client.call_tool = AsyncMock(return_value='[{"id": 1, "title": "Test"}]')

        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            # First call: Claude decides to use a tool
            mock_tool_block = MagicMock()
            mock_tool_block.type = "tool_use"
            mock_tool_block.name = "add_todo"
            mock_tool_block.input = {"title": "Buy groceries"}
            mock_tool_block.id = "tool_abc"

            mock_usage_1 = MagicMock()
            mock_usage_1.input_tokens = 100
            mock_usage_1.output_tokens = 50

            mock_response_1 = MagicMock()
            mock_response_1.content = [mock_tool_block]
            mock_response_1.usage = mock_usage_1

            # Second call: Claude provides final text
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "Done!"

            mock_usage_2 = MagicMock()
            mock_usage_2.input_tokens = 200
            mock_usage_2.output_tokens = 75

            mock_response_2 = MagicMock()
            mock_response_2.content = [mock_text_block]
            mock_response_2.usage = mock_usage_2

            mock_vertex.return_value.messages.create.side_effect = [mock_response_1, mock_response_2]

            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")
            chunks = list(engine.query("Add a task to buy groceries"))

            # Verify MCP client was called with the tool
            mock_mcp_client.call_tool.assert_called_once_with("add_todo", {"title": "Buy groceries"})

            # Verify final response
            assert chunks == ["Done!"]

            # Verify Claude API was called twice
            assert mock_vertex.return_value.messages.create.call_count == 2


class TestQueryEngineInit:
    """Tests for QueryEngine initialization with MCP client."""

    def test_stores_mcp_client(self, mock_mcp_client):
        """QueryEngine stores the MCP client reference."""
        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")

            assert engine.mcp_client is mock_mcp_client

    def test_no_vector_store_or_conn_params(self, mock_mcp_client):
        """QueryEngine constructor no longer accepts vector_store or conn."""
        with patch('local_agent.query.engine.AnthropicVertex'):
            # Should work with just mcp_client
            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")
            assert hasattr(engine, 'mcp_client')
            assert not hasattr(engine, 'vector_store')
            assert not hasattr(engine, 'conn')

    def test_user_name_injected_into_system_prompt(self, mock_mcp_client):
        """user_name is prepended to system prompt when provided."""
        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5", user_name="Alice")

            assert "Alice" in engine.system_prompt

    def test_conversation_history_starts_empty(self, mock_mcp_client):
        """Conversation history is empty on init."""
        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")

            assert engine.conversation_history == []


class TestGuardrailsPreserved:
    """Tests that safety guardrails still work with MCP-based engine."""

    def test_stops_after_max_turns(self, mock_mcp_client):
        """Agentic loop stops after MAX_TOOL_TURNS iterations."""
        mock_mcp_client.call_tool = AsyncMock(return_value='{"result": "data"}')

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

            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")
            chunks = list(engine.query("test question"))

            output_text = "".join(chunks)
            assert "Reached turn limit" in output_text
            assert mock_vertex.return_value.messages.create.call_count == MAX_TOOL_TURNS + 1

    def test_stops_when_token_budget_exceeded(self, mock_mcp_client):
        """Agentic loop stops when token budget is exceeded."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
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

            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")
            chunks = list(engine.query("test question"))

            output_text = "".join(chunks)
            assert "Reached token limit" in output_text
            assert "(55000/50000)" in output_text

    def test_direct_response_without_tools(self, mock_mcp_client):
        """Query returns direct text when Claude doesn't use tools."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
            mock_text_block = MagicMock()
            mock_text_block.type = "text"
            mock_text_block.text = "I can help with that."

            mock_usage = MagicMock()
            mock_usage.input_tokens = 100
            mock_usage.output_tokens = 50

            mock_response = MagicMock()
            mock_response.content = [mock_text_block]
            mock_response.usage = mock_usage
            mock_vertex.return_value.messages.create.return_value = mock_response

            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")
            chunks = list(engine.query("Hello"))

            assert chunks == ["I can help with that."]


class TestConversationHistory:
    """Tests that conversation history management is preserved."""

    def test_history_accumulated(self, mock_mcp_client):
        """Conversation history grows with each query."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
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

            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")

            list(engine.query("Q1"))
            list(engine.query("Q2"))

            assert len(engine.conversation_history) == 2
            assert engine.conversation_history[0] == ("Q1", "answer")
            assert engine.conversation_history[1] == ("Q2", "answer")

    def test_reset_history(self, mock_mcp_client):
        """reset_history() clears conversation history."""
        with patch('local_agent.query.engine.AnthropicVertex'):
            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")
            engine.conversation_history = [("q", "a")]

            engine.reset_history()

            assert engine.conversation_history == []

    def test_only_last_5_turns_in_messages(self, mock_mcp_client):
        """After 6+ turns, only last 5 are included in messages."""
        with patch('local_agent.query.engine.AnthropicVertex') as mock_vertex:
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

            engine = QueryEngine(mock_mcp_client, project_id="test", region="us-east5")

            for i in range(6):
                list(engine.query(f"Question {i}"))

            # Make one more query
            list(engine.query("Question 6"))

            call_kwargs = mock_vertex.return_value.messages.create.call_args.kwargs
            messages = call_kwargs["messages"]

            # Should have 5 previous turns (10 messages) + 1 new question = 11
            assert len(messages) == 11
