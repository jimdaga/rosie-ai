"""MCP client manager for connecting to MCP servers and routing tool calls."""
from contextlib import AsyncExitStack
import structlog
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

logger = structlog.get_logger(__name__)


class MCPClientManager:
    """Manages connections to multiple MCP servers and routes tool calls."""

    def __init__(self):
        """Initialize empty client manager."""
        self._sessions: dict[str, ClientSession] = {}
        self._server_tools: dict[str, list[dict]] = {}
        self._routing_map: dict[str, str] = {}
        self._exit_stack = AsyncExitStack()

    async def connect(self, config: dict) -> None:
        """Connect to MCP servers and discover their tools.

        Args:
            config: Dict mapping server name to server config with
                   'command', 'args', and 'env' fields
        """
        for server_name, server_config in config.items():
            try:
                logger.info("mcp_connecting", server=server_name)

                # Create server parameters
                server_params = StdioServerParameters(
                    command=server_config["command"],
                    args=server_config["args"],
                    env=server_config.get("env")
                )

                # Connect via stdio
                stdio_transport = await self._exit_stack.enter_async_context(
                    stdio_client(server_params)
                )
                read_stream, write_stream = stdio_transport

                # Create session
                session = await self._exit_stack.enter_async_context(
                    ClientSession(read_stream, write_stream)
                )

                # Initialize the session
                await session.initialize()

                # Discover tools
                tools_result = await session.list_tools()
                tools = tools_result.tools if hasattr(tools_result, 'tools') else []

                # Store session and tools
                self._sessions[server_name] = session
                self._server_tools[server_name] = [
                    {
                        "name": tool.name,
                        "description": tool.description or "",
                        "inputSchema": tool.inputSchema
                    }
                    for tool in tools
                ]

                logger.info(
                    "mcp_connected",
                    server=server_name,
                    tool_count=len(tools),
                    tools=[t.name for t in tools]
                )

            except Exception as e:
                logger.error(
                    "mcp_connection_failed",
                    server=server_name,
                    error=str(e)
                )
                # Continue connecting to other servers

        # Build routing map
        self._routing_map = self._build_routing_map()

    def _build_routing_map(self) -> dict[str, str]:
        """Build mapping from tool name to server name.

        Returns:
            Dict mapping tool_name -> server_name
        """
        routing_map = {}
        for server_name, tools in self._server_tools.items():
            for tool in tools:
                routing_map[tool["name"]] = server_name
        return routing_map

    def get_claude_tools(self) -> list[dict]:
        """Get all tools in Claude's tool format.

        Returns:
            List of tool definitions with name, description, input_schema
        """
        claude_tools = []
        for tools in self._server_tools.values():
            for mcp_tool in tools:
                claude_tools.append(self.mcp_tool_to_claude(mcp_tool))
        return claude_tools

    @staticmethod
    def mcp_tool_to_claude(mcp_tool: dict) -> dict:
        """Convert MCP tool schema to Claude tool format.

        Args:
            mcp_tool: MCP tool with name, description, inputSchema

        Returns:
            Claude tool format with name, description, input_schema
        """
        return {
            "name": mcp_tool["name"],
            "description": mcp_tool["description"],
            "input_schema": mcp_tool["inputSchema"]
        }

    async def call_tool(self, tool_name: str, arguments: dict) -> str:
        """Call a tool by routing to the correct server.

        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments

        Returns:
            Text content from tool result

        Raises:
            ValueError: If tool not found
        """
        if tool_name not in self._routing_map:
            raise ValueError(f"Tool '{tool_name}' not found in any connected server")

        server_name = self._routing_map[tool_name]
        session = self._sessions[server_name]

        logger.info(
            "mcp_tool_call",
            tool=tool_name,
            server=server_name,
            arguments=arguments
        )

        result = await session.call_tool(tool_name, arguments)

        # Extract text content from result
        if hasattr(result, 'content') and result.content:
            # MCP results return a list of content items
            text_parts = []
            for item in result.content:
                if hasattr(item, 'text'):
                    text_parts.append(item.text)
            return ''.join(text_parts)

        return ""

    @property
    def connected_servers(self) -> list[str]:
        """Get list of connected server names.

        Returns:
            List of server names
        """
        return list(self._sessions.keys())

    async def close(self) -> None:
        """Close all server connections."""
        logger.info("mcp_closing_connections", server_count=len(self._sessions))
        await self._exit_stack.aclose()
        self._sessions.clear()
        self._server_tools.clear()
        self._routing_map.clear()
