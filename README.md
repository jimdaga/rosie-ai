# Rosie AI

A personal AI work assistant that connects your Google Workspace, Jira, and GitHub into a single conversational interface powered by Claude.

## What It Does

Rosie AI acts as your daily work companion, pulling context from across your tools so you can focus on getting things done instead of switching between apps.

- **Chat with your work data** -- ask questions about emails, docs, and calendar events through a conversational AI interface (Claude via Vertex AI)
- **Email and document search** -- RAG-powered summarization and semantic search across Gmail and Google Docs
- **AI-suggested tasks** -- automatically surfaces action items from emails and conversations
- **Calendar integration** -- view upcoming meetings, get AI-generated meeting prep with relevant context
- **MCP server architecture** -- extensible Model Context Protocol layer for integrating external tools
- **Google OAuth login** -- branded login page with secure OAuth 2.0 authentication
- **Settings management** -- tabbed settings page for managing integrations and preferences

## Tech Stack

- **Language**: Python 3.11+
- **UI**: Streamlit
- **AI**: Claude (Anthropic via Google Vertex AI)
- **Embeddings/RAG**: ChromaDB
- **Tool Integration**: MCP (Model Context Protocol)
- **Storage**: SQLite

## Prerequisites

- Python 3.11+
- A Google Cloud project with OAuth 2.0 credentials and the following APIs enabled:
  - Gmail API
  - Google Calendar API
  - Google Docs API
- Anthropic Claude access via Google Vertex AI
- [uv](https://docs.astral.sh/uv/) (recommended) or pip

## Quick Start

1. Clone the repository:
   ```bash
   git clone https://github.com/jimdaga/rosie-ai.git
   cd rosie-ai
   ```

2. Copy the environment template and configure it:
   ```bash
   cp .env.example .env
   # Edit .env with your settings
   ```

3. Place your `credentials.json` from the Google Cloud Console in the project root.

4. Install dependencies:
   ```bash
   uv sync
   # or
   pip install -e .
   ```

5. Build the knowledge base (indexes your emails and docs):
   ```bash
   local-agent index
   ```

6. Run the app:
   ```bash
   streamlit run src/local_agent/app.py
   ```

## Project Structure

```
src/local_agent/
  app.py            # Streamlit application entry point
  cli.py            # CLI commands (index, sync, etc.)
  config.py         # Configuration and environment loading
  theme.py          # UI theme and styling
  auth/             # Google OAuth authentication
  pages/            # Streamlit multi-page UI (chat, tasks, calendar, settings)
  storage/          # SQLite persistence layer
  query/            # RAG query engine and AI chat
  embeddings/       # ChromaDB vector store and embedding logic
  indexing/         # Email and document indexing pipeline
  gmail/            # Gmail API integration
  gdocs/            # Google Docs API integration
  calendar/         # Google Calendar API integration
  mcp_layer/        # MCP server and tool definitions
  integrations/     # External service connectors (Jira, GitHub)
  sync/             # Background sync and refresh logic
  assets/           # Static assets (images, CSS)
```

## License

This project is licensed under the [GNU Affero General Public License v3.0](LICENSE) (AGPL-3.0).

This means you are free to use, modify, and distribute this software, but if you run a modified version as a network service, you must make your source code available to users of that service. See the [LICENSE](LICENSE) file for the full terms.
