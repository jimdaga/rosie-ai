# Architecture Research

**Domain:** Personal AI Knowledge Agent (Local, Python-based)
**Researched:** 2026-04-03
**Confidence:** HIGH

## Standard Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    INTERFACE LAYER                           │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────┐              ┌──────────────────────────┐      │
│  │   CLI   │              │   Web Chat UI (FastAPI)  │      │
│  └────┬────┘              └────────┬─────────────────┘      │
│       │                            │                         │
│       └────────────┬───────────────┘                         │
├────────────────────┴─────────────────────────────────────────┤
│                  ORCHESTRATION LAYER                         │
├─────────────────────────────────────────────────────────────┤
│  ┌────────────────────────────────────────────────────┐     │
│  │           Agent Orchestrator (LangGraph)           │     │
│  │   (Query Planning, Tool Selection, Response Gen)   │     │
│  └──────────┬─────────────────────────────┬───────────┘     │
│             │                             │                  │
│             ↓                             ↓                  │
│  ┌──────────────────┐         ┌──────────────────────┐      │
│  │  Cloud LLM API   │         │    Memory System     │      │
│  │ (Claude/GPT-4)   │         │ (Context + History)  │      │
│  └──────────────────┘         └──────────────────────┘      │
├─────────────────────────────────────────────────────────────┤
│                    PROCESSING LAYER                          │
├─────────────────────────────────────────────────────────────┤
│  ┌────────────┐  ┌────────────┐  ┌────────────────────┐    │
│  │  Ingestion │  │ Embedding  │  │    Retrieval       │    │
│  │  Pipeline  │  │ Generator  │  │   (RAG Query)      │    │
│  └─────┬──────┘  └──────┬─────┘  └─────────┬──────────┘    │
│        │                │                   │                │
├────────┴────────────────┴───────────────────┴────────────────┤
│                     DATA LAYER                               │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────┐   │
│  │  Raw Data    │  │   Vector     │  │    Auth Store   │   │
│  │  (SQLite)    │  │   Store      │  │   (Encrypted    │   │
│  │              │  │ (ChromaDB or │  │    Tokens)      │   │
│  │              │  │  SQLite-vec) │  │                 │   │
│  └──────────────┘  └──────────────┘  └─────────────────┘   │
└─────────────────────────────────────────────────────────────┘
     ↑
     │ (OAuth2 via Google Workspace APIs)
     │
┌────┴─────────────────────────────────────────────────────────┐
│              EXTERNAL DATA SOURCES                            │
├──────────────────────────────────────────────────────────────┤
│    Gmail API    │   Google Docs API   │   Google Meet       │
└──────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| **CLI Interface** | Command-line query interface, displays results | Python argparse/click, rich for formatting |
| **Web Chat UI** | Browser-based chat interface with streaming | FastAPI + WebSockets + React/simple HTML |
| **Agent Orchestrator** | Query planning, tool selection, response generation | LangGraph (state machine for agent flow) |
| **Cloud LLM** | Natural language understanding and generation | Claude/GPT-4 API via LangChain |
| **Memory System** | Short-term conversation context + long-term facts | In-memory buffer + SQLite for persistence |
| **Ingestion Pipeline** | Continuous sync from Google Workspace APIs | Background worker (Celery or simple scheduler) |
| **Embedding Generator** | Convert text chunks to vector embeddings | OpenAI text-embedding-3-small or similar |
| **Retrieval (RAG)** | Semantic search over knowledge base | Vector similarity search + reranking |
| **Raw Data Store** | Store original emails, docs, meeting notes | SQLite with full-text search |
| **Vector Store** | Store and query embeddings | ChromaDB (dev) or SQLite-vec (production) |
| **Auth Store** | OAuth2 tokens, encrypted credentials | Encrypted SQLite or OS keychain |

## Recommended Project Structure

