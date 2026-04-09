"""Query engine combining ChromaDB retrieval with Claude reasoning via Vertex AI."""
import os
import json
import time
from datetime import datetime, timedelta
from typing import Generator
from anthropic import AnthropicVertex
import structlog

from local_agent.embeddings.vectorstore import VectorStore
from local_agent.query.prompts import SYSTEM_PROMPT, NO_INFO_RESPONSE
from local_agent.storage.models import (
    create_todo, list_todos, update_todo_status, delete_todo,
    get_todo_counts, update_todo, add_note, list_notes, get_todo_by_id, get_source_url,
    clear_event_link
)
from local_agent.calendar.client import (
    fetch_today_events, fetch_upcoming_events, get_event_by_id,
    format_event_time, get_event_duration_minutes
)

logger = structlog.get_logger()

# Safety guardrails for agentic loop
MAX_TOOL_TURNS = 5      # Max tool calls per query (user locked decision)
MAX_TOKENS_PER_QUERY = 50000  # Total input+output token budget per query

# Tool definitions for Claude
TOOLS = [
    {
        "name": "search_knowledge",
        "description": "Search the knowledge base (emails and meeting notes) for information. Use this when the user asks about their work, team, projects, or any factual question about past communications. Use time_filter when the user mentions a time frame like 'today', 'this week', etc.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "The search query to find relevant information in emails and documents"
                },
                "time_filter": {
                    "type": "string",
                    "enum": ["today", "yesterday", "this_week", "this_month"],
                    "description": "Filter results by recency. Use when the user mentions a time frame. 'today' = since midnight, 'yesterday' = past 24-48h, 'this_week' = past 7 days, 'this_month' = past 30 days. Note: only filters emails (docs lack date metadata)."
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "add_todo",
        "description": "Add a new task to the user's todo list. Use this when the user asks to add, create, or remember a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {
                    "type": "string",
                    "description": "The task description or title"
                },
                "priority": {
                    "type": "string",
                    "enum": ["high", "medium", "low"],
                    "description": "Priority level for the task (default: medium)"
                }
            },
            "required": ["title"]
        }
    },
    {
        "name": "list_todos",
        "description": "List the user's current todos. Use this when the user asks what tasks they have, what's on their todo list, or wants to see pending items.",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {
                    "type": "string",
                    "enum": ["pending", "done"],
                    "description": "Filter by status (optional, defaults to showing all)"
                }
            },
            "required": []
        }
    },
    {
        "name": "complete_todo",
        "description": "Mark a todo as completed. Use this when the user asks to complete, finish, or mark a task as done.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "integer",
                    "description": "The ID of the todo to complete"
                }
            },
            "required": ["id"]
        }
    },
    {
        "name": "update_todo",
        "description": "Update a task's title and/or priority. Use this when the user asks to change, edit, rename, or reprioritize a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "integer",
                    "description": "The ID of the todo to update"
                },
                "title": {
                    "type": "string",
                    "description": "New title for the task"
                },
                "priority": {
                    "type": "string",
                    "enum": ["high", "medium", "low"],
                    "description": "New priority level"
                }
            },
            "required": ["id"]
        }
    },
    {
        "name": "delete_todo",
        "description": "Delete a task permanently. IMPORTANT: You MUST confirm with the user before executing this action. Ask 'Are you sure you want to delete task [title]?' and wait for explicit confirmation before calling this tool.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "integer",
                    "description": "The ID of the todo to delete"
                }
            },
            "required": ["id"]
        }
    },
    {
        "name": "add_note",
        "description": "Add a timestamped note to a task. Use this when the user asks to add a comment, note, or annotation to a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "todo_id": {
                    "type": "integer",
                    "description": "The ID of the todo to add a note to"
                },
                "content": {
                    "type": "string",
                    "description": "The note content"
                }
            },
            "required": ["todo_id", "content"]
        }
    },
    {
        "name": "get_todo_detail",
        "description": "Get full details for a specific task including notes, source provenance, and dates. Use this when the user asks for details about a specific task or wants more information about a task.",
        "input_schema": {
            "type": "object",
            "properties": {
                "id": {
                    "type": "integer",
                    "description": "The ID of the todo to retrieve"
                }
            },
            "required": ["id"]
        }
    },
    {
        "name": "query_calendar",
        "description": "Query the user's Google Calendar for upcoming events. Use this when the user asks about meetings, schedule, calendar, or events. Returns events from the next 7 days.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Natural language query about calendar events (e.g., 'meetings this week', 'next 1:1 with Bob')"
                }
            },
            "required": ["query"]
        }
    },
    {
        "name": "link_task_to_event",
        "description": "Link a task to a calendar event. Use when the user says to link, connect, or associate a task with a meeting or event.",
        "input_schema": {
            "type": "object",
            "properties": {
                "todo_id": {
                    "type": "integer",
                    "description": "The ID of the task to link"
                },
                "event_id": {
                    "type": "string",
                    "description": "The Google Calendar event ID to link to"
                }
            },
            "required": ["todo_id", "event_id"]
        }
    },
    {
        "name": "daily_summary",
        "description": "Get a daily briefing with today's calendar events and pending tasks. Use when the user asks 'what's my day look like?', 'morning briefing', or 'daily summary'.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "meeting_prep",
        "description": "Prepare for a specific meeting by gathering attendees, related emails from attendees, and linked tasks. Use when the user asks to 'prep for' or 'prepare for' a meeting.",
        "input_schema": {
            "type": "object",
            "properties": {
                "event_id": {
                    "type": "string",
                    "description": "The Google Calendar event ID to prepare for"
                }
            },
            "required": ["event_id"]
        }
    }
]


