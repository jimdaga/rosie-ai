# Phase 3: Query Interfaces - Research

**Researched:** 2026-04-03
**Domain:** Natural language query interfaces (CLI REPL, Streamlit web UI) with Claude API streaming and RAG retrieval
**Confidence:** HIGH

## Summary

Phase 3 implements two query interfaces — a CLI chat REPL and a Streamlit web chat UI — both sharing the same backend query engine that combines ChromaDB retrieval with Claude API reasoning. The user has locked all major architectural decisions (Claude API only, Rich for CLI, Streamlit for web, shared backend module), so this research focuses on implementation patterns, pitfalls, and validation architecture.

**Primary recommendation:** Use the Anthropic Python SDK's `client.messages.stream()` context manager for streaming, Rich's `Console.print()` for terminal output, and Streamlit's `st.chat_message` + `st.write_stream` for web UI. Store conversation history in memory (Python list for CLI, `st.session_state` for Streamlit), always re-retrieve from ChromaDB on each turn, and use Claude's Citations API for source attribution.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **Answer generation:** Use Claude API for reasoning over retrieved chunks (QUER-03) — Claude API only, no OpenAI
- **Retrieval:** Top 5 chunks from ChromaDB for each query
- **Citations:** Inline numbered references [1][2] with source list at bottom (Perplexity-style)
- **Streaming:** Token-by-token streaming in both CLI and web UI using Claude streaming API
- **No-answer handling:** "I don't have information about that. Try syncing recent emails or asking about [related topics I do know about]." — honest with suggestions
- **CLI UX:** Interactive-only `local-agent chat` REPL (no one-shot `ask` command)
- **CLI framework:** argparse subcommand (alongside auth, sync, index)
- **CLI library:** Rich for terminal output (colored text, bold headers, formatted citations, streaming)
- **CLI prompt:** Minimal `rosie> ` prompt, no welcome message, exit via Ctrl+C or 'exit'/'quit'
- **Web framework:** Streamlit with built-in chat components (`st.chat_message`, `st.chat_input`, `st.write_stream`)
- **Web layout:** Chat + sidebar (main area for conversation, sidebar shows knowledge base stats and possibly "Sync now" button)
- **Web architecture:** Streamlit imports query engine module directly — no separate HTTP API server
- **Shared backend:** Both CLI and Streamlit use the same query engine module (INTF-03 requirement)
- **Conversation context:** Session-based memory (in-memory, resets when session closes)
- **History length:** Last 5 Q&A turns in Claude prompt for follow-up context
- **Re-retrieval:** Every question triggers new ChromaDB retrieval, always fresh data grounding

### Claude's Discretion
- Exact Claude prompt/system prompt design for RAG reasoning
- Rich formatting details (colors, spacing)
- Streamlit page title and favicon
- Error handling for Claude API failures
- Exact sidebar stats layout

### Deferred Ideas (OUT OF SCOPE)
- None

</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| QUER-01 | User can ask natural language questions about ingested data | Claude API streaming + ChromaDB retrieval provides answer generation |
| QUER-03 | Agent uses Claude API for reasoning over retrieved content | Anthropic Python SDK 0.89.0 with streaming support |
| QUER-05 | User can ask team-oriented questions like "What is Bob working on?" | ChromaDB metadata filtering + Claude reasoning over email/doc metadata |
| INTF-01 | User can query the agent via CLI in the terminal | Rich library 14.3.3 for formatted CLI output |
| INTF-02 | User can query the agent via browser-based chat UI | Streamlit 1.56.0 with built-in chat components |
| INTF-03 | Both interfaces share the same backend/knowledge base | Shared query engine module pattern + ChromaDB persistence |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| anthropic | 0.89.0 | Claude API client with streaming support | Official Anthropic SDK, built-in streaming, error handling, async support |
| rich | 14.3.3 | Terminal formatting and styling | Industry standard for modern CLI apps, Live display for streaming, minimal overhead |
| streamlit | 1.56.0 | Web chat UI framework | Built-in chat components (st.chat_message, st.chat_input, st.write_stream), no build step, Python-only |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| python-dotenv | (existing) | Environment variable management | Load ANTHROPIC_API_KEY from .env file |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Streamlit | Gradio | Gradio has simpler chat API but Streamlit has better customization, state management, and production deployment options |
| Streamlit | FastAPI + React | More flexible but requires JavaScript build step and separate frontend/backend — user specifically rejected this |
| Rich | colorama | Rich provides higher-level abstractions (Console, Live, Markdown) vs colorama's low-level ANSI codes |