```
local-agent/
├── src/
│   ├── interfaces/              # User-facing interfaces
│   │   ├── cli.py              # Command-line interface
│   │   └── web/                # Web chat UI
│   │       ├── app.py          # FastAPI application
│   │       ├── websocket.py    # WebSocket handlers for streaming
│   │       └── static/         # Frontend assets
│   ├── orchestration/           # Agent orchestration logic
│   │   ├── agent.py            # Main agent orchestrator (LangGraph)
│   │   ├── prompts.py          # System prompts and templates
│   │   └── tools.py            # Agent tools (search, retrieval)
│   ├── ingestion/              # Data ingestion pipeline
│   │   ├── scheduler.py        # Background job scheduler
│   │   ├── gmail_sync.py       # Gmail API integration
│   │   ├── docs_sync.py        # Google Docs API integration
│   │   └── processors/         # Content processors
│   │       ├── email.py        # Email parsing and extraction
│   │       ├── document.py     # Document parsing
│   │       └── chunker.py      # Text chunking strategies
│   ├── retrieval/              # RAG and search
│   │   ├── embeddings.py       # Embedding generation
│   │   ├── vector_store.py     # Vector database interface
│   │   └── retriever.py        # RAG retrieval logic
│   ├── storage/                # Data persistence
│   │   ├── database.py         # SQLite operations
│   │   ├── auth.py             # OAuth2 credential management
│   │   └── migrations/         # Database schema migrations
│   ├── config/                 # Configuration management
│   │   ├── settings.py         # Application settings
│   │   └── auth_config.py      # OAuth2 configuration
│   └── utils/                  # Shared utilities
│       ├── logging.py          # Logging setup
│       └── errors.py           # Custom exceptions
├── tests/                      # Test suite
│   ├── unit/                   # Unit tests
│   └── integration/            # Integration tests
├── data/                       # Local data storage (gitignored)
│   ├── db/                     # SQLite databases
│   ├── vectors/                # Vector store data
│   └── logs/                   # Application logs
├── .env.example                # Environment variable template
├── requirements.txt            # Python dependencies
└── README.md                   # Project documentation
```

### Structure Rationale

- **interfaces/:** Separates CLI and Web UI from business logic, making it easy to add new interfaces later
- **orchestration/:** Centralizes agent logic, prompts, and tool definitions for maintainability
- **ingestion/:** Isolates data source integrations from processing logic, enables easy addition of new sources
- **retrieval/:** Decouples embedding generation from storage, allows swapping vector databases
- **storage/:** Centralizes all persistence concerns, makes it easier to migrate from SQLite if needed
- **data/ (local):** Keeps all local data in one place, excluded from git for security

## Architectural Patterns

### Pattern 1: Agentic RAG with LangGraph

**What:** Use LangGraph to orchestrate a state machine where the agent decides when to retrieve context, when to query the LLM, and when to refine results. Unlike naive RAG (always retrieve), agentic RAG lets the agent plan its approach.

**When to use:** When queries vary in complexity—some need context retrieval, others can be answered from conversation history. Essential for personal knowledge agents where query types are unpredictable.

**Trade-offs:** 
- **Pros:** More accurate, context-aware, reduces unnecessary retrieval, lower token costs
- **Cons:** More complex than naive RAG, requires careful prompt engineering, longer latency for multi-step queries

**Example:**
```python
from langgraph.graph import StateGraph, END

# Define agent state
class AgentState(TypedDict):
    query: str
    context: List[str]
    response: str
    plan: str

# Build graph
workflow = StateGraph(AgentState)
workflow.add_node("plan", plan_query)      # Decide: retrieve or answer directly?
workflow.add_node("retrieve", retrieve_context)  # RAG retrieval
workflow.add_node("generate", generate_response)  # LLM generation

workflow.add_edge("plan", "retrieve", condition=needs_context)
workflow.add_edge("plan", "generate", condition=no_context_needed)
workflow.add_edge("retrieve", "generate")
workflow.add_edge("generate", END)

agent = workflow.compile()
```

### Pattern 2: Background Sync with Incremental Updates

**What:** Run a background worker (Celery or simple scheduler) that continuously polls Gmail/Docs APIs for new content, processes only deltas, and updates the vector store incrementally. Use API push notifications (webhooks) where available.

**When to use:** For "near real-time" freshness without manual refresh commands. Critical for personal agents where stale data undermines trust.

