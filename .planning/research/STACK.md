# Stack Research — v2.0 Additions

**Domain:** Agentic UI Enhancement (Tile Layout, Multi-page, Calendar Integration)
**Researched:** 2026-04-03
**Confidence:** HIGH

**Context:** This research supplements the validated Phase 1-3 stack (Python 3.13, Streamlit, SQLite, ChromaDB, AnthropicVertex, Gmail/Docs APIs). Focus is ONLY on stack changes/additions needed for v2.0 features:
- Tile-based homepage redesign
- Dedicated tasks page with multi-page navigation
- Visual polish
- Google Calendar integration
- More agentic behavior (richer tool use)

## Recommended Stack Additions for v2.0

### Core Technologies (NEW or UPGRADE)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Streamlit | **1.56.0** (upgrade from existing) | Multi-page navigation + tile layouts | Official `st.Page` + `st.navigation` API (added 1.50+) eliminates need for third-party routing; native `st.container(height=...)` provides tile behavior without custom components; dynamic containers (1.55+) for interactive tiles |
| google-api-python-client | **latest (~2.x)** | Google Calendar API integration | Official Google library; weekly releases track API changes; reuses existing OAuth stack (google-auth-oauthlib, google-auth-httplib2) — zero new auth complexity |

### Supporting Libraries (OPTIONAL for v2.0)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| streamlit-extras | 1.2.0 | UI component enhancements | ONLY if native containers insufficient for design goals — provides card components, badges, sticky headers; March 2026 release adds Image Card, Badge Card |
| claude-agent-sdk | 0.1.56 | Autonomous agentic tool execution | **DO NOT USE for v2.0** — AnthropicVertex already supports tool definitions; SDK adds autonomous multi-step execution without approval (overkill for "suggest actions, await approval" pattern) |

### Existing Stack — NO CHANGES REQUIRED

| Technology | Status | Notes |
|------------|--------|-------|
| Python 3.13 | ✓ Validated | Compatible with all new packages |
| uv | ✓ Validated | Package manager |
| SQLite (WAL mode) | ✓ Validated | Local storage for tasks |
| ChromaDB | ✓ Validated | Vector embeddings |
| sentence-transformers (all-MiniLM-L6-v2) | ✓ Validated | Local embeddings |
| AnthropicVertex (Haiku) | ✓ Validated | Claude API access — supports tool definitions natively |
| google-auth-oauthlib, google-auth-httplib2 | ✓ Validated | OAuth 2.0 flow — reused for Calendar API |
| structlog, tenacity, humanize | ✓ Validated | Logging, retry, formatting |

## Installation (NEW packages only)

```bash
# Upgrade Streamlit for multi-page + dynamic containers
uv pip install --upgrade streamlit

# Google Calendar API (reuses existing google-auth-* packages)
uv pip install google-api-python-client

# OPTIONAL: UI polish (evaluate after testing native containers)
uv pip install streamlit-extras
```

**IMPORTANT:** Do NOT install `claude-agent-sdk` unless moving to fully autonomous agents (not planned for v2.0).

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Streamlit 1.56+ native (`st.Page`, `st.navigation`) | `st-pages` (third-party routing library) | **Never** — official API supersedes community workaround; `st-pages` deprecated by Streamlit 1.50+ |
| Streamlit native containers (`st.container`, `st.columns`) | Custom components (`streamlit-tiles`, `st-card`, `st_yled`) | Only if design requires complex interactions (hover animations, clickable cards with routing) — native containers sufficient for tile layouts |
| AnthropicVertex with tool definitions | `claude-agent-sdk` | Only if: (1) building autonomous multi-step tool chains OR (2) need hooks for tool execution logging — v2.0 needs human-in-loop approval, not autonomy |
| `google-api-python-client` | `gcsa` (Google Calendar Simple API wrapper) | Never — adds abstraction without benefit; official library is Pythonic and well-documented |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `st-pages` package | Deprecated by Streamlit 1.50+ official multi-page API | `st.Page` + `st.navigation` |
| Custom CSS injection via `st.markdown(unsafe_allow_html=True)` | Fragile across Streamlit versions; Streamlit 1.55+ supports CSS custom properties natively (`--st-*` variables) | `st.set_page_config` theming + native CSS variables |
| `claude-code-sdk` | Renamed/deprecated (old name for Agent SDK) | `claude-agent-sdk` (if needed at all) |
| OAuth scope `https://www.googleapis.com/auth/calendar` (full access) | Violates least-privilege; requires Google security assessment for production (>100 users) | `https://www.googleapis.com/auth/calendar.events` (event CRUD only) |
| `langchain` for tool orchestration | Adds dependency weight; AnthropicVertex supports tool definitions directly via Messages API | AnthropicVertex native tool use (see patterns below) |