**Installation:**
```bash
# Add to pyproject.toml dependencies:
uv add anthropic rich streamlit
```

**Version verification:**
```bash
python3 -m pip index versions anthropic  # 0.89.0 published 2026
python3 -m pip index versions rich       # 14.3.3 published 2026-02-19
python3 -m pip index versions streamlit  # 1.56.0 published 2026
```

## Architecture Patterns

### Recommended Project Structure
```
src/local_agent/
├── query/
│   ├── __init__.py
│   ├── engine.py          # QueryEngine: RAG retrieval + Claude reasoning
│   ├── prompts.py         # System prompt templates for RAG
│   └── formatter.py       # Citation formatting (Perplexity-style)
├── cli.py                 # Add chat subcommand
└── app.py                 # Streamlit web app (new top-level file)
```

### Pattern 1: Query Engine (Shared Backend)
**What:** Single module that both CLI and Streamlit import for consistent RAG behavior
**When to use:** ALWAYS (INTF-03 requirement)
**Example:**
```python
# Source: Phase 3 research + Anthropic docs
# src/local_agent/query/engine.py
import anthropic
from local_agent.embeddings.vectorstore import VectorStore

class QueryEngine:
    def __init__(self, vector_store: VectorStore, anthropic_api_key: str):
        self.vector_store = vector_store
        self.client = anthropic.Anthropic(api_key=anthropic_api_key)
        self.conversation_history = []  # Last 5 Q&A turns
    
    def query(self, user_question: str, stream: bool = True):
        """
        Query the knowledge base and stream Claude's response.
        
        Args:
            user_question: Natural language question
            stream: Whether to stream response (True for CLI/web, False for tests)
        
        Yields:
            Text chunks if stream=True, else returns complete message
        """
        # 1. Retrieve from ChromaDB
        results = self.vector_store.query(user_question, n_results=5)
        
        # 2. Build context from chunks
        context = self._format_context(results)
        
        # 3. Build messages with history
        messages = self._build_messages(user_question, context)
        
        # 4. Stream from Claude
        if stream:
            with self.client.messages.stream(
                model="claude-opus-4-6",  # or from config
                max_tokens=4096,
                messages=messages,
                system=SYSTEM_PROMPT,  # from prompts.py
            ) as stream:
                response_text = ""
                for text in stream.text_stream:
                    response_text += text
                    yield text
                
                # Store in history after completion
                self._add_to_history(user_question, response_text)
        else:
            message = self.client.messages.create(
                model="claude-opus-4-6",
                max_tokens=4096,
                messages=messages,
                system=SYSTEM_PROMPT,
            )
            response_text = message.content[0].text
            self._add_to_history(user_question, response_text)
            return response_text
    
    def _format_context(self, results: dict) -> str:
        """Format retrieved chunks with metadata for Claude."""
        chunks = []
        for i, (doc, meta, dist) in enumerate(zip(
            results['documents'], 
            results['metadatas'], 
            results['distances']
        ), 1):
            source_type = meta.get('source_type', 'unknown')
            if source_type == 'email':
                source = f"Email: {meta.get('subject')} ({meta.get('date')})"
            elif source_type == 'gdoc':
                source = f"Doc: {meta.get('title')}"
            else:
                source = "Unknown source"
            
            chunks.append(f"[{i}] {source}\n{doc}\n")
        
        return "\n".join(chunks)
    
    def _build_messages(self, question: str, context: str) -> list:
        """Build message list with conversation history."""
        messages = []
        
        # Add last 5 turns from history
        for hist_q, hist_a in self.conversation_history[-5:]:
            messages.append({"role": "user", "content": hist_q})
            messages.append({"role": "assistant", "content": hist_a})
        
        # Add current question with context
        messages.append({
            "role": "user", 
            "content": f"Context:\n{context}\n\nQuestion: {question}"
        })
        
        return messages
    
    def _add_to_history(self, question: str, answer: str):
        """Add Q&A to conversation history."""
        self.conversation_history.append((question, answer))
```