**Trade-offs:**
- **Pros:** Data always fresh, no user intervention, incremental processing is efficient
- **Cons:** Adds complexity (background workers), requires handling API rate limits, error recovery

**Example:**
```python
from celery import Celery
from celery.schedules import crontab

app = Celery('local_agent', broker='redis://localhost:6379/0')

@app.task
def sync_gmail_incremental():
    """Sync new Gmail messages since last sync"""
    last_sync = get_last_sync_timestamp()
    messages = gmail_api.list_messages(after=last_sync)
    
    for msg in messages:
        # Process only new messages
        content = gmail_api.get_message(msg['id'])
        chunks = chunk_email(content)
        embeddings = embed_chunks(chunks)
        vector_store.add(embeddings)
    
    update_sync_timestamp()

# Schedule every 5 minutes
app.conf.beat_schedule = {
    'sync-gmail': {
        'task': 'sync_gmail_incremental',
        'schedule': crontab(minute='*/5'),
    },
}
```

### Pattern 3: Streaming Chat UI with FastAPI + WebSockets

**What:** Use FastAPI with WebSockets to stream LLM responses token-by-token to the browser, avoiding long wait times for complete responses. Essential for good UX with cloud LLMs.

**When to use:** Web chat interfaces where users expect real-time feedback (like ChatGPT). Not needed for CLI (though you can print token-by-token there too).

**Trade-offs:**
- **Pros:** Better perceived performance, users see progress immediately, can cancel long responses
- **Cons:** More complex than request/response, requires WebSocket connection management

**Example:**
```python
from fastapi import FastAPI, WebSocket
from langchain.callbacks.base import BaseCallbackHandler

app = FastAPI()

class StreamingCallbackHandler(BaseCallbackHandler):
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
    
    async def on_llm_new_token(self, token: str, **kwargs):
        await self.websocket.send_text(token)

@app.websocket("/chat")
async def chat(websocket: WebSocket):
    await websocket.accept()
    
    while True:
        query = await websocket.receive_text()
        callback = StreamingCallbackHandler(websocket)
        
        # Agent streams response via callback
        await agent.arun(query, callbacks=[callback])
        await websocket.send_text("[DONE]")
```

### Pattern 4: Recursive Chunking with Overlap

**What:** Split documents into 512-token chunks with 50-100 token overlap (10-20%). Preserves context across chunk boundaries, improving retrieval accuracy.

**When to use:** Default for all document chunking. Benchmark-validated as best general-purpose strategy (69% accuracy in 2026 tests).

**Trade-offs:**
- **Pros:** Balances granularity with context, prevents splitting mid-concept, widely tested
- **Cons:** Overlap increases storage (10-20% more), slightly more embeddings to generate

**Example:**
```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

def chunk_document(text: str) -> List[str]:
    """Split text into overlapping chunks"""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=512,           # tokens (approx 4 chars per token)
        chunk_overlap=100,        # 20% overlap
        separators=["\n\n", "\n", ". ", " ", ""],
        length_function=len,
    )
    return splitter.split_text(text)
```

## Data Flow

### Query Flow

```
User Query (CLI or Web)
    ↓
Agent Orchestrator (LangGraph)
    ↓
┌───┴─────────────────────────────────────┐
│ Decision: Need context?                 │
│   YES → Retrieve from Vector Store      │
│   NO → Use conversation history only    │
└───┬─────────────────────────────────────┘
    ↓
┌───┴──────────────────────────────────────┐
│ Retrieval (if needed):                   │
│   1. Generate query embedding            │
│   2. Vector similarity search            │
│   3. Rerank by relevance                 │
│   4. Return top K chunks                 │
└───┬──────────────────────────────────────┘
    ↓
Cloud LLM (Claude/GPT-4)
    ├─ Input: System prompt + context + query
    └─ Output: Generated response
    ↓
Response Formatter
    ↓
Interface (CLI or Web UI with streaming)
```

### Ingestion Flow