## Stack Patterns for v2.0 Features

### 1. Multi-page Navigation (Tile Homepage + Dedicated Tasks Page)

**Pattern:** Use `st.Page` + `st.navigation` in entrypoint file

```python
# streamlit_app.py (entrypoint)
import streamlit as st

# Define pages
home = st.Page("pages/home.py", title="Home", icon="🏠", default=True)
tasks = st.Page("pages/tasks.py", title="Tasks", icon="✓")
chat = st.Page("pages/chat.py", title="Chat", icon="💬")

# Navigation with sections
pg = st.navigation({
    "Main": [home],
    "Tools": [tasks, chat]
})

# Global config (applies to all pages)
st.set_page_config(page_title="Rosie", page_icon="🤖", layout="wide")
pg.run()
```

**Why:**
- Pages defined as Python files OR callable functions
- Navigation menu auto-generated in sidebar
- URL routing automatic (`/Tasks` → tasks.py)
- `default=True` sets landing page
- `st.set_page_config` in entrypoint provides consistent branding across pages

**File structure:**
```
local-agent/
├── streamlit_app.py           # Entrypoint with st.navigation
├── pages/
│   ├── home.py                # Tile-based homepage
│   ├── tasks.py               # Dedicated tasks page
│   └── chat.py                # Existing chat interface
└── ...
```

### 2. Tile-based Layout (Homepage)

**Pattern:** Use `st.columns` + `st.container(height=...)` for grid

```python
# pages/home.py
import streamlit as st

st.title("🤖 Rosie Dashboard")

# 2-column tile grid
row1 = st.columns(2)

# Chat tile (left)
with row1[0]:
    chat_tile = st.container(height=400, border=True)
    with chat_tile:
        st.subheader("💬 Chat")
        st.write("Recent conversation...")
        if st.button("Open Chat", key="chat_btn"):
            st.switch_page("pages/chat.py")

# Tasks tile (right)
with row1[1]:
    tasks_tile = st.container(height=400, border=True)
    with tasks_tile:
        st.subheader("✓ Tasks")
        # Query SQLite for pending tasks
        tasks = get_pending_tasks()  # Your function
        for task in tasks[:5]:
            st.write(f"- {task['title']}")
        if st.button("View All Tasks", key="tasks_btn"):
            st.switch_page("pages/tasks.py")

# Additional tiles (calendar, recent activity, etc.)
row2 = st.columns(2)
# ...
```

**Why:**
- `st.container(height=400)` creates fixed-height tiles (added Streamlit 1.50+)
- `border=True` adds visual separation
- `st.columns(2)` creates responsive grid
- `st.switch_page()` enables tile click navigation
- No custom CSS required

**Upgrade path if needed:**
- Use `streamlit-extras` card components for hover states, badges, images
- Example: `from streamlit_extras.card import card_component`

### 3. Visual Polish (Theming)

**Pattern:** Use `st.set_page_config` + CSS custom properties

```python
# streamlit_app.py
import streamlit as st

st.set_page_config(
    page_title="Rosie",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom theme via .streamlit/config.toml
```

**`.streamlit/config.toml`:**
```toml
[theme]
primaryColor = "#4A90E2"        # Distinctive blue for buttons/links
backgroundColor = "#0E1117"      # Dark mode background
secondaryBackgroundColor = "#262730"  # Container background
textColor = "#FAFAFA"
font = "sans serif"
```

**Why:**
- `config.toml` theming persists across sessions
- CSS custom properties (`--st-*`) available in Streamlit 1.55+ for advanced styling
- Avoids fragile `st.markdown(unsafe_allow_html=True)` CSS injection
- Theme switches (light/dark) automatic

**For distinctive design:**
- Use Streamlit 1.55+ `st.container` with custom keys → target with CSS classes (`.st-key-<keyname>`)
- Use `streamlit-extras` for badges, sticky headers, enhanced cards

### 4. Google Calendar Integration

**Pattern:** Reuse existing Google OAuth flow, add Calendar scope

