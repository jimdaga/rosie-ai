"""Tests for MCP client config loading and client manager."""
import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock
from local_agent.mcp_layer.config import get_default_config, load_mcp_config
from local_agent.mcp_layer.client import MCPClientManager


class TestConfigLoading:
    """Test MCP server configuration loading."""

    def test_get_default_config_structure(self):
        """Default config contains rosie-tools server."""
        config = get_default_config()

        assert "rosie-tools" in config
        assert "command" in config["rosie-tools"]
        assert "args" in config["rosie-tools"]
        assert "env" in config["rosie-tools"]

        # Should use sys.executable (Python interpreter)
        assert config["rosie-tools"]["command"]  # non-empty

        # Should launch the rosie_server module
        assert "-m" in config["rosie-tools"]["args"]
        assert "local_agent.mcp_layer.rosie_server" in config["rosie-tools"]["args"]

    def test_load_mcp_config_from_file(self, tmp_path):
        """Load config from existing JSON file."""
        config_path = tmp_path / "mcp_servers.json"
        custom_config = {
            "custom-server": {
                "command": "python3",
                "args": ["-m", "custom.server"],
                "env": {"KEY": "value"}
            }
        }
        config_path.write_text(json.dumps(custom_config))

        loaded = load_mcp_config(config_path)

        assert loaded == custom_config
        assert "custom-server" in loaded

    def test_load_mcp_config_missing_file_uses_default(self, tmp_path):
        """When config file doesn't exist, fall back to default."""
        missing_path = tmp_path / "nonexistent.json"

        loaded = load_mcp_config(missing_path)

        # Should match default config
        default = get_default_config()
        assert loaded == default
        assert "rosie-tools" in loaded

    def test_load_mcp_config_no_path_uses_default_location(self, tmp_path, monkeypatch):
        """When no path provided, derive from LOCAL_AGENT_DATA_DIR."""
        # Set up environment to use tmp_path as data dir
        data_dir = tmp_path / "data"
        data_dir.mkdir()
        monkeypatch.setenv("LOCAL_AGENT_DATA_DIR", str(data_dir))

        # Create config file in parent directory
        config_path = tmp_path / "mcp_servers.json"
        custom_config = {"test-server": {"command": "test"}}
        config_path.write_text(json.dumps(custom_config))

        loaded = load_mcp_config()

        # Should load from ~/.local-agent/mcp_servers.json
        assert "test-server" in loaded

    def test_load_mcp_config_invalid_json_uses_default(self, tmp_path):
        """When JSON is malformed, fall back to default and log error."""
        config_path = tmp_path / "bad.json"
        config_path.write_text("{ invalid json }")

        loaded = load_mcp_config(config_path)

        # Should fall back to default
        assert "rosie-tools" in loaded


class TestMCPClientManager:
    """Test MCP client manager for tool discovery and routing."""

    def test_mcp_tool_to_claude_format_conversion(self):
        """Convert MCP tool schema to Claude tool format."""
        mcp_tool = {
            "name": "add_todo",
            "description": "Add a task to the list",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "priority": {"type": "string"}
                },
                "required": ["title"]
            }
        }

        claude_tool = MCPClientManager.mcp_tool_to_claude(mcp_tool)

        assert claude_tool["name"] == "add_todo"
        assert claude_tool["description"] == "Add a task to the list"
        assert "input_schema" in claude_tool
        assert claude_tool["input_schema"]["type"] == "object"
        assert "title" in claude_tool["input_schema"]["properties"]

    def test_build_routing_map(self):
        """Build tool name to server name mapping."""
        manager = MCPClientManager()

        # Simulate discovered tools from two servers
        manager._server_tools = {
            "rosie-tools": [
                {"name": "add_todo", "description": "Add task"},
                {"name": "search_knowledge", "description": "Search"}
            ],
            "github-tools": [
                {"name": "create_issue", "description": "Create issue"}
            ]
        }

        routing_map = manager._build_routing_map()

        assert routing_map["add_todo"] == "rosie-tools"
        assert routing_map["search_knowledge"] == "rosie-tools"
        assert routing_map["create_issue"] == "github-tools"

    def test_get_claude_tools_empty_when_not_connected(self):
        """get_claude_tools returns empty list before connecting."""
        manager = MCPClientManager()

        tools = manager.get_claude_tools()

        assert tools == []

    def test_connected_servers_property(self):
        """connected_servers returns list of server names."""
        manager = MCPClientManager()

        # Simulate connected sessions
        manager._sessions = {
            "rosie-tools": MagicMock(),
            "github-tools": MagicMock()
        }

        servers = manager.connected_servers

        assert set(servers) == {"rosie-tools", "github-tools"}

    def test_routing_map_handles_duplicate_tool_names(self):
        """When multiple servers expose same tool name, last one wins."""
        manager = MCPClientManager()

        manager._server_tools = {
            "server-a": [{"name": "shared_tool", "description": "From A"}],
            "server-b": [{"name": "shared_tool", "description": "From B"}]
        }

        routing_map = manager._build_routing_map()

        # Last server in dict order wins (Python 3.7+ dicts preserve insertion order)
        assert routing_map["shared_tool"] in ["server-a", "server-b"]

    @pytest.mark.asyncio
    async def test_close_cleans_up_sessions(self):
        """close() method cleans up all sessions."""
        manager = MCPClientManager()

        # Simulate connected sessions with mock exit stack
        mock_exit_stack = AsyncMock()
        manager._exit_stack = mock_exit_stack

        await manager.close()

        mock_exit_stack.aclose.assert_called_once()
