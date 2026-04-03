# Phase 3: Query Interfaces - Context

**Gathered:** 2026-04-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Users can ask natural language questions about their team's work and receive accurate, sourced answers through a CLI chat REPL or a Streamlit web chat UI. Both interfaces share the same backend query engine. Continuous sync and background polling are Phase 4.

</domain>

<decisions>
## Implementation Decisions

### Answer generation
- Use Claude via **Vertex AI** for reasoning over retrieved chunks (QUER-03) — `from anthropic import AnthropicVertex`, NOT `anthropic.Anthropic()`
- Auth via Google Cloud Application Default Credentials (gcloud ADC) — NO `ANTHROPIC_API_KEY` needed
- Env vars: `ANTHROPIC_VERTEX_PROJECT_ID` (default: `itpc-gcp-hcm-pe-eng-claude`), `CLOUD_ML_REGION` (default: `us-east5`)
- Model: `claude-sonnet-4-6-20250514`
- Client init: `AnthropicVertex(project_id=project_id, region=region)` — reads project_id/region from env vars with defaults
- Retrieve top 5 chunks from ChromaDB for each query
- Inline citations in answer text: numbered references [1][2] with a source list at the bottom showing email subject/date or doc title (Perplexity-style)
- Stream responses token-by-token in both CLI and web UI using Claude streaming API (same `.messages.stream()` API as direct Anthropic, just different client)
- When no relevant information found: "I don't have information about that. Try syncing recent emails or asking about [related topics I do know about]." — honest with suggestions

### CLI query UX
- Interactive-only: `local-agent chat` opens a REPL conversation loop (no one-shot `ask` command)
- Add `chat` subcommand to existing argparse CLI (alongside auth, sync, index)
- Use `rich` library for terminal output: colored text, bold headers, formatted source citations, streaming
- Minimal prompt: show `rosie> ` immediately, no welcome message or preamble
- Exit via Ctrl+C or typing 'exit'/'quit'

### Web chat UI
- Streamlit app with built-in chat components (`st.chat_message`, `st.chat_input`, `st.write_stream`)
- Chat + sidebar layout: main area for conversation, sidebar shows knowledge base stats (email count, doc count, last sync time) and possibly a "Sync now" button
- Streamlit imports the query engine module directly as Python — no separate HTTP API server needed
- Both CLI and Streamlit share the same query engine module (INTF-03 requirement)

### Conversation context
- Session-based memory: keep conversation history in memory, reset when session closes
- Last 5 Q&A turns included in Claude prompt for follow-up context
- Every question (including follow-ups) triggers a new ChromaDB retrieval — always re-retrieve to stay grounded in data
- Conversation history + fresh retrieval results both sent to Claude for each turn

### Claude's Discretion
- Exact Claude prompt/system prompt design for RAG reasoning
- Rich formatting details (colors, spacing)
- Streamlit page title and favicon
- Error handling for Claude API failures
- Exact sidebar stats layout

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

No external specs — requirements are fully captured in decisions above and in `.planning/REQUIREMENTS.md` (QUER-01, QUER-03, QUER-05, INTF-01, INTF-02, INTF-03).

### Prior phase context
- `.planning/phases/01-foundation-data-access/01-CONTEXT.md` — OAuth, Gmail sync, database schema, project structure decisions
- `.planning/phases/02-knowledge-base-rag/02-CONTEXT.md` — Agent named "Rosie", meeting detection, chunking strategy, ChromaDB setup

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `src/local_agent/embeddings/vectorstore.py` — `VectorStore.query()` returns ranked chunks with documents, metadatas, distances. Ready to use for RAG retrieval.
- `src/local_agent/cli.py` — argparse CLI with subcommands (auth, sync, index). Add `chat` subcommand here.
- `src/local_agent/auth/oauth.py` — `get_credentials()` for Google auth (needed if web UI triggers sync)
- `src/local_agent/indexing/orchestrator.py` — `run_indexing()` for sync-from-UI feature

### Established Patterns
- structlog for all logging
- python-dotenv for config (GOOGLE_CLIENT_SECRETS_PATH, LOCAL_AGENT_DATA_DIR)
- `~/.local-agent/data/` for all local data (SQLite, ChromaDB, tokens)
- ChromaDB collection name: `rosie_knowledge`

### Integration Points
- New query engine module: retrieval (VectorStore) + Claude API reasoning + response formatting
- CLI `chat` subcommand: imports query engine, runs REPL loop
- Streamlit app: imports same query engine, renders in chat UI
- `pyproject.toml`: add `anthropic[vertex]`, `rich`, `streamlit` dependencies

</code_context>

<specifics>
## Specific Ideas

- User specifically chose Streamlit over FastAPI/Gradio/React — wants Python-only stack, no build step
- User wants minimal CLI prompt (`rosie> `) — no verbose welcome messages
- Interactive REPL only — no one-shot `ask` command (user prefers conversational interaction)

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-query-interfaces*
*Context gathered: 2026-04-03*