### Pattern 2: CLI REPL with Rich Streaming
**What:** Interactive read-eval-print loop with Rich Console for formatted output
**When to use:** CLI interface (INTF-01)
**Example:**
```python
# Source: Rich docs + testing argparse apps pattern
# src/local_agent/cli.py (add chat subcommand)
from rich.console import Console
from local_agent.query.engine import QueryEngine

def cmd_chat(args):
    """Start interactive chat REPL."""
    data_dir, secrets_path = get_config()
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        print("Error: ANTHROPIC_API_KEY not set")
        return
    
    chroma_path = str(data_dir / 'chroma_db')
    vector_store = VectorStore(persist_path=chroma_path)
    engine = QueryEngine(vector_store, api_key)
    console = Console()
    
    # Minimal prompt, no welcome message
    while True:
        try:
            question = input("rosie> ")
            if question.lower() in ['exit', 'quit']:
                break
            if not question.strip():
                continue
            
            # Stream response with Rich formatting
            console.print("\n[bold cyan]Rosie:[/bold cyan]")
            for chunk in engine.query(question, stream=True):
                console.print(chunk, end="")
            console.print("\n")  # newline after response
            
        except KeyboardInterrupt:
            console.print("\n[dim]Exiting...[/dim]")
            break
        except anthropic.APIError as e:
            console.print(f"[red]API Error: {e}[/red]")

# In main() argparse setup:
chat_parser = subparsers.add_parser('chat', help='Start interactive chat REPL')
chat_parser.set_defaults(func=cmd_chat)
```

### Pattern 3: Streamlit Chat UI with Session State
**What:** Streamlit app with chat components and session state for conversation history
**When to use:** Web interface (INTF-02)
**Example:**
```python
# Source: Streamlit chat docs
# src/local_agent/app.py (new file)
import streamlit as st
import os
from pathlib import Path
from local_agent.query.engine import QueryEngine
from local_agent.embeddings.vectorstore import VectorStore

st.set_page_config(page_title="Rosie - Local Agent", page_icon="🤖")

# Initialize session state for chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Initialize query engine (cached)
@st.cache_resource
def get_query_engine():
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        st.error("ANTHROPIC_API_KEY not set")
        st.stop()
    
    chroma_path = str(data_dir / 'chroma_db')
    vector_store = VectorStore(persist_path=chroma_path)
    return QueryEngine(vector_store, api_key)

engine = get_query_engine()

# Sidebar: knowledge base stats
with st.sidebar:
    st.header("Knowledge Base")
    vector_count = engine.vector_store.count()
    st.metric("Vectors", vector_count)
    # Could add: last sync time, email count, doc count

# Chat interface
st.title("🤖 Rosie")

# Display chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Chat input
if prompt := st.chat_input("Ask about your team's work..."):
    # Add user message to history and display
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Generate and stream assistant response
    with st.chat_message("assistant"):
        response_text = st.write_stream(engine.query(prompt, stream=True))
        st.session_state.messages.append({"role": "assistant", "content": response_text})
```