```
Background Scheduler (every 5 min)
    ↓
Gmail/Docs API
    ├─ List new items since last sync
    └─ Fetch full content for each item
    ↓
Content Processors
    ├─ Parse emails → extract body, metadata
    ├─ Parse docs → extract text, links
    └─ Extract meeting summaries
    ↓
Chunking Strategy (Recursive, 512 tokens, 20% overlap)
    ↓
Embedding Generator (text-embedding-3-small)
    ├─ Batch chunks (efficiency)
    └─ Generate vector embeddings
    ↓
Parallel Storage:
    ├─ Raw Data Store (SQLite) ← Original content
    └─ Vector Store (ChromaDB/SQLite-vec) ← Embeddings
    ↓
Update Last Sync Timestamp
```

### Memory System Flow

```
┌─────────────────────────────────────────┐
│         Memory System                    │
├─────────────────────────────────────────┤
│ Short-Term (In-Memory Buffer)           │
│   - Current conversation (last 5 turns) │
│   - Query context (for clarifications)  │
├─────────────────────────────────────────┤
│ Long-Term (SQLite Persistence)          │
│   - Conversation history                │
│   - User preferences/defaults           │
│   - Entity memory (team member facts)   │
└─────────────────────────────────────────┘
         ↓                    ↓
    Agent Queries         Periodic Cleanup
    (read context)        (prune old sessions)
```

## Scaling Considerations

| Scale | Architecture Adjustments | Notes |
|-------|--------------------------|-------|
| **1 user (you)** | SQLite for everything, ChromaDB local, simple scheduler (no Celery) | Start here. No need for Redis/Celery initially. |
| **3-8 users (small team)** | Same architecture, but monitor SQLite lock contention | SQLite handles this fine with WAL mode enabled. |
| **10-50 users** | Consider PostgreSQL + pgvector, add Redis for background jobs (Celery) | SQLite starts showing limits with concurrent writes. |
| **100+ users** | Switch to managed vector DB (Pinecone), separate ingestion workers, API rate limiting | Need horizontal scaling, multi-tenant isolation. |

### Scaling Priorities

1. **First bottleneck: Embedding generation costs**
   - **What breaks:** At ~10k emails/docs, embedding costs start mattering ($0.02/M tokens = ~$5-10 for initial load)
   - **How to fix:** Batch embeddings, cache aggressively, only embed new content (incremental sync)

2. **Second bottleneck: Vector store query latency**
   - **What breaks:** ChromaDB local slows down past ~100k vectors, queries take >500ms
   - **How to fix:** Add HNSW indexing, or migrate to SQLite-vec (faster), or Pinecone (cloud-managed)

3. **Third bottleneck: SQLite write locks (concurrent ingestion)**
   - **What breaks:** Multiple background workers + user queries = lock contention
   - **How to fix:** Enable WAL mode (write-ahead logging), use connection pooling, or migrate to PostgreSQL

## Anti-Patterns

### Anti-Pattern 1: Always Retrieving Context (Naive RAG)

**What people do:** For every query, embed it, search the vector store, pass context to LLM—even when the query doesn't need external context (e.g., "What did we just talk about?").

**Why it's wrong:** Wastes tokens, increases latency, adds noise (irrelevant context), higher costs. Simple queries don't need retrieval.

**Do this instead:** Use agentic RAG with a planning step—let the agent decide if it needs to retrieve context or can answer from conversation memory. Use LangGraph to implement conditional retrieval.

### Anti-Pattern 2: Hardcoding OAuth Tokens or Storing in Plain Text

**What people do:** Save Google OAuth refresh tokens to a `.env` file or plain SQLite database, commit to git, or store unencrypted.

**Why it's wrong:** Massive security risk. Tokens grant full access to Gmail/Docs. If leaked, attacker can read all email.

**Do this instead:** Use OS keychain services (macOS Keychain, Windows Credential Locker) or encrypt tokens at rest in SQLite using a key derived from user password/machine ID. Never commit tokens. Use `.env` for API keys only, not user credentials.

### Anti-Pattern 3: Embedding Entire Documents as Single Chunks

**What people do:** Generate one embedding per email or document, regardless of length, assuming "one document = one chunk."

