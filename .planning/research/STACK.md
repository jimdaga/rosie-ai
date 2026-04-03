# Stack Research

**Domain:** Local AI Personal Knowledge Agent (Python)
**Researched:** 2026-04-03
**Confidence:** HIGH

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| **LangChain** | 1.2.14+ | AI agent orchestration framework | Industry standard for RAG pipelines and agent workflows. Modular design allows chaining LLMs with tools, memory, and APIs. 1.0+ provides stability guarantees. Better for dynamic workflows than LlamaIndex. |
| **ChromaDB** | 1.5.5+ | Local vector database for embeddings | Fastest path from prototype to working agent. 2025 Rust rewrite delivers 4x performance gains. Zero network latency (runs embedded). Built-in metadata filtering. Ideal for <10M vectors (perfect for small team data). |
| **Anthropic SDK** | 0.88.0+ | Claude API client | Official Python SDK for Claude integration. Supports async operations, streaming, structured outputs. MIT licensed. Actively maintained with skills-2025-10-02 beta for extended capabilities. |
| **Instructor** | 0.5.2+ | Structured data extraction from LLMs | Extracts validated Pydantic models from LLM responses. Automatic retries, streaming support. Works with Claude, GPT, Gemini. Lighter and faster than LangChain's built-in extraction. Critical for extracting team member activities from emails. |
| **google-auth** + **google-api-python-client** | Latest | Google Workspace API access | Official Google libraries for Gmail/Docs APIs. google-auth replaced deprecated oauth2client. Handles OAuth2 flow, token refresh, and API calls. Standard for Workspace integrations. |
| **APScheduler** | 3.x+ | Background task scheduling | Lightweight in-process scheduler for continuous email sync. Supports interval/cron triggers, persistent job storage. Simpler than Celery for single-machine deployments. No external dependencies (Redis/RabbitMQ). |
| **Chainlit** | Latest | Browser-based chat UI | Purpose-built for conversational AI. Native async/await support, conversation history, streaming. More focused than Streamlit for chat. LangChain integration out-of-box. Best UX for chatbot interfaces. |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **sentence-transformers** | 5.3.0+ | Local embeddings generation | For generating embeddings locally without API costs. Use `all-MiniLM-L6-v2` model (384-dim) for speed or `all-mpnet-base-v2` (768-dim) for quality. 15K+ pre-trained models available. |
| **langchain-community** | Latest | LangChain document loaders | Contains PyPDFLoader, UnstructuredPDFLoader for Google Docs parsing. Standard loaders for Gmail message processing. Use when ingesting documents. |
| **pydantic** | 2.x | Data validation and schemas | Define structured schemas for extracted data (team members, tasks, projects). Works with Instructor for LLM extraction. Type-safe validation prevents bad data. |
| **tiktoken** | Latest | Token counting for LLMs | Count tokens before sending to Claude/GPT. Prevents exceeding context limits. Essential for chunking strategy (512-token chunks recommended). |
| **python-dotenv** | Latest | Environment variable management | Manage API keys (Claude, Google OAuth credentials). Keep secrets out of code. Standard for Python config management. |
| **rich** | Latest | CLI output formatting | Beautiful terminal output for CLI query interface. Progress bars for ingestion, formatted tables for results. Better UX than print statements. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| **uv** or **poetry** | Dependency management | uv is faster, poetry more mature. Both better than pip for reproducible environments. Lock file prevents version drift. |
| **pytest** | Testing framework | Standard Python testing. Write tests for document parsing, LLM extraction validation, query accuracy. |
| **black** + **ruff** | Code formatting + linting | black for consistent style, ruff for fast linting (replaces flake8, isort). Catches bugs early. |
| **mypy** | Type checking | Catch type errors before runtime. Pydantic models work well with mypy. Optional but recommended for learning project. |

## Installation

