# MCP Migration Design — Hybrid MCP + RAG Architecture

**Date:** 2026-04-09
**Status:** Approved
**Goal:** Replace Rosie's sync-and-search RAG pipeline with live MCP-based access to Google Workspace, while retaining semantic search for historical queries. Architect for future extensibility (Jira, GitHub, etc.).

---

## Architecture

Three layers: Streamlit UI (unchanged), Query Engine (becomes MCP client), and N MCP servers.

```
┌─────────────────────────────────────┐
│  Streamlit UI (pages unchanged)     │
│  Dashboard / Chat / Tasks / Cal     │
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│  Query Engine (MCP Client)          │
│  - Connects to N MCP servers        │
│  - Discovers tools from each server │
│  - Sends unified tool list to Claude│
│  - Routes tool_use calls to the     │
│    correct server                   │
└──────────────┬──────────────────────┘
               │
     ┌─────────┼──────────┐
     ▼         ▼          ▼
┌─────────┐ ┌──────────┐ ┌─────────────┐
│ Rosie   │ │ Google   │ │ Future:     │
│ Tools   │ │Workspace │ │ Jira,GitHub │
│ MCP     │ │ MCP      │ │ MCP servers │
│ Server  │ │(taylor.) │ │             │
│         │ │          │ └─────────────┘
│- todos  │ │- gmail   │
│- notes  │ │- docs    │
│- RAG    │ │- calendar│
│  search │ │- drive   │
│- daily  │ │          │
│  summary│ │          │
└─────────┘ └──────────┘
```

### Key Decisions

- **taylorwilsdon/google_workspace_mcp** for Google Workspace access (MIT, Python, bring-your-own OAuth, `--read-only` mode, actively maintained)
- **Full MCP migration (Option 3)** — Rosie's own tools also become an MCP server, so the query engine is purely an MCP client. Adding future integrations (Jira, GitHub) = adding a config entry.
- **On-demand RAG feeding** — no background sync. Content gets indexed into the vector store lazily when accessed via MCP.
- **4-phase rollout** — incremental migration with the sync pipeline as a safety net until Phase 3.

---

## Rosie Tools MCP Server

New local MCP server at `src/local_agent/mcp/rosie_server.py`.

### Tools

Extracted from the current `query/engine.py`:

| Tool | Description |
|------|-------------|
| `search_knowledge` | RAG vector search (ChromaDB) with optional `time_filter` |
| `add_todo` | Create a task with title and priority |
| `list_todos` | List tasks, optionally filtered by status |
| `complete_todo` | Mark a task as done |
| `update_todo` | Change a task's title/priority |
| `delete_todo` | Delete a task (Claude must confirm with user first) |
| `add_note` | Add a timestamped note to a task |
| `get_todo_detail` | Get full task details including notes and provenance |
| `daily_summary` | Pending tasks summary (calendar portion moves to Workspace MCP) |
| `meeting_prep` | Linked tasks for a meeting (attendee lookup moves to Workspace MCP) |

### Tools Removed (handled by Workspace MCP)

- `query_calendar` — replaced by Workspace MCP calendar tools
- Calendar event fetching in `daily_summary` and `meeting_prep` — these shrink to the tasks-only side. Claude calls Workspace MCP calendar tools separately and combines the results.

### Implementation

- Built with the Python MCP SDK (`mcp` package)
- Runs as a stdio server, spawned by the query engine
- Thin wrapper around existing `storage/models.py` and `embeddings/vectorstore.py`

---

## Query Engine as MCP Client

The current `QueryEngine` class manages Claude conversation, defines tools, and executes tools. After migration it only manages conversation — MCP servers handle tools.

### Startup Flow

1. Read MCP server config from `~/.local-agent/mcp_servers.json`
2. Initialize MCP client connections to each configured server (stdio subprocess)
3. Discover tools from each server via `tools/list`
4. Convert MCP tool schemas to Claude's tool format
5. Store routing map: `tool_name -> server_connection`

### Query Flow

1. Build messages with conversation history (unchanged)
2. Send to Claude via Vertex AI with unified tool list from all MCP servers
3. Claude returns `tool_use` block -> look up which server owns that tool
4. Forward call to correct MCP server via `tools/call`
5. Return result to Claude -> continue agentic loop

### What Stays the Same

- Conversation history management
- Token budget and turn limits (`MAX_TOOL_TURNS`, `MAX_TOKENS_PER_QUERY`)
- Streaming response to the Streamlit UI
- System prompt structure (content updated, see below)

### MCP Server Configuration

File: `~/.local-agent/mcp_servers.json`

```json
{
  "rosie-tools": {
    "command": "python",
    "args": ["-m", "local_agent.mcp.rosie_server"],
    "env": {}
  },
  "google-workspace": {
    "command": "uvx",
    "args": ["google-workspace-mcp", "--read-only"],
    "env": {
      "GOOGLE_OAUTH_CLIENT_ID": "${GOOGLE_OAUTH_CLIENT_ID}",
      "GOOGLE_OAUTH_CLIENT_SECRET": "${GOOGLE_OAUTH_CLIENT_SECRET}"
    }
  }
}
```