```python
# src/calendar_client.py
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from datetime import datetime, timedelta

# Extend existing Gmail/Docs scopes
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/documents.readonly',
    'https://www.googleapis.com/auth/calendar.events'  # NEW: event read/write
]

def get_calendar_service():
    """Reuse existing OAuth flow from gmail_client.py"""
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                'credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save credentials
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    
    return build('calendar', 'v3', credentials=creds)

def get_upcoming_events(days_ahead=7):
    """Fetch calendar events for agent awareness"""
    service = get_calendar_service()
    
    now = datetime.utcnow().isoformat() + 'Z'
    end = (datetime.utcnow() + timedelta(days=days_ahead)).isoformat() + 'Z'
    
    events_result = service.events().list(
        calendarId='primary',
        timeMin=now,
        timeMax=end,
        maxResults=20,
        singleEvents=True,
        orderBy='startTime'
    ).execute()
    
    return events_result.get('items', [])
```

**CRITICAL:**
- If changing scopes, delete `token.json` to force re-authentication
- Google OAuth will prompt for consent to new `calendar.events` scope
- Scope is **restricted** — requires Google security assessment for >100 users (OK for personal/small team use in "Testing" mode)

**Scope decision:**
- `calendar.readonly` — Read events only (for agent awareness of schedule)
- `calendar.events` — Create/modify events (recommended for agentic behavior: "create task from meeting", "block calendar time")
- `calendar` — Full calendar management (avoid — requires security assessment)

### 5. Agentic Tool Use (Richer Tool Definitions)

**Pattern:** Define tools in AnthropicVertex Messages API, implement tool loop

```python
# src/agent.py
from anthropic import AnthropicVertex
import json

client = AnthropicVertex(region="us-east5", project_id="your-project")

# Define tools Claude can call
tools = [
    {
        "name": "get_calendar_events",
        "description": "Fetch upcoming calendar events for the user. Use to answer questions about schedule or find meeting context.",
        "input_schema": {
            "type": "object",
            "properties": {
                "days_ahead": {
                    "type": "integer",
                    "description": "Number of days to look ahead (default: 7)"
                }
            },
            "required": []
        }
    },
    {
        "name": "create_task",
        "description": "Create a new task in the local task database. Use when user asks to track something or create a todo.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Task title"},
                "notes": {"type": "string", "description": "Additional notes or context"}
            },
            "required": ["title"]
        }
    },
    {
        "name": "search_knowledge_base",
        "description": "Search email and meeting notes for information about team members, projects, or discussions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language search query"}
            },
            "required": ["query"]
        }
    }
]

def chat_with_tools(user_message, conversation_history=[]):
    """Agentic chat loop with tool use"""
    
    messages = conversation_history + [{"role": "user", "content": user_message}]
    
    # Initial Claude response
    response = client.messages.create(
        model="claude-haiku-4-6",
        max_tokens=2048,
        tools=tools,
        messages=messages
    )
    
    # Tool use loop
    while response.stop_reason == "tool_use":
        # Extract tool calls
        tool_uses = [block for block in response.content if block.type == "tool_use"]
        
        # Execute tools
        tool_results = []
        for tool_use in tool_uses:
            result = execute_tool(tool_use.name, tool_use.input)
            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": json.dumps(result)
            })
        
        # Send results back to Claude
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": tool_results})
        
        response = client.messages.create(
            model="claude-haiku-4-6",
            max_tokens=2048,
            tools=tools,
            messages=messages
        )
    
    # Return final text response
    return response.content[0].text

def execute_tool(tool_name, tool_input):
    """Execute tool and return result"""
    if tool_name == "get_calendar_events":
        from calendar_client import get_upcoming_events
        events = get_upcoming_events(tool_input.get("days_ahead", 7))
        return {"events": [{"title": e["summary"], "start": e["start"].get("dateTime")} for e in events]}
    
    elif tool_name == "create_task":
        from task_store import create_task  # Your SQLite function
        task_id = create_task(tool_input["title"], tool_input.get("notes", ""))
        return {"task_id": task_id, "status": "created"}
    
    elif tool_name == "search_knowledge_base":
        from knowledge_base import semantic_search  # Your ChromaDB function
        results = semantic_search(tool_input["query"], top_k=5)
        return {"results": results}
    
    else:
        return {"error": f"Unknown tool: {tool_name}"}
```

**Why NOT use `claude-agent-sdk`:**
- AnthropicVertex Messages API supports tool definitions natively (same API as direct Anthropic)
- v2.0 needs human-in-loop approval ("suggest creating task" → user confirms)
- SDK provides autonomous execution (Claude chains tools without approval) — overkill
- SDK adds complexity (hooks, permissions, sessions) not needed for basic tool use