### Pattern 4: RAG System Prompt for Citations
**What:** System prompt that instructs Claude to cite sources from retrieved context
**When to use:** Every query to Claude in RAG mode
**Example:**
```python
# Source: Anthropic RAG best practices + Citations API docs
# src/local_agent/query/prompts.py
SYSTEM_PROMPT = """You are Rosie, a helpful assistant that answers questions about a team's work based on their emails and documents.

Your role:
- Answer questions using ONLY the information provided in the Context section
- Cite sources using numbered references [1][2] inline when you use information from a specific chunk
- If the context doesn't contain relevant information, say "I don't have information about that. Try syncing recent emails or asking about [suggest related topics]."
- Be concise but complete — users want quick answers with evidence
- For questions about people ("What is Bob working on?"), focus on recent activity and specific projects

Citation format:
- Use [1], [2], etc. inline to reference context chunks
- Include a "Sources:" section at the end listing each cited source
- Sources format: [1] Email: <subject> (<date>) OR [1] Doc: <title>

Rules:
- NEVER make up information not in the context
- NEVER cite sources not provided in the context
- If unsure, say so — accuracy over completeness
- Maintain conversation context from previous turns for follow-up questions
"""
```

### Anti-Patterns to Avoid
- **Hardcoding API keys in source code:** Always use environment variables (ANTHROPIC_API_KEY)
- **Not handling API errors:** Wrap Claude API calls in try/except for AuthenticationError, RateLimitError, APIError
- **Streamlit session state overwrites:** Check `if "messages" not in st.session_state` before initializing to avoid clearing history on rerun
- **Blocking CLI with long operations:** Use Rich's Live display for progress feedback if operations take > 2 seconds
- **Ignoring Ctrl+C in CLI REPL:** Always wrap input loop in try/except KeyboardInterrupt

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Streaming token-by-token from Claude | Manual SSE parsing, connection management | `client.messages.stream()` context manager | SDK handles reconnection, event parsing, accumulation, error recovery automatically |
| Terminal text formatting/colors | Raw ANSI escape codes | Rich Console.print() | Rich handles terminal capability detection, width calculations, markup parsing, color fallbacks |
| Chat UI components | Custom HTML/CSS/JavaScript | Streamlit st.chat_message, st.chat_input | Streamlit provides responsive chat layout, message bubbles, input widget, streaming support out of the box |
| Conversation history management | Custom message queue, pruning logic | Python list (CLI) / st.session_state (Streamlit) | Built-in data structures sufficient for in-memory session history, no need for complex state management |
| Citation extraction from Claude | Regex parsing of response text | Claude Citations API (if needed) | Citations API provides structured citation data, but user's Perplexity-style format may not require it |

**Key insight:** Claude API streaming, Rich terminal output, and Streamlit chat components are all battle-tested libraries that handle edge cases (network failures, terminal variations, browser compatibility) better than custom implementations. Focus implementation effort on RAG prompt engineering and citation formatting, not infrastructure.

## Common Pitfalls

### Pitfall 1: Anthropic API Key Not Set or Conflicting
**What goes wrong:** `anthropic.AuthenticationError: Error code: 401 - {'error': {'type': 'authentication_error', 'message': 'invalid x-api-key'}}`
**Why it happens:** ANTHROPIC_API_KEY environment variable not set, expired, or user is Claude Code subscriber with conflicting env var
**How to avoid:** 
- Check for API key presence before initializing client: `if not os.getenv('ANTHROPIC_API_KEY'): raise ValueError(...)`
- Add to .env file template: `ANTHROPIC_API_KEY=sk-ant-...`
- Document in README that users need Claude API key (separate from Claude Code subscription)
**Warning signs:** Tests fail with 401, CLI/web UI shows authentication error on first query

### Pitfall 2: Streamlit Session State Overwriting Chat History
**What goes wrong:** Chat history disappears on every interaction or shows duplicate messages
**Why it happens:** Streamlit reruns entire script on every interaction; initializing `st.session_state.messages = []` unconditionally clears history
**How to avoid:** Always check before initializing: `if "messages" not in st.session_state: st.session_state.messages = []`
**Warning signs:** Chat history resets after each message, or messages appear multiple times