**Why it's wrong:** Long documents exceed embedding model context limits (8k tokens for text-embedding-3-small), lose semantic granularity (retrieval becomes all-or-nothing), and hurt retrieval accuracy.

**Do this instead:** Always chunk documents before embedding. Use recursive chunking with 512-token chunks and 10-20% overlap. This is benchmark-validated as the best default strategy.

### Anti-Pattern 4: Synchronous Ingestion on Startup

**What people do:** On agent startup, fetch all Gmail messages, process, embed, and store before accepting queries—blocking for minutes or hours.

**Why it's wrong:** Terrible UX (agent unusable during sync), wastes time re-processing unchanged data, scales poorly (more data = longer startup).

**Do this instead:** Use asynchronous background workers (Celery or simple scheduler) that continuously sync deltas. Agent is immediately available with existing data, new data arrives incrementally. Store `last_sync_timestamp` to fetch only new items.

### Anti-Pattern 5: Using Semantic Chunking Without Benchmarking

**What people do:** Assume "semantic chunking" (split on topic boundaries) is always better than fixed-size chunking, add complexity without measuring.

**Why it's wrong:** 2026 benchmarks show semantic chunking underperforms recursive fixed-size splitting (54% vs 69% accuracy), produces inconsistent chunk sizes (avg 43 tokens—too small), and adds processing overhead.

**Do this instead:** Start with recursive fixed-size chunking (512 tokens, 10-20% overlap). Only move to semantic/agentic chunking if you have evidence (benchmarks on your data) that fixed-size is failing. "Start simple, measure, then add complexity where proven necessary."

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| **Gmail API** | OAuth2 + REST API polling, use `list()` with `q` parameter for incremental sync | Rate limit: 250 quota units/user/second (1 list = 5 units). Use exponential backoff on 429 errors. |
| **Google Docs API** | OAuth2 + REST API, fetch document content via `documents.get()` | Parse structured content (headings, lists). Extract linked docs from meeting notes. |
| **Claude/GPT-4 API** | REST API via LangChain, streaming responses via SSE or async iteration | Use LangChain's ChatOpenAI or ChatAnthropic with `streaming=True`. Monitor token usage. |
| **OpenAI Embeddings** | REST API, batch requests (up to 2048 inputs), use `text-embedding-3-small` | Cost: $0.02/M tokens. Batch aggressively to reduce API calls. Cache embeddings. |
| **ChromaDB** | Python client library (local mode) or HTTP client (server mode) | Local mode: data in `./chroma_data/`. Server mode: run `chroma run --host localhost --port 8000`. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| **CLI ↔ Orchestrator** | Direct function calls (sync) | CLI blocks until response complete. Use rich for progress spinners. |
| **Web UI ↔ Orchestrator** | WebSocket (async, streaming) | FastAPI WebSocket endpoint, LangChain streaming callbacks push tokens. |
| **Orchestrator ↔ Vector Store** | Direct function calls (sync) | Retrieval must be fast (<200ms). Add caching for repeated queries. |
| **Ingestion ↔ Storage** | Direct writes (async batch preferred) | Batch inserts to SQLite (transaction per batch, not per item). Use connection pooling. |
| **Background Worker ↔ APIs** | REST API calls (async with retries) | Use `aiohttp` for concurrent requests. Exponential backoff on failures. |

## Build Order Recommendations

Based on component dependencies, build in this order to minimize rework:

### Phase 1: Foundation (Week 1)
1. **Storage layer:** SQLite schema, migrations, basic CRUD operations
2. **Auth:** OAuth2 flow for Google Workspace, token storage (encrypted)
3. **Gmail sync (basic):** Fetch messages via API, store raw in SQLite

**Milestone:** Can authenticate and fetch/store Gmail messages locally.

### Phase 2: RAG Pipeline (Week 2)
4. **Chunking:** Implement recursive text splitter (512 tokens, 20% overlap)
5. **Embeddings:** Integrate OpenAI embedding API, batch generation
6. **Vector store:** Set up ChromaDB (local mode), add/query interface

**Milestone:** Can chunk documents, generate embeddings, and perform semantic search.

