# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Build & Run

```bash
uv sync                                    # Install deps (or: pip install -e ".[dev]")
streamlit run src/local_agent/app.py       # Run the app
local-agent index                          # Build knowledge base from Gmail/Docs
local-agent auth                           # Validate OAuth credentials
```

## Test

```bash
pytest                                     # All tests
pytest tests/test_query_engine.py          # Single file
pytest tests/test_todos.py::TestCreateTodo # Single class
pytest -k "test_personality"               # By name pattern
pytest --cov                               # With coverage
```

pytest is configured with `importlib` import mode. Fixtures in `tests/conftest.py` provide `db_conn` (in-memory SQLite with migrations), `mock_credentials`, `mock_anthropic_vertex`, and `vector_store` (temp ChromaDB).

## Architecture

**Streamlit multi-page app** with Google OAuth login gate, Claude AI chat (via Vertex AI), and MCP tool architecture.

### Resource Lifecycle

`app.py` → auth gate → `resources.init_resources()` → pages

All shared state (DB, vector store, MCP client) is initialized once via `@st.cache_resource` in `resources.py`. Pages import from `local_agent.resources`, never construct their own connections.

The MCP event loop (`mcp_loop`) is bound to client sessions — all tool calls must use the same loop instance via `mcp_loop.run_until_complete()`.

### Query Engine (Agentic Loop)

`QueryEngine` in `query/engine.py` runs a multi-turn tool loop with Claude:
1. Sends user message + MCP tools (converted from MCP schema to Claude schema)
2. If Claude calls tools → routes to MCP servers via `MCPClientManager` → feeds results back
3. Repeats until Claude responds with text (max 5 tool turns, 50K token budget)
4. Tool results are automatically indexed into ChromaDB for RAG context

Model is `claude-haiku-4-5@20251001` via `AnthropicVertex` (project/region in env vars).

### MCP Layer

- **MCPClientManager** (`mcp_layer/client.py`): Connects to stdio-based MCP servers, discovers tools, builds routing map (tool_name → server_name), dispatches `call_tool()` to correct server.
- **Rosie Server** (`mcp_layer/rosie_server.py`): FastMCP server exposing todo management + knowledge search. Runs as subprocess. Logs to stderr (stdout reserved for JSON-RPC).
- **Config** (`mcp_layer/config.py`): Defaults to rosie-tools + google-workspace (if OAuth creds found). Override via `~/.local-agent/mcp_servers.json`.

### Database Migrations

Version-based migrations in `storage/database.py` `init_schema()`. No migration files — all SQL is inline. Version stored in `PRAGMA user_version`. Currently at version 6. Migrations are idempotent and auto-applied on every connection.

When adding a migration: increment version number, add a new `if current_version < N:` block, include the SQL, set `PRAGMA user_version = N`, commit.

### Pages

Page functions (`pages/*.py`) take no arguments. They access shared resources via `local_agent.resources` and user state via `st.session_state`. Pages reference each other via stored Page objects (`st.session_state["_page_chat"]`) for `st.switch_page()`.

### Theme

Single `get_theme_css()` function in `theme.py` returns all CSS. Uses CSS variables (`--primary-blue: #3B6BA5`, `--accent-teal`, `--bg-primary`). Dark theme default. Font: Work Sans via Google Fonts.

## Key Conventions

- **No ORM**: Storage layer uses plain functions that accept `sqlite3.Connection` as first arg and return `sqlite3.Row` dicts.
- **Credential encryption**: `storage/encryption.py` uses Fernet symmetric encryption. Key from `LOCAL_AGENT_ENCRYPTION_KEY` env var or auto-generated file.
- **Calendar scope is optional**: `calendar_service` can be `None`. Pages handle this gracefully.
- **Structured logging**: All modules use `structlog.get_logger()`.
- **Task statuses**: `pending` → `in_progress` → `done` (transitions handled by `update_todo_status()`).
- **System prompt composition**: Base prompt from `query/prompts/` markdown files + optional personality text from config + user context (name, email).

## Environment Variables

- `LOCAL_AGENT_DATA_DIR` — Data directory (default: `~/.local-agent/data`)
- `GOOGLE_CLIENT_SECRETS_PATH` — OAuth credentials JSON (default: `credentials.json`)
- `ANTHROPIC_VERTEX_PROJECT_ID` — GCP project for Claude access
- `CLOUD_ML_REGION` — Vertex AI region (default: `us-east5`)
- `CLAUDE_MODEL` — Model ID (default: `claude-haiku-4-5@20251001`)
- `LOCAL_AGENT_ENCRYPTION_KEY` — Fernet key for credential storage