### Pitfall 3: Claude Streaming Context Manager Not Closed Properly
**What goes wrong:** `ResourceWarning: unclosed <socket.socket>` warnings, connection leaks
**Why it happens:** Not using `with` statement for `client.messages.stream()` or exception interrupts stream before close
**How to avoid:** Always use context manager pattern: `with client.messages.stream(...) as stream:` and ensure exceptions are caught outside the context
**Warning signs:** ResourceWarning in logs, degraded performance after multiple queries

### Pitfall 4: Rich Console.print() with `end=""` Doesn't Flush
**What goes wrong:** Streaming text appears in chunks instead of smooth token-by-token flow
**Why it happens:** Terminal output is buffered; need explicit flush for real-time display
**How to avoid:** Use `console.print(chunk, end="")` WITHOUT manual flush — Rich handles this. For builtin `print()`, use `flush=True`
**Warning signs:** CLI shows jerky/chunky streaming instead of smooth typewriter effect

### Pitfall 5: ChromaDB Query Returns Empty Results But No Error
**What goes wrong:** Engine retrieves 0 chunks, Claude has no context, answers "I don't know" even for indexed content
**Why it happens:** ChromaDB collection empty (no indexing run) or query embedding mismatch
**How to avoid:** 
- Check vector count before first query: `if engine.vector_store.count() == 0: print("No indexed data. Run 'local-agent index' first.")`
- Add defensive check in query engine: if no results, return helpful error instead of passing empty context to Claude
**Warning signs:** Every query returns "I don't have information about that" even after successful indexing

### Pitfall 6: Conversation History Growing Unbounded
**What goes wrong:** Memory usage grows indefinitely in long sessions, Claude context window overflow
**Why it happens:** Appending to history without pruning old turns
**How to avoid:** 
- In QueryEngine: only send last 5 turns to Claude: `self.conversation_history[-5:]`
- Consider pruning storage: `if len(self.conversation_history) > 50: self.conversation_history = self.conversation_history[-50:]`
**Warning signs:** Memory usage creeps up during long chat sessions, Claude API errors about context length

### Pitfall 7: Testing CLI Without Mocking input()
**What goes wrong:** Tests hang waiting for user input, can't automate CLI testing
**Why it happens:** `input()` blocks on stdin; pytest can't inject test input directly
**How to avoid:** 
- Refactor cmd_chat to accept input_fn parameter: `def cmd_chat(args, input_fn=input):`
- In tests: `cmd_chat(args, input_fn=lambda prompt: test_inputs.pop(0))`
- Or use pytest's `monkeypatch.setattr('builtins.input', lambda _: 'test question')`
**Warning signs:** Tests timeout, can't run automated CLI tests

## Code Examples

Verified patterns from official sources:

### Claude Streaming with Error Handling
```python
# Source: https://platform.claude.com/docs/en/api/messages-streaming
import anthropic

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

try:
    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=4096,
        messages=[{"role": "user", "content": "Hello"}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
except anthropic.AuthenticationError:
    print("Error: Invalid ANTHROPIC_API_KEY")
except anthropic.RateLimitError:
    print("Error: Rate limit exceeded, retry later")
except anthropic.APIError as e:
    print(f"API Error: {e.status_code} - {e.message}")
```

### Rich Console Streaming Output
```python
# Source: https://rich.readthedocs.io/en/stable/console.html
from rich.console import Console

console = Console()

# Streaming text (use print, not out, for markup support)
for chunk in streaming_generator():
    console.print(chunk, end="")

# Styled output
console.print("[bold cyan]Rosie:[/bold cyan] Here's what I found...")

# Markdown rendering
console.print(Markdown("## Sources\n1. Email: Team Sync"))
```