class QueryEngine:
    """
    Agentic query engine using ChromaDB for retrieval and Claude via Vertex AI for reasoning.

    Claude decides whether to search knowledge, manage todos, or respond directly using tool use.
    Maintains conversation history for follow-up context.
    """

    def __init__(
        self,
        vector_store: VectorStore,
        conn,
        calendar_service=None,
        project_id: str = None,
        region: str = None,
        user_name: str = None,
    ):
        """
        Initialize QueryEngine with AnthropicVertex client.

        Args:
            vector_store: VectorStore instance for retrieval
            conn: SQLite connection for todo operations
            calendar_service: Google Calendar API service object (optional)
            project_id: GCP project ID (defaults to ANTHROPIC_VERTEX_PROJECT_ID env var)
            region: GCP region (defaults to CLOUD_ML_REGION env var)
            user_name: Logged-in user's display name (injected into system prompt)
        """
        project_id = project_id or os.getenv("ANTHROPIC_VERTEX_PROJECT_ID", "itpc-gcp-hcm-pe-eng-claude")
        region = region or os.getenv("CLOUD_ML_REGION", "us-east5")

        self.client = AnthropicVertex(project_id=project_id, region=region)
        self.vector_store = vector_store
        self.conn = conn
        self.calendar_service = calendar_service
        self.conversation_history: list[tuple[str, str]] = []
        self.model = os.getenv("CLAUDE_MODEL", "claude-3-5-haiku@20241022")
        self.system_prompt = SYSTEM_PROMPT
        if user_name:
            self.system_prompt = f"The current user is {user_name}.\n\n{SYSTEM_PROMPT}"

        logger.info("query_engine_initialized", project_id=project_id, region=region, model=self.model)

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
                tools=TOOLS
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
                yield f"\n\n[Reached token limit ({total_tokens}/{MAX_TOKENS_PER_QUERY}). Stopping here.]"
                self._add_to_history(user_question, "[token limit reached]")
                return

            # Check for tool use
            tool_use_blocks = [block for block in response.content if block.type == "tool_use"]

            if not tool_use_blocks:
                # No tools — yield final response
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
                yield f"\n\n[Reached turn limit ({turn_count}/{MAX_TOOL_TURNS}). Here's what I found so far.]"
                self._add_to_history(user_question, full_response_text)
                return

            # Execute tools
            logger.info("query_executing_tools", num_tools=len(tool_use_blocks), turn=turn_count)
            tool_results = []
            for tool_block in tool_use_blocks:
                logger.info("executing_tool", tool_name=tool_block.name, tool_input=tool_block.input)
                result = self._execute_tool(tool_block.name, tool_block.input)
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_block.id,
                    "content": result
                })

            # Append to messages and continue loop
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

    def _execute_tool(self, tool_name: str, tool_input: dict) -> str:
        """
        Execute a tool and return the result as a string.

        Args:
            tool_name: Name of the tool to execute
            tool_input: Input parameters for the tool

        Returns:
            Tool result as JSON string or formatted text
        """
        if tool_name == "search_knowledge":
            query = tool_input["query"]
            time_filter = tool_input.get("time_filter")

            where = self._build_time_filter(time_filter) if time_filter else None
            results = self.vector_store.query(query, n_results=10, where=where)

            if not results['documents']:
                if time_filter:
                    return f"No results found for time filter '{time_filter}'. Try a broader search without the time filter."
                return "No relevant information found in the knowledge base."

            # Format context with citations
            return self._format_context(results)

        elif tool_name == "add_todo":
            title = tool_input["title"]
            priority = tool_input.get("priority", "medium")

            todo_id = create_todo(
                self.conn,
                title=title,
                source="user",
                priority=priority
            )

            return json.dumps({
                "success": True,
                "id": todo_id,
                "title": title,
                "priority": priority
            })

        elif tool_name == "list_todos":
            status = tool_input.get("status")
            todos = list_todos(self.conn, status=status)

            # Convert to JSON-serializable format
            return json.dumps([dict(todo) for todo in todos])

        elif tool_name == "complete_todo":
            todo_id = tool_input["id"]
            success = update_todo_status(self.conn, todo_id, "done")

            if success:
                return json.dumps({"success": True, "id": todo_id})
            else:
                return json.dumps({"success": False, "error": f"Todo {todo_id} not found"})

        elif tool_name == "update_todo":
            todo_id = tool_input["id"]
            title = tool_input.get("title")
            priority = tool_input.get("priority")
            success = update_todo(self.conn, todo_id, title=title, priority=priority)
            return json.dumps({"success": success, "id": todo_id})

        elif tool_name == "delete_todo":
            todo_id = tool_input["id"]
            success = delete_todo(self.conn, todo_id)
            return json.dumps({"success": success, "id": todo_id})

        elif tool_name == "add_note":
            todo_id = tool_input["todo_id"]
            content = tool_input["content"]
            note_id = add_note(self.conn, todo_id, content, author="ai")
            return json.dumps({"success": True, "note_id": note_id})

        elif tool_name == "get_todo_detail":
            todo_id = tool_input["id"]
            todo = get_todo_by_id(self.conn, todo_id)
            if todo is None:
                return json.dumps({"error": "Task not found"})
            notes = list_notes(self.conn, todo_id)
            source_url = get_source_url(todo)
            return json.dumps({
                "todo": dict(todo),
                "notes": [dict(n) for n in notes],
                "source_url": source_url
            })

        elif tool_name == "query_calendar":
            if self.calendar_service is None:
                return json.dumps({"error": "Calendar not available. Please re-authorize with calendar permissions."})
            query = tool_input["query"]
            # Get live events for next 7 days
            events = fetch_upcoming_events(self.calendar_service, days_ahead=7)
            # Also search RAG for semantic matching
            rag_results = self.vector_store.query(query, n_results=5)
            # Format live events
            event_list = []
            for e in events:
                event_list.append({
                    "id": e.get("id"),
                    "summary": e.get("summary", "No title"),
                    "start": format_event_time(e),
                    "duration_min": get_event_duration_minutes(e),
                    "attendees": [a.get("email") for a in e.get("attendees", [])],
                    "htmlLink": e.get("htmlLink", ""),
                })
            # Combine with RAG context
            rag_context = ""
            if rag_results['documents']:
                rag_context = "\n\nRelated from knowledge base:\n" + "\n".join(
                    f"- {doc}" for doc in rag_results['documents'][:3]
                )
            return json.dumps({"events": event_list, "rag_context": rag_context})

        elif tool_name == "link_task_to_event":
            todo_id = tool_input["todo_id"]
            event_id = tool_input["event_id"]
            success = update_todo(self.conn, todo_id, event_id=event_id)
            if success and self.calendar_service:
                event = get_event_by_id(self.calendar_service, event_id)
                event_summary = event.get("summary", "Unknown") if event else "Unknown"
                return json.dumps({"success": True, "todo_id": todo_id, "event_summary": event_summary})
            return json.dumps({"success": success, "todo_id": todo_id})

        elif tool_name == "daily_summary":
            events = []
            if self.calendar_service:
                events = fetch_today_events(self.calendar_service, max_results=10)
            pending = list_todos(self.conn, status="pending")
            event_list = [{
                "summary": e.get("summary", "No title"),
                "start": format_event_time(e),
                "duration_min": get_event_duration_minutes(e),
            } for e in events]
            task_list = [{"id": t["id"], "title": t["title"], "priority": t["priority"]} for t in pending[:10]]
            return json.dumps({"today_events": event_list, "pending_tasks": task_list})

        elif tool_name == "meeting_prep":
            if self.calendar_service is None:
                return json.dumps({"error": "Calendar not available."})
            event_id = tool_input["event_id"]
            event = get_event_by_id(self.calendar_service, event_id)
            if not event:
                return json.dumps({"error": f"Event {event_id} not found"})
            attendees = [a.get("email", "") for a in event.get("attendees", [])]
            # Search RAG for emails from attendees
            attendee_context = []
            for email_addr in attendees[:5]:
                results = self.vector_store.query(f"from:{email_addr}", n_results=3)
                if results['documents']:
                    attendee_context.append({
                        "attendee": email_addr,
                        "recent_context": results['documents'][:2]
                    })
            # Find linked tasks
            all_todos = list_todos(self.conn)
            linked_tasks = [t for t in all_todos if t.get("event_id") == event_id]
            return json.dumps({
                "event": {
                    "summary": event.get("summary"),
                    "start": format_event_time(event),
                    "attendees": attendees,
                    "description": event.get("description", ""),
                    "htmlLink": event.get("htmlLink", ""),
                },
                "attendee_context": attendee_context,
                "linked_tasks": [{"id": t["id"], "title": t["title"]} for t in linked_tasks]
            })

        else:
            logger.error("unknown_tool", tool_name=tool_name)
            return json.dumps({"error": f"Unknown tool: {tool_name}"})

    @staticmethod
    def _build_time_filter(time_filter: str) -> dict | None:
        """
        Convert a time_filter string into a ChromaDB where clause.

        Args:
            time_filter: One of "today", "yesterday", "this_week", "this_month"

        Returns:
            ChromaDB where dict filtering on the date metadata field, or None
        """
        now = datetime.now()

        if time_filter == "today":
            start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif time_filter == "yesterday":
            start = (now - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        elif time_filter == "this_week":
            start = now - timedelta(days=7)
        elif time_filter == "this_month":
            start = now - timedelta(days=30)
        else:
            return None

        return {"date": {"$gte": str(int(start.timestamp()))}}

    def _format_context(self, results: dict) -> str:
        """
        Format retrieval results into numbered context entries.

        Args:
            results: Dict with documents and metadatas from VectorStore.query()

        Returns:
            Formatted context string with numbered sources
        """
        context_parts = []

        for i, (doc, metadata) in enumerate(zip(results['documents'], results['metadatas']), start=1):
            source_type = metadata.get('source_type', 'unknown')

            if source_type == 'email':
                subject = metadata.get('subject', 'No Subject')
                date = metadata.get('date', 'Unknown Date')
                source_line = f'[{i}] Email: "{subject}" ({date})'
            elif source_type in ('gdoc_summary', 'gdoc_transcript'):
                title = metadata.get('doc_title', 'Untitled Document')
                label = "Transcript" if source_type == 'gdoc_transcript' else "Doc"
                source_line = f'[{i}] {label}: "{title}"'
            else:
                source_line = f'[{i}] Unknown Source'

            context_parts.append(f"{source_line}\n{doc}\n")

        return "\n".join(context_parts)

    def _build_messages(self, question: str) -> list[dict]:
        """
        Build messages array with conversation history and current question.

        Args:
            question: Current user question

        Returns:
            List of message dicts for Claude API
        """
        messages = []

        # Add last 5 turns from conversation history
        for user_q, assistant_a in self.conversation_history[-5:]:
            messages.append({"role": "user", "content": user_q})
            messages.append({"role": "assistant", "content": assistant_a})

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
        self.conversation_history.append((question, answer))

        # Prune to last 50 turns to avoid unbounded growth
        if len(self.conversation_history) > 50:
            self.conversation_history = self.conversation_history[-50:]

    def reset_history(self):
        """Clear conversation history (for session reset)."""
        self.conversation_history = []
        logger.info("conversation_history_reset")
