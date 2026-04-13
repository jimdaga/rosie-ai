"""Query engine using MCP client for tool discovery and execution via Vertex AI."""
import asyncio
import os
from typing import Generator
from anthropic import AnthropicVertex
import structlog

from local_agent.mcp_layer.client import MCPClientManager
from local_agent.query.prompts import SYSTEM_PROMPT
from local_agent.embeddings.indexer import index_tool_result

logger = structlog.get_logger()

# Safety guardrails for agentic loop
MAX_TOOL_TURNS = 5      # Max tool calls per query (user locked decision)
MAX_TOKENS_PER_QUERY = 150000  # Total input+output token budget per query


class QueryEngine:
    """
    Agentic query engine using MCP tools and Claude via Vertex AI for reasoning.

    Claude decides whether to use tools or respond directly via MCP-discovered tools.
    Maintains conversation history for follow-up context.
    """

    def __init__(
        self,
        mcp_client: MCPClientManager,
        mcp_loop: asyncio.AbstractEventLoop = None,
        vector_store=None,
        project_id: str = None,
        region: str = None,
        user_name: str = None,
        user_email: str = None,
    ):
        """
        Initialize QueryEngine with AnthropicVertex client and MCP tool routing.

        Args:
            mcp_client: MCPClientManager for tool discovery and execution
            mcp_loop: Event loop the MCP sessions are bound to (reuse for all calls)
            project_id: GCP project ID (defaults to ANTHROPIC_VERTEX_PROJECT_ID env var)
            region: GCP region (defaults to CLOUD_ML_REGION env var)
            user_name: Logged-in user's display name (injected into system prompt)
            user_email: Logged-in user's Google email (used for Workspace MCP tools)
        """
        project_id = project_id or os.getenv("ANTHROPIC_VERTEX_PROJECT_ID", "itpc-gcp-hcm-pe-eng-claude")
        region = region or os.getenv("CLOUD_ML_REGION", "us-east5")

        self.client = AnthropicVertex(project_id=project_id, region=region)
        self.mcp_client = mcp_client
        self.mcp_loop = mcp_loop or asyncio.new_event_loop()
        self.vector_store = vector_store
        self.conversation_history: list[tuple[str, str]] = []
        self.model = os.getenv("CLAUDE_MODEL", "claude-haiku-4-5@20251001")

        # Start with base system prompt
        self.system_prompt = SYSTEM_PROMPT

        # Inject personality customization BEFORE user context
        from local_agent.config import get_personality_text
        personality = get_personality_text()
        if personality and personality != "Friendly and helpful. Keep responses concise but thorough.":
            self.system_prompt = f"Personality instructions: {personality}\n\n{self.system_prompt}"

        # Prepend user context (existing pattern)
        user_context = []
        if user_name:
            user_context.append(f"The current user is {user_name}.")
        if user_email:
            user_context.append(f"Their Google email is {user_email}. Always use this email for Google Workspace tool calls (e.g., user_google_email parameter).")
        if user_context:
            self.system_prompt = " ".join(user_context) + "\n\n" + self.system_prompt

        logger.info("query_engine_initialized", project_id=project_id, region=region, model=self.model)

    def _get_tools(self) -> list[dict]:
        """Get available tools from MCP client in Claude format.

        Returns:
            List of tool definitions with name, description, input_schema
        """
        return self.mcp_client.get_claude_tools()

    async def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
        """Execute a tool via MCP client routing.

        Args:
            tool_name: Name of the tool to execute
            tool_input: Input parameters for the tool

        Returns:
            Tool result as string
        """
        return await self.mcp_client.call_tool(tool_name, tool_input)

    def query(self, user_question: str) -> Generator[str, None, None]:
        """
        Query the assistant and stream Claude's response.

        Multi-turn agentic loop with safety guardrails:
        - Max 5 tool turns per query
        - 50K token budget cap (input + output)
        - Graceful stop with partial results when limits hit

        Args:
            user_question: Natural language question from user

        Yields:
            Streaming text chunks from Claude's response
        """
        messages = self._build_messages(user_question)
        tools = self._get_tools()

        # Use the event loop the MCP sessions are bound to.
        loop = self.mcp_loop

        turn_count = 0
        total_input_tokens = 0
        total_output_tokens = 0

        while True:
            # Phase 1: Non-streaming call with tools
            logger.info("query_phase1_tools", question=user_question, turn=turn_count)
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                messages=messages,
                system=self.system_prompt,
                tools=tools
            )

            # Track tokens
            total_input_tokens += response.usage.input_tokens
            total_output_tokens += response.usage.output_tokens
            total_tokens = total_input_tokens + total_output_tokens

            # Check token budget
            if total_tokens > MAX_TOKENS_PER_QUERY:
                logger.warning("token_budget_exceeded", total_tokens=total_tokens, limit=MAX_TOKENS_PER_QUERY)
                # Yield any text from this response first
                for block in response.content:
                    if block.type == "text":
                        yield block.text
                yield "\n\n---\n*I've gathered a lot of information for this response and need to stop here. Try a more specific question if you need more detail.*"
                self._add_to_history(user_question, "[token limit reached]")
                return

            # Check for tool use
            tool_use_blocks = [block for block in response.content if block.type == "tool_use"]

            if not tool_use_blocks:
                # No tools -- yield final response
                logger.info("query_final_response", turn=turn_count)
                full_response_text = ""
                for block in response.content:
                    if block.type == "text":
                        full_response_text += block.text
                        yield block.text
                self._add_to_history(user_question, full_response_text)
                return

            # Increment turn counter BEFORE executing tools
            turn_count += 1

            # Check turn limit BEFORE executing tools
            if turn_count > MAX_TOOL_TURNS:
                logger.warning("max_turns_exceeded", turns=turn_count, limit=MAX_TOOL_TURNS)
                full_response_text = ""
                for block in response.content:
                    if block.type == "text":
                        full_response_text += block.text
                        yield block.text
                yield "\n\n---\n*That's everything I could find. Let me know if you'd like me to dig deeper into any of these.*"
                self._add_to_history(user_question, full_response_text)
                return

            # Execute tools via MCP
            logger.info("query_executing_tools", num_tools=len(tool_use_blocks), turn=turn_count)
            tool_results = []
            for tool_block in tool_use_blocks:
                logger.info("executing_tool", tool_name=tool_block.name, tool_input=tool_block.input)
                result = loop.run_until_complete(self._execute_tool(tool_block.name, tool_block.input))

                # On-demand RAG indexing: feed Workspace MCP content into vector store
                if self.vector_store:
                    try:
                        index_tool_result(self.vector_store, tool_block.name, result)
                    except Exception:
                        pass  # Don't let indexing failures block the query

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_block.id,
                    "content": result
                })

            # Append to messages and continue loop
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

    def _build_messages(self, question: str) -> list[dict]:
        """
        Build messages array with conversation history and current question.
        Truncates long history entries and limits total history to stay under
        the model's context window.

        Args:
            question: Current user question

        Returns:
            List of message dicts for Claude API
        """
        messages = []

        # Add recent turns from conversation history, truncating long responses
        # to prevent prompt overflow. Work backwards to prioritize recent turns.
        max_chars_per_entry = 4000  # ~1000 tokens per entry
        max_history_chars = 40000  # ~10K tokens total for history
        total_chars = 0

        recent_history = self.conversation_history[-5:]
        for user_q, assistant_a in recent_history:
            truncated_q = user_q[:max_chars_per_entry]
            truncated_a = assistant_a[:max_chars_per_entry]
            entry_chars = len(truncated_q) + len(truncated_a)

            if total_chars + entry_chars > max_history_chars:
                break

            messages.append({"role": "user", "content": truncated_q})
            messages.append({"role": "assistant", "content": truncated_a})
            total_chars += entry_chars

        # Add current question (no context prepending - context comes from tools)
        messages.append({"role": "user", "content": question})

        return messages

    def _add_to_history(self, question: str, answer: str):
        """
        Add Q&A pair to conversation history.

        Args:
            question: User question
            answer: Assistant's full response text
        """
        # Truncate long answers before storing to prevent history bloat
        self.conversation_history.append((question, answer[:8000]))

        # Prune to last 20 turns to avoid unbounded growth
        if len(self.conversation_history) > 20:
            self.conversation_history = self.conversation_history[-20:]

    def reset_history(self):
        """Clear conversation history (for session reset)."""
        self.conversation_history = []
        logger.info("conversation_history_reset")

    def generate_title(self, question: str, answer: str) -> str:
        """Generate a short conversation title from the first exchange."""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=20,
            system="Generate a concise 3-6 word title for this conversation. Return only the title, no quotes or punctuation.",
            messages=[
                {"role": "user", "content": question[:500]},
                {"role": "assistant", "content": answer[:500]},
                {"role": "user", "content": "Generate a short title for the conversation above."},
            ],
        )
        title = ""
        for block in response.content:
            if block.type == "text":
                title += block.text
        return title.strip().strip('"\'')