### Streamlit Chat with Streaming
```python
# Source: https://docs.streamlit.io/develop/api-reference/chat
import streamlit as st

# Initialize chat history in session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display existing messages
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# New message input
if prompt := st.chat_input("Your question..."):
    # Add user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    
    # Stream assistant response
    with st.chat_message("assistant"):
        response = st.write_stream(query_engine.stream_response(prompt))
        st.session_state.messages.append({"role": "assistant", "content": response})
```

### Argparse Testing Pattern
```python
# Source: https://pytest-with-eric.com/pytest-advanced/pytest-argparse-typer/
# tests/test_cli_chat.py
import pytest
from unittest.mock import patch, MagicMock
from local_agent.cli import cmd_chat

def test_chat_command_basic_interaction(monkeypatch):
    """Test chat command with mocked input/output."""
    inputs = ["What is Bob working on?", "exit"]
    input_iter = iter(inputs)
    
    # Mock input() to return test questions
    monkeypatch.setattr('builtins.input', lambda _: next(input_iter))
    
    # Mock QueryEngine
    mock_engine = MagicMock()
    mock_engine.query.return_value = iter(["Bob is working on the Q2 roadmap."])
    
    # Mock environment and config
    monkeypatch.setenv('ANTHROPIC_API_KEY', 'sk-ant-test')
    
    # Patch dependencies
    with patch('local_agent.cli.QueryEngine', return_value=mock_engine):
        with patch('local_agent.cli.VectorStore'):
            args = MagicMock()
            cmd_chat(args)
    
    # Verify query was called with correct question
    mock_engine.query.assert_called_with("What is Bob working on?", stream=True)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual SSE parsing for streaming | SDK `client.messages.stream()` context manager | Anthropic SDK 0.25.0+ (2024) | Simplified error handling, automatic reconnection, cleaner code |
| Custom chat UI with Flask/React | Streamlit built-in chat components | Streamlit 1.23.0 (2023) | No frontend build step, faster iteration, Python-only stack |
| Gradio for chat UI | Streamlit for production apps | 2024-2025 | Streamlit has better state management, customization, deployment options; Gradio best for quick demos |
| Citations via regex parsing | Claude Citations API | Anthropic API 2025-01 | Structured citation data, token cost savings for cited_text |

**Deprecated/outdated:**
- **anthropic.Client()**: Use `anthropic.Anthropic()` (breaking change in 0.5.0+)
- **Rich Console.out()**: Prefer `Console.print()` for most use cases (out() is low-level, skips markup/word-wrap)
- **Streamlit st.experimental_rerun()**: Renamed to `st.rerun()` in 1.27.0

## Open Questions

1. **Claude model selection (claude-opus-4-6 vs claude-sonnet-4-5)**
   - What we know: Opus 4.6 is highest quality, Sonnet 4.5 is faster/cheaper
   - What's unclear: Does RAG Q&A quality justify Opus cost for 3-8 person team use case?
   - Recommendation: Start with Opus for accuracy (user has Claude API budget), make configurable for cost optimization later

2. **Citation format: Inline [1][2] vs Claude Citations API**
   - What we know: User wants Perplexity-style inline citations; Claude Citations API provides structured data but may be overkill
   - What's unclear: Does manual citation formatting (parsing metadata, numbering) work reliably with system prompt instructions?
   - Recommendation: Start with system prompt instructions for inline citations, switch to Citations API if quality issues arise

3. **Streamlit deployment strategy**
   - What we know: Streamlit runs locally for Phase 3, production deployment is Phase 4
   - What's unclear: Will user deploy to Streamlit Cloud (free tier) or self-host?
   - Recommendation: Ensure app works standalone with `streamlit run src/local_agent/app.py`, defer deployment decision to Phase 4

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | pyproject.toml (existing `[tool.pytest.ini_options]`) |
| Quick run command | `pytest tests/test_query_engine.py -x` |
| Full suite command | `pytest --cov=local_agent` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| QUER-01 | User can ask natural language questions | integration | `pytest tests/test_query_engine.py::test_query_with_retrieval -x` | ❌ Wave 0 |
| QUER-03 | Agent uses Claude API for reasoning | unit | `pytest tests/test_query_engine.py::test_claude_api_integration -x` | ❌ Wave 0 |
| QUER-05 | Team-oriented questions work | integration | `pytest tests/test_query_engine.py::test_team_question -x` | ❌ Wave 0 |
| INTF-01 | CLI query interface works | integration | `pytest tests/test_cli_chat.py::test_chat_repl -x` | ❌ Wave 0 |
| INTF-02 | Web UI query interface works | manual-only | Manual: `streamlit run src/local_agent/app.py` + browser test | N/A (UI) |
| INTF-03 | Both interfaces share backend | unit | `pytest tests/test_query_engine.py::test_shared_backend -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_query_engine.py -x` (fast unit tests only)
- **Per wave merge:** `pytest tests/test_query_engine.py tests/test_cli_chat.py`
- **Phase gate:** Full suite green + manual Streamlit UI test before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/test_query_engine.py` — covers QUER-01, QUER-03, QUER-05, INTF-03
  - test_query_with_retrieval: Verify engine retrieves from ChromaDB and calls Claude API
  - test_claude_api_integration: Mock Anthropic client, verify streaming works
  - test_team_question: Verify metadata-based filtering for "What is Bob working on?" type queries
  - test_shared_backend: Import engine from both CLI and Streamlit contexts, verify same instance