**Use `claude-agent-sdk` ONLY if:**
1. Need autonomous multi-step workflows (e.g., "find Bob's calendar, create task, send email" in one go without prompts)
2. Need hooks for tool execution auditing/logging
3. Want subagent spawning (specialized agents for subtasks)

For v2.0 "agentic behavior" (richer tool use, better suggestions), AnthropicVertex tool loop is sufficient.

## Version Compatibility

| Package | Compatible With | Notes |
|---------|-----------------|-------|
| Streamlit 1.56.0 | Python 3.9-3.13 | Requires Python 3.9+ (project uses 3.13 ✓) |
| google-api-python-client 2.x | google-auth-oauthlib, google-auth-httplib2 (any recent) | Weekly releases; already in use for Gmail/Docs |
| streamlit-extras 1.2.0 | Streamlit 1.50+, Python 3.10+ | March 2026 release (project uses Python 3.13 ✓) |
| claude-agent-sdk 0.1.56 | Python 3.10-3.13, AnthropicVertex | **Alpha status; breaking changes likely; NOT recommended for v2.0** |

**Migration notes:**
- **Streamlit upgrade (<1.50 → 1.56):** Existing apps using `pages/` directory continue working (backward compatible); new apps should use `st.Page` + `st.navigation` for flexibility
- **Google OAuth scope change:** Delete `token.json` after adding `calendar.events` scope to force re-authentication
- **AnthropicVertex tool use:** No SDK changes required; tool definitions passed to `messages.create()` calls

## Google Calendar OAuth Scope Considerations

Google Calendar API scopes are **restricted** and require third-party security assessment for production use with >100 users. For personal/internal use with small teams:

| Scope | Access Level | Production Requirements |
|-------|--------------|-------------------------|
| `https://www.googleapis.com/auth/calendar.readonly` | Read events only | Restricted (assessment required for >100 users) |
| `https://www.googleapis.com/auth/calendar.events` | Create/modify events | Restricted (assessment required for >100 users) |
| `https://www.googleapis.com/auth/calendar` | Full calendar management | Restricted (assessment required for >100 users) |

**Recommendation:** Use `calendar.events` (event CRUD) — sufficient for agentic behavior (create tasks from meetings, suggest calendar blocks).

**Workaround for personal/small team use:**
- OAuth consent screen in "Testing" mode allows up to 100 test users without security assessment
- PROJECT.md specifies 3-8 person team — well within limit
- No production deployment needed for personal assistant use case

**If scaling beyond 100 users:**
- Must publish OAuth consent screen
- Requires third-party security assessment (~2-4 weeks)
- Consider read-only scope (`calendar.readonly`) to avoid assessment if event creation not critical

## Sources

### HIGH Confidence (Official Documentation)
- [Streamlit Multi-page Apps - st.Page and st.navigation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) — Official docs for multi-page API
- [Streamlit Layouts and Containers](https://docs.streamlit.io/develop/api-reference/layout) — Native container API with `height` parameter
- [Streamlit 2026 Release Notes](https://docs.streamlit.io/develop/quick-reference/release-notes/2026) — Version 1.56.0 features (dynamic containers, widget binding)
- [Google Calendar API Python Quickstart](https://developers.google.com/workspace/calendar/api/quickstart/python) — Official Google integration guide
- [Google Calendar API Scopes](https://developers.google.com/workspace/calendar/api/auth) — OAuth scope requirements
- [Claude Tool Use Documentation](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) — Official Anthropic tool use patterns
- [Claude Agent SDK Overview](https://platform.claude.com/docs/en/agent-sdk/overview) — Official SDK documentation

### MEDIUM Confidence (Official Packages, Current Versions)
- [Streamlit PyPI](https://pypi.org/project/streamlit/) — Version 1.56.0 (March 31, 2026)
- [streamlit-extras PyPI](https://pypi.org/project/streamlit-extras/) — Version 1.2.0 (March 26, 2026)
- [google-api-python-client PyPI](https://pypi.org/project/google-api-python-client) — Weekly releases, Python 3.7-3.14 support
- [claude-agent-sdk PyPI](https://pypi.org/project/claude-agent-sdk/) — Version 0.1.56 (Alpha, April 4, 2026)

### LOW Confidence (Community, Unverified)
- Community Streamlit components (st-card, streamlit-tiles, st_yled) — Evaluated but not recommended; native containers sufficient

---
*Stack research for: Local Agent v2.0 Agentic UI*
*Researched: 2026-04-03*
*Confidence: HIGH — All versions verified from official sources (PyPI, official docs). Recommendations based on validated Phase 1-3 stack + 2026 Streamlit/Google Calendar ecosystem.*