Adding Jira or GitHub later = adding an entry to this file.

---

## Sync Pipeline: What Gets Removed

### Files to Delete (Phase 3)

| File | Reason |
|------|--------|
| `sync/daemon.py` | No more background sync loop |
| `gmail/sync.py` | No more incremental Gmail sync |
| `gmail/labels.py` | No more Gemini label scanning |
| `gmail/parser.py` | No more doc link extraction from email HTML |
| `gdocs/client.py` | No more fetching docs directly |
| `gdocs/extractor.py` | No more text extraction from doc structure |
| `indexing/orchestrator.py` | No more indexing pipeline |
| `indexing/hasher.py` | No more deduplication hashing |
| `embeddings/chunker.py` | No more chunking |
| `calendar/sync.py` | No more calendar sync |
| `calendar/formatter.py` | No more calendar event formatting for RAG |

### Files That Stay

| File | Reason |
|------|--------|
| `embeddings/vectorstore.py` | RAG semantic search still needed |
| `storage/database.py` | Schema for todos, notes, processed_docs |
| `storage/models.py` | Todo/note CRUD operations |
| `auth/oauth.py` | May simplify but stays for user profile |
| `indexing/action_items.py` | Optional: could become a manual "extract tasks" tool |
| `indexing/email_suggestions.py` | Optional: same as above |

---

## RAG Feeding Strategy: On-Demand Indexing

No background sync. Content gets indexed into the vector store lazily:

- The query engine intercepts tool results from the Workspace MCP server before returning them to Claude. When the result contains email or document content, it feeds the text into ChromaDB via the existing vector store.
- This happens transparently in the query engine's tool routing layer — no changes to the MCP servers themselves.
- The vector store grows over time based on what the user actually accesses.
- `search_knowledge` continues to work against the existing + growing index.
- No sync daemon, no staleness, no SSL errors from background threads.

---

## System Prompt Updates

### `02_data_sources.md` — Major Rewrite

- Remove "synced from the last 30 days" language
- Describe live access: "You can read emails, documents, and calendar events directly from Google Workspace"
- Reframe RAG: "You also have a semantic search index for finding related content across your history"
- Update "What you do NOT have access to" (Sheets, Slides, Drive now accessible)

### `03_tools.md` — Remove Hardcoded Tool List

- Replace with guidance: "You have tools from multiple sources. Use Google Workspace tools for live data. Use Rosie tools for task management and semantic search."
- Keep tool budget section

### `04_search_and_citations.md` — Update Search Strategy

- Recent/specific queries ("today's emails about China") -> use Gmail MCP tools directly
- Broad semantic queries ("what have we discussed about EOL support") -> use `search_knowledge` RAG tool
- Fallback: if MCP returns nothing, try RAG; if RAG returns nothing, try MCP with different terms

### Other Prompt Files — Minimal Changes

`01_identity.md`, `05_task_management.md`, `06_calendar_and_meetings.md`, `07_conversation.md` — minor wording updates only.

---

## Settings Page Changes

### Remove

- "Sync Now" button and all sync status UI
- Staleness warnings on Chat and Dashboard pages

### Add

- **MCP Server Status** — which servers are configured and their connection state (connected / disconnected / error)
- **Workspace MCP Auth** — button to trigger OAuth login if not yet authorized
- **RAG Stats** — vector count showing what's in the semantic search index

### Dashboard

- Replace "Last Synced" metric with "MCP Servers" count (connected/total)

---

## Migration Phases

### Phase 1: Rosie Tools MCP Server

Extract existing tools from the query engine into a local MCP server. Query engine becomes an MCP client. Everything works exactly as before, just restructured. No external dependencies yet.

**Validates:** MCP client/server wiring, tool discovery, tool routing.

### Phase 2: Google Workspace MCP Integration

Add the taylorwilsdon server as a second MCP server. Claude now has both Rosie tools and live Workspace access. Keep the sync daemon running in parallel as a safety net.

**Validates:** Live Workspace access, multi-server tool merging, read-only mode with company org.

### Phase 3: Sync Pipeline Removal

Remove the sync daemon, Gmail sync, doc extraction, and all indexing pipeline code. Update system prompts. Slim down the Settings page.

**Validates:** No regressions without the sync pipeline.

### Phase 4: On-Demand RAG Indexing

Add the on-demand indexing path: when Claude reads an email or doc via MCP, optionally feed it into the vector store for future semantic search.

**Validates:** Vector store grows over time, semantic search covers accessed content.

---

## Dependencies

### New

- `mcp` — Python MCP SDK (for building the Rosie Tools server and the MCP client)
- `google-workspace-mcp` (taylorwilsdon) — installed via `uvx` or `pip`, runs as a subprocess

### Existing (kept)

- `chromadb` — vector store for RAG
- `sentence-transformers` — embeddings
- `anthropic` — Claude via Vertex AI
- `streamlit` — UI
- `google-auth`, `google-api-python-client` — OAuth, user profile

### Removed (Phase 3)

- `tenacity` — was used for Google Docs API retry logic
- `beautifulsoup4` — was used for parsing email HTML to extract doc links