```bash
# Core agent framework
pip install langchain==1.2.14 langchain-community chromadb==1.5.5

# LLM clients
pip install anthropic==0.88.0 instructor==0.5.2

# Google Workspace APIs
pip install google-auth google-auth-oauthlib google-auth-httplib2 google-api-python-client

# Embeddings & document processing
pip install sentence-transformers==5.3.0 tiktoken

# Background scheduling
pip install apscheduler

# Chat UI
pip install chainlit

# Supporting libraries
pip install pydantic==2.x python-dotenv rich

# Dev dependencies
pip install pytest black ruff mypy
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| **ChromaDB** | FAISS | FAISS if you need GPU acceleration or extreme speed (sub-millisecond queries). No persistence layer, requires external storage. Research/benchmarking only. |
| **ChromaDB** | Qdrant | Qdrant for production scale (>10M vectors), real-time updates, complex metadata filtering. More infrastructure overhead. Migrate when outgrowing ChromaDB. |
| **LangChain** | LlamaIndex | LlamaIndex if building purely document-heavy RAG with minimal agent logic. LangChain better for dynamic workflows, tool use, multi-step reasoning. |
| **APScheduler** | Celery + Redis | Celery if you need distributed workers, multiple machines, or >100 concurrent jobs. Overkill for single-laptop agent. |
| **Chainlit** | Streamlit | Streamlit for dashboard-heavy apps with data viz. Chainlit for pure chat. Streamlit works but less optimized for conversation UX. |
| **Chainlit** | Gradio | Gradio for fastest demo (5 minutes). Chainlit for production chat with conversation history, streaming, better async support. |
| **Anthropic SDK** | OpenAI SDK | OpenAI if using GPT-4o instead of Claude. Both work with Instructor. Claude often better for nuanced reasoning. |
| **sentence-transformers** | OpenAI embeddings API | OpenAI embeddings (text-embedding-3-small) for better quality at API cost. sentence-transformers for free local embeddings. Cost adds up with continuous ingestion. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| **oauth2client** | Deprecated since 2017 | **google-auth** + **google-auth-oauthlib** (official replacements) |
| **LangChain < 1.0** | Breaking changes pre-1.0, unstable APIs | **LangChain 1.2.14+** (stable release guarantees) |
| **Fixed-size chunking only** | 80% of RAG failures trace to poor chunking. Fixed-size misses semantic boundaries | **Recursive chunking** (RecursiveCharacterTextSplitter) as baseline, experiment with semantic chunking |
| **Pinecone/Weaviate** | Cloud-hosted vector DBs, unnecessary network latency + cost for local agent | **ChromaDB** (local, embedded, zero latency) |
| **Celery for this project** | Requires Redis/RabbitMQ, worker processes, complex setup. Single laptop doesn't need distributed task queue | **APScheduler** (in-process, simpler) |
| **CrewAI/AutoGen** | Multi-agent frameworks. This project needs single agent with tools, not agent collaboration | **LangChain** (simpler, proven) |

## Stack Patterns by Variant

**If prioritizing cost reduction:**
- Use sentence-transformers (`all-MiniLM-L6-v2`) for embeddings instead of OpenAI API
- Use local models via Ollama instead of Claude (quality tradeoff)
- Because API costs accumulate with continuous ingestion + querying

**If team grows beyond 8 people:**
- Migrate ChromaDB → Qdrant (better scale >10M vectors)
- Add Celery + Redis for distributed background sync
- Because larger teams = more data volume = need production infrastructure

**If adding Slack/Jira integrations later:**
- Keep LangChain (has pre-built loaders for Slack, Jira)
- Consider LangGraph for complex multi-step workflows
- Because tool integrations benefit from LangChain's ecosystem

**If queries need exact keyword matching:**
- Add BM25 hybrid retrieval (combine with vector search)
- Use `langchain.retrievers.BM25Retriever`
- Because pure vector search misses exact-match queries ("show emails about Q3 budget")

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| langchain 1.2.14 | langchain-community latest, langchain-core 1.2.24 | LangChain 1.x guarantees no breaking changes until 2.0 |
| anthropic 0.88.0 | instructor 0.5.2+ | Instructor wraps Anthropic SDK, ensure instructor supports current SDK version |
| chromadb 1.5.5 | sentence-transformers 5.3.0 | ChromaDB works with any embedding dimension, verify model output dims match DB config |
| pydantic 2.x | instructor 0.5.2+, langchain 1.2.14 | Pydantic 2.x is required for instructor, LangChain 1.x supports both v1/v2 |
| Python 3.9+ | All packages | Anthropic SDK requires 3.9+, sentence-transformers best on 3.10+ |

## Architecture Notes

### Chunking Strategy (Critical for RAG Quality)
- **Recommended**: 512 tokens per chunk, 20-30% overlap (100-150 tokens)
- **Why**: Factoid queries ("What is Bob working on?") work well at 512 tokens. Analytical queries need 512-1024 tokens
- **Implementation**: Use `RecursiveCharacterTextSplitter` from langchain-community as baseline. Experiment with semantic chunking if accuracy <70%
- **Caution**: Fixed-size chunking outperformed semantic chunking in NAACL 2025 study. Start simple

### Embeddings Model Selection
- **For prototyping**: `all-MiniLM-L6-v2` (384-dim, fast, 120MB model)
- **For production**: `all-mpnet-base-v2` (768-dim, better quality, 400MB model)
- **Critical**: Cannot change embedding model without re-embedding entire corpus. Choose carefully before ingesting data

### Structured Extraction Pattern
- Use Instructor + Pydantic to extract: person name, current task/project, status, mentioned documents
- Define schemas in `models/entities.py` (TeamMember, Task, Project, Document)
- LLM extracts structured data → validate with Pydantic → store in ChromaDB metadata
- Enables filtering: "What is Bob working on?" → filter by person_name='Bob'

### Continuous Sync Strategy
- APScheduler interval trigger every 5-10 minutes (Gmail API allows 250 quota units/user/second)
- Incremental sync: track last processed message ID, query `after:<message_id>`
- Rate limiting: Gmail API has quotas, use exponential backoff on 429 errors
- Store sync state in SQLite (message_id, processed_at timestamp)

## Sources

**Agent Frameworks:**
- [LangChain vs LlamaIndex comparison (ZenML, 2025)](https://www.zenml.io/blog/llamaindex-vs-langchain) — Framework selection rationale
- [Top AI Agent Frameworks 2025 (GetMaxim)](https://www.getmaxim.ai/articles/top-5-ai-agent-frameworks-in-2025-a-practical-guide-for-ai-builders/) — Ecosystem landscape
- [LangChain 1.2.14 release notes](https://github.com/langchain-ai/langchain/releases) — Version verification

**Vector Databases:**
- [Vector Database Comparison 2025 (LiquidMetal AI)](https://liquidmetal.ai/casesAndBlogs/vector-comparison/) — ChromaDB vs alternatives
- [ChromaDB 1.5.5 release (GitHub)](https://github.com/chroma-core/chroma/releases) — Version verification
- [Best Vector Databases 2025 (Firecrawl)](https://www.firecrawl.dev/blog/best-vector-databases) — Production considerations

**Google Workspace APIs:**
- [Gmail API Python Quickstart (Google)](https://developers.google.com/workspace/gmail/api/quickstart/python) — Official implementation guide
- [OAuth2 for Python (Google)](https://googleapis.github.io/google-api-python-client/docs/oauth.html) — Authentication patterns

**Chat UI Frameworks:**
- [Streamlit vs Gradio vs Chainlit (Markaicode, 2025)](https://markaicode.com/streamlit-vs-gradio-vs-chainlit-llm-ui-framework/) — UI framework comparison
- [Building Chat Apps with Chainlit (Medium, 2026)](https://medium.com/@atnoforgenai/streamlit-vs-gradio-vs-chainlit-building-quick-uis-for-your-ai-applications-138e3baa5317) — Chainlit advantages

**Document Processing:**
- [LangChain Document Loaders](https://reference.langchain.com/python/langchain-community/document_loaders) — Official loader documentation
- [PyPDF + LangChain Guide (KDnuggets)](https://www.kdnuggets.com/building-a-custom-pdf-parser-with-pypdf-and-langchain) — PDF parsing patterns

**Background Processing:**
- [APScheduler vs Celery (Calmops)](https://calmops.com/programming/python/task-scheduling-apscheduler-celery/) — Scheduler comparison
- [Task Scheduling Guide (2025)](https://blog.naveenpn.com/task-scheduling-and-background-jobs-in-python-the-ultimate-guide) — Best practices

**Embeddings:**
- [sentence-transformers 5.3.0 (PyPI)](https://pypi.org/project/sentence-transformers/) — Version verification
- [Top Embedding Models 2025 (Artsmart)](https://artsmart.ai/blog/top-embedding-models-in-2025/) — Model selection guide

**Claude API:**
- [Anthropic Python SDK 0.88.0 (GitHub)](https://github.com/anthropics/anthropic-sdk-python) — Official SDK
- [Claude API Docs](https://platform.claude.com/docs/en/api/sdks/python) — Integration guide

**Structured Extraction:**
- [Instructor Library](https://python.useinstructor.com/) — Official documentation
- [Structured Outputs with Pydantic (Agenta AI)](https://agenta.ai/blog/the-guide-to-structured-outputs-and-function-calling-with-llms) — Implementation patterns

**RAG Architecture:**
- [RAG Chunking Strategies 2026 (Prem AI)](https://blog.premai.io/rag-chunking-strategies-the-2026-benchmark-guide/) — Chunking best practices
- [Best Chunking Strategies 2025 (Firecrawl)](https://www.firecrawl.dev/blog/best-chunking-strategies-rag) — Performance benchmarks
- [Production RAG Guide 2026 (Prem AI)](https://blog.premai.io/building-production-rag-architecture-chunking-evaluation-monitoring-2026-guide/) — Architecture patterns

**Knowledge Graphs (Optional Enhancement):**
- [Neo4j + LangChain Knowledge Graphs](https://neo4j.com/labs/genai-ecosystem/langchain/) — If adding graph retrieval
- [Knowledge Graph Extraction (LangChain Blog)](https://blog.langchain.com/constructing-knowledge-graphs-from-text-using-openai-functions/) — Team relationship mapping

---
*Stack research for: Local AI Personal Knowledge Agent (Python)*
*Researched: 2026-04-03*
*Confidence: HIGH — All versions verified from official sources (PyPI, GitHub releases, official docs). Recommendations based on 2025-2026 ecosystem analysis.*