### Phase 3: Agent & CLI (Week 3)
7. **LLM integration:** LangChain setup with Claude/GPT-4 API
8. **Agent orchestrator:** LangGraph workflow for query → retrieval → generation
9. **CLI interface:** Simple command-line query tool with rich formatting

**Milestone:** Can query via CLI and get RAG-enhanced responses.

### Phase 4: Background Sync (Week 4)
10. **Scheduler:** Background worker (Celery or simple cron-like scheduler)
11. **Incremental sync:** Track last sync timestamp, fetch only new items
12. **Google Docs integration:** Parse and ingest linked documents

**Milestone:** Agent continuously syncs new data without manual intervention.

### Phase 5: Web UI (Week 5+)
13. **FastAPI backend:** WebSocket endpoint for chat
14. **Streaming:** LangChain streaming callbacks to push tokens
15. **Frontend:** Simple HTML/JS or React chat interface

**Milestone:** Can interact via browser-based chat UI with streaming responses.

### Optional Enhancements (Post-MVP)
- Memory system refinements (entity extraction, long-term preferences)
- Query refinement (ask clarifying questions before retrieval)
- Multi-modal support (images from emails/docs)
- Team collaboration features (multi-user support)

**Rationale for ordering:**
- **Storage first:** Everything depends on persistent data
- **Auth early:** Can't fetch real data without it
- **RAG before agent:** Agent needs retrieval working to be useful
- **CLI before web UI:** Faster to build, validates core logic first
- **Background sync after manual sync:** Prove the pipeline works manually before automating
- **Web UI last:** Nice-to-have, doesn't block core functionality

## Sources