- [ ] `tests/test_cli_chat.py` — covers INTF-01
  - test_chat_repl: Mock input/output, verify REPL loop with exit command
  - test_chat_error_handling: Verify API error handling (401, 429, 500)
  - test_chat_no_api_key: Verify graceful failure when ANTHROPIC_API_KEY unset
- [ ] Mock fixtures in `tests/conftest.py` — add:
  - `mock_anthropic_client`: Mock Anthropic client for testing without API calls
  - `mock_query_engine`: Mock QueryEngine for testing CLI/Streamlit without full stack

## Sources

### Primary (HIGH confidence)
- [Anthropic Python SDK](https://github.com/anthropics/anthropic-sdk-python) - Streaming API patterns, error handling
- [Claude API Streaming Messages](https://platform.claude.com/docs/en/api/messages-streaming) - Event types, context manager usage, error recovery
- [Rich Documentation](https://rich.readthedocs.io/en/stable/console.html) - Console API, print vs out, streaming patterns
- [Streamlit Chat Elements](https://docs.streamlit.io/develop/api-reference/chat) - st.chat_message, st.chat_input, st.write_stream
- [Streamlit Chat Tutorial](https://docs.streamlit.io/develop/tutorials/chat-and-llm-apps/build-conversational-apps) - Session state patterns, conversation history

### Secondary (MEDIUM confidence)
- [Claude RAG Best Practices](https://platform.claude.com/cookbook/capabilities-retrieval-augmented-generation-guide) - Chunking, citations, evaluation
- [Claude Citations API](https://platform.claude.com/docs/en/build-with-claude/citations) - Structured citation data
- [Testing Argparse Applications](https://pytest-with-eric.com/pytest-advanced/pytest-argparse-typer/) - CLI testing patterns with pytest
- [Streamlit Session State](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state) - State management, initialization patterns

### Tertiary (LOW confidence)
- [Streamlit Session State Pitfalls](https://discuss.streamlit.io/t/trouble-initializing-st-session-state-chat-history/64842) - Community discussion on common errors

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All versions verified via pip, official docs available
- Architecture: HIGH - Official SDK patterns, Streamlit tutorial examples, Rich docs comprehensive
- Pitfalls: MEDIUM-HIGH - Mix of official docs (API errors) and community experience (session state issues)

**Research date:** 2026-04-03
**Valid until:** 2026-05-03 (30 days - stable stack, slow-moving APIs)
