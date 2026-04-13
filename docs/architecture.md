## Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Streamlit App                               │
│                                                                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │
│  │Dashboard │ │  Chat    │ │  Tasks   │ │ Calendar │ │ Settings │ │
│  └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘ │
│       │             │            │             │            │       │
│       └─────────────┴────────────┴─────────────┴────────────┘       │
│                              │                                      │
│                     ┌────────┴────────┐                             │
│                     │  resources.py   │  @st.cache_resource         │
│                     │  (shared state) │                             │
│                     └───┬────┬────┬───┘                             │
│                         │    │    │                                  │
└─────────────────────────┼────┼────┼─────────────────────────────────┘
                          │    │    │
              ┌───────────┘    │    └───────────┐
              ▼                ▼                ▼
     ┌────────────────┐ ┌───────────┐ ┌─────────────────┐
     │  SQLite + WAL  │ │ ChromaDB  │ │  MCP Clients    │
     │  (database.py) │ │ (vectors) │ │  (client.py)    │
     └────────────────┘ └───────────┘ └────┬───────┬────┘
                                           │       │
                                    ┌──────┘       └──────┐
                                    ▼                     ▼
                          ┌──────────────────┐  ┌──────────────────┐
                          │  rosie-tools     │  │ google-workspace │
                          │  (FastMCP)       │  │ (external)       │
                          │                  │  │                  │
                          │  - todo CRUD     │  │  - Gmail         │
                          │  - search KB     │  │  - Calendar      │
                          │  - daily summary │  │  - Docs          │
                          └──────────────────┘  └──────────────────┘
```

### Authentication Flow

```
Browser                    Streamlit App                Google OAuth
  │                            │                            │
  ├──── GET / ────────────────►│                            │
  │                            │                            │
  │                     ┌──────┴──────┐                     │
  │                     │ token.json  │                     │
  │                     │  exists?    │                     │
  │                     └──────┬──────┘                     │
  │                            │                            │
  │                      No    │   Yes (valid/refreshable)  │
  │                     ┌──────┴──────┐                     │
  │                     ▼             ▼                     │
  │◄── Login Page ──────┤      Load App                     │
  │                     │                                   │
  │── Click "Sign in" ─►│                                   │
  │                     ├── InstalledAppFlow ───────────────►│
  │◄── Google consent ──┼───────────────────────────────────┤
  │── Approve ──────────┼───────────────────────────────────►│
  │                     │◄── credentials ───────────────────┤
  │                     │                                   │
  │                     ├── Save token.json                 │
  │                     ├── Clear cache                     │
  │◄── Load App ────────┤                                   │
```

### Query Engine (Agentic Loop)

```
User Message
     │
     ▼
┌─────────────────────────────────────────────────────┐
│                   QueryEngine                        │
│                                                      │
│  System Prompt = base + personality + user context   │
│                                                      │
│  ┌────────────────────────────────────────────────┐  │
│  │              Agentic Loop                      │  │
│  │         (max 5 turns, 50K tokens)              │  │
│  │                                                │  │
│  │  ┌──────────────┐    ┌─────────────────────┐   │  │
│  │  │ Claude API   │───►│ Tool calls?         │   │  │
│  │  │ (Vertex AI)  │    │                     │   │  │
│  │  └──────────────┘    └──────┬──────────┬───┘   │  │
│  │                        Yes  │          │ No    │  │
│  │                             ▼          ▼       │  │
│  │                    ┌──────────────┐  Stream    │  │
│  │                    │ MCP Client   │  Response  │  │
│  │                    │ call_tool()  │     │      │  │
│  │                    └──────┬───────┘     │      │  │
│  │                           │             │      │  │
│  │                           ▼             │      │  │
│  │                    ┌──────────────┐     │      │  │
│  │                    │ Index result │     │      │  │
│  │                    │ in ChromaDB  │     │      │  │
│  │                    └──────┬───────┘     │      │  │
│  │                           │             │      │  │
│  │                    Feed back to Claude  │      │  │
│  │                    (loop continues)     │      │  │
│  └─────────────────────────────────────────┘      │  │
│                                                      │
└──────────────────────────────────────────────────────┘
                         │
                         ▼
                  Streamed Response
```

### MCP Tool Routing

```
QueryEngine
     │
     │  tools = MCP schema → Claude schema
     │
     ▼
┌──────────────────────────────────────────┐
│           MCPClientManager               │
│                                          │
│  Routing Map (built at startup):         │
│  ┌─────────────────┬──────────────────┐  │
│  │ Tool Name       │ Server           │  │
│  ├─────────────────┼──────────────────┤  │
│  │ add_todo        │ rosie-tools      │  │
│  │ search_knowledge│ rosie-tools      │  │
│  │ list_todos_tool │ rosie-tools      │  │
│  │ gmail_search    │ google-workspace │  │
│  │ calendar_list   │ google-workspace │  │
│  │ docs_search     │ google-workspace │  │
│  └─────────────────┴──────────────────┘  │
│                                          │
│  call_tool(name, args)                   │
│       │                                  │
│       ├── lookup server in routing map   │
│       ├── get session for server         │
│       └── session.call_tool(name, args)  │
│                                          │
└──────────────────────────────────────────┘
          │                    │
          ▼                    ▼
  ┌──────────────┐    ┌──────────────┐
  │ rosie-tools  │    │ google-ws    │
  │ (subprocess) │    │ (subprocess) │
  │   stdio      │    │   stdio      │
  └──────────────┘    └──────────────┘
```

### Data Layer

```
┌─────────────────────────────────────────────────────┐
│                    SQLite (WAL mode)                  │
│                                                      │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ messages │  │ todos        │  │ credentials   │  │
│  │          │  │              │  │               │  │
│  │ Gmail    │  │ pending      │  │ Fernet-       │  │
│  │ archive  │  │ in_progress  │  │ encrypted     │  │
│  │          │  │ done         │  │ Jira/GitHub   │  │
│  └──────────┘  └──────┬───────┘  └───────────────┘  │
│                       │                              │
│                ┌──────┴───────┐                      │
│                │ task_notes   │  ┌────────────────┐  │
│                │              │  │ task_          │  │
│                │ user / ai    │  │ suggestions    │  │
│                │ authored     │  │ (AI-extracted) │  │
│                └──────────────┘  └────────────────┘  │
│                                                      │
│  Migration: PRAGMA user_version (currently v6)       │
│  Applied on every connection via init_schema()       │
└─────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────┐
│                ChromaDB (Vector Store)                │
│                                                      │
│  Embeddings: sentence-transformers                   │
│  Content: Gmail bodies, Google Docs, tool results    │
│  Query: similarity search for RAG context            │
└─────────────────────────────────────────────────────┘
```

### Page Routing

```
app.py
  │
  ├── Auth Gate (has_valid_credentials?)
  │     │
  │     ├── No  → Login Page (st.stop)
  │     │
  │     └── Yes → init_resources()
  │                  │
  │                  ▼
  │            st.navigation()
  │                  │
  │     ┌────────────┼────────────┬──────────────┐
  │     ▼            ▼            ▼              ▼
  │  Dashboard    Chat         Tasks          Calendar
  │  (default)    │            │              │
  │               │            │              │
  │               ▼            ▼              ▼
  │          QueryEngine    SQLite CRUD    Google Calendar
  │          + MCP tools    + detail view  API + meeting
  │          + streaming    + notes        prep via Chat
  │
  └── System section
        │
        ▼
     Settings
     (5 tabs: User, General, Jira, GitHub, Google)
```