**AI Agent Architecture:**
- [AI Agent Architecture 2026 Complete Guide](https://aistartupedge.com/ai-agent-architecture-2026/)
- [The 2026 Guide to AI Agent Architecture Components](https://procreator.design/blog/guide-to-ai-agent-architecture-components/)
- [AI Agent Architecture: Key Components and How It Works in 2026](https://kanerika.com/blogs/ai-agent-architecture/)
- [Redis: AI Agent Architecture: Build Systems That Work in 2026](https://redis.io/blog/ai-agent-architecture/)
- [Exabeam: Agentic AI Architecture: Types, Components, and Best Practices](https://www.exabeam.com/explainers/agentic-ai/agentic-ai-architecture-types-components-best-practices/)

**RAG Architecture Patterns:**
- [Calmops: RAG Architecture: Retrieval-Augmented Generation Patterns](https://calmops.com/architecture/rag-architecture-retrieval-augmented-generation/)
- [Techment: 10 RAG Architectures in 2026: Enterprise Use Cases & Strategy](https://www.techment.com/blogs/rag-architectures-enterprise-use-cases-2026/)
- [Atlan: What Is RAG? How Retrieval-Augmented Generation Works in 2026](https://atlan.com/know/what-is-rag/)

**Python Data Ingestion & Agent Pipelines:**
- [Bauplan: Cloud-Native Data Engineers Using Python](https://www.bauplanlabs.com/post/data-engineer-agents)
- [Snowflake: From Zero to Agents: Building End-to-End Data Pipelines](https://www.snowflake.com/en/developers/guides/from-zero-to-agents/)
- [dbt: AI Data Pipelines: Critical Components and Best Practices](https://www.getdbt.com/blog/ai-data-pipelines)

**LangChain & LangGraph Best Practices:**
- [LangChain: Choosing the Right Multi-Agent Architecture](https://blog.langchain.com/choosing-the-right-multi-agent-architecture/)
- [LangChain: State of Agent Engineering](https://www.langchain.com/state-of-agent-engineering)
- [LangChain: Building LangGraph: Designing an Agent Runtime](https://blog.langchain.com/building-langgraph/)
- [Leanware: LangChain Agents: Complete Guide in 2026](https://www.leanware.co/insights/langchain-agents-complete-guide-in-2025)

**Vector Databases:**
- [4xxi: Vector Database Comparison 2026: ChromaDB vs. Qdrant vs. pgvector vs. Pinecone](https://4xxi.com/articles/vector-database-comparison/)
- [DataCamp: The 7 Best Vector Databases in 2026](https://www.datacamp.com/blog/the-top-5-vector-databases)
- [Turso: Using SQLite as your LLM Vector Database](https://turso.tech/blog/using-sqlite-as-your-llm-vector-database)

**Background Job Processing:**
- [Toptal: Orchestrating a Background Job Workflow in Celery for Python](https://www.toptal.com/python/orchestrating-celery-python-background-jobs)
- [Blog: Task Scheduling and Background Jobs in Python — The Ultimate Guide](https://blog.naveenpn.com/task-scheduling-and-background-jobs-in-python-the-ultimate-guide)

**Gmail API & Google Workspace Integration:**
- [Google Developers: Python Quickstart | Gmail API](https://developers.google.com/workspace/gmail/api/quickstart/python)
- [OutrightCRM: Gmail API: Unlock Seamless Automation with Python in 2026](https://www.outrightcrm.com/blog/gmail-api-automation-guide/)
- [Google ADK Python: Production Patterns: Gemini Agent + Gmail/Drive Integration](https://github.com/google/adk-python/discussions/4579)

**Chat UI & Streaming:**
- [Pydantic AI: Chat App with FastAPI](https://ai.pydantic.dev/examples/chat-app/)
- [Medium: Easily Build a Real-Time Streaming AI Chatbot with FastAPI and AWS Bedrock (Feb 2026)](https://medium.com/@duwalamit/easily-build-a-real-time-streaming-ai-chatbot-with-fastapi-and-aws-bedrock-87cef06e3fb4)
- [DevelopersVoice: FastAPI vs Django vs Flask in 2026](https://developersvoice.com/blog/python/fastapi_django_flask_architecture_guide/)

**Orchestration Patterns:**
- [Microsoft Azure: AI Agent Orchestration Patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns)
- [Kanerika: AI Agent Orchestration in 2026: What Enterprises Need to Know](https://kanerika.com/blogs/ai-agent-orchestration/)
- [Hatchworks: Orchestrating AI Agents in Production: The Patterns That Actually Work](https://hatchworks.com/blog/ai-agents/orchestrating-ai-agents/)

**Chunking & Embedding Strategies:**
- [Weaviate: Chunking Strategies to Improve LLM RAG Pipeline Performance](https://weaviate.io/blog/chunking-strategies-for-rag)
- [Prem AI: RAG Chunking Strategies: The 2026 Benchmark Guide](https://blog.premai.io/rag-chunking-strategies-the-2026-benchmark-guide/)
- [Abhishek Gautam: RAG in Production 2026: Chunking Strategies, Embedding Costs, and What Actually Works at Scale](https://www.abhs.in/blog/rag-in-production-chunking-retrieval-cost-developers-2026)
- [Firecrawl: Best Chunking Strategies for RAG (and LLMs) in 2026](https://www.firecrawl.dev/blog/best-chunking-strategies-rag)

**Security & OAuth2:**
- [WorkOS: Building Authentication in Python Web Applications: The Complete Guide for 2026](https://workos.com/blog/python-authentication-guide-2026)
- [Google Developers: OAuth2 Best Practices](https://developers.google.com/identity/protocols/oauth2/resources/best-practices)
- [Dev.to: API Authentication in 2026: JWT vs OAuth2 vs API Keys (With Python Examples)](https://dev.to/0012303/api-authentication-in-2026-jwt-vs-oauth2-vs-api-keys-with-python-examples-1iof)

**SQLite vs PostgreSQL for Vectors:**
- [LangChain: SQLiteVec Integration](https://docs.langchain.com/oss/python/integrations/vectorstores/sqlitevec)
- [Dev.to: Embedded Intelligence: How SQLite-vec Delivers Fast, Local Vector Search for AI](https://dev.to/aairom/embedded-intelligence-how-sqlite-vec-delivers-fast-local-vector-search-for-ai-3dpb)

---
*Architecture research for: Personal AI Knowledge Agent (Local Python Agent)*
*Researched: 2026-04-03*
*Overall confidence: HIGH (verified via Context7 equivalents, official documentation, and multiple 2026 sources)*
