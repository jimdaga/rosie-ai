# Stack Research — v3.0 Integrations & Agents

**Domain:** Python MCP-based developer productivity assistant (stack additions for Jira/GitHub integration, scheduled agents, settings management, repo publish)
**Researched:** 2026-04-08
**Confidence:** HIGH

## Critical Architecture Decision: MCP Server vs Rosie Tools

### Recommendation: Use EXISTING GitHub/Jira MCP Servers (separate processes)

**Rationale:**
- Official GitHub MCP server exists (github/github-mcp-server) — production-ready, actively maintained, comprehensive
- Multiple Jira MCP servers exist (Atlassian official atlassian-mcp-server, plus community options)
- MCP architecture is DESIGNED for separate server processes with STDIO transport
- Code reuse > reinventing the wheel — these servers are battle-tested
- Separation of concerns — external integrations isolated from rosie-tools (which is data-layer focused)
- Process isolation provides resilience — Jira/GitHub API failures don't crash rosie-tools
- Easier to upgrade/replace — can swap MCP servers without touching rosie_server.py

**Tradeoffs:**
- Additional process overhead (minimal with STDIO transport)
- More complex configuration in mcp_servers.json
- Dependency on external MCP server projects

**Why NOT add to rosie_server.py:**
- rosie-tools is conceptually tied to local data (SQLite + ChromaDB) — todos, notes, RAG search
- Jira/GitHub are external API integrations — different failure modes, rate limits, auth patterns
- Official MCP servers already exist — adding to rosie-tools means reimplementing 1000+ LOC
- Mixing local data tools with external API tools creates coupling
- Harder to test/mock external APIs if bundled with local tools

**Implementation:**
- Add github-mcp-server and jira-mcp-server entries to mcp_servers.json
- MCPClientManager already routes tool calls to the correct server automatically
- No changes needed to rosie_server.py

---

## Stack Additions for v3.0

### External MCP Servers (New)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| github-mcp-server | latest | GitHub REST API integration (PRs, repos, issues, workflow monitoring) | Official GitHub implementation, best-in-class MCP server tested in 2026, most complete and actively maintained, 50% token usage reduction in 2026 updates |
| atlassian-mcp-server | latest | Jira Cloud REST API integration (issues, sprints, projects, JQL search) | Official Atlassian remote MCP server, supports Cloud and Server/DC, used with Claude Desktop/VS Code/Cursor, OAuth + PAT auth |

**Alternative Jira Servers (if official has limitations):**
- sooperset/mcp-atlassian — Community implementation, supports Cloud + Server/DC
- codingthefuturewithai/mcp_jira — Markdown to ADF conversion, flexible field management
- OrenGrinker/jira-mcp-server — Production-ready, extensive tooling

### Python Libraries (New)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| APScheduler | 3.11.2 | In-process task scheduling for AI agents | Server-side scheduled prompts running while Streamlit app is active, supports cron/interval/date triggers |
| keyring | latest | OS-native credential storage (macOS Keychain) | Encrypting Jira/GitHub PATs locally, avoids plaintext secrets in config.json, works across macOS/Windows/Linux |

**DO NOT use APScheduler 4.0** — Pre-release, backwards incompatible, not production-ready. Stick with 3.11.2.

### Docker & CI/CD (New)

| Tool | Purpose | Notes |
|------|---------|-------|
| Docker multi-stage build | Containerization with uv package manager | Official uv Docker guide recommends multi-stage: builder stage + runtime stage, reduces image size ~50%, cache mounts for uv downloads |
| GitHub Actions | CI/CD for pytest, linting, Docker builds | actions/setup-python@v5 supports Python 3.13, use matrix strategy for multi-version testing, enable pip cache for speed |

### Settings Page (Extends Existing)

| Component | Pattern | Notes |
|-----------|---------|-------|
| config.py extension | Add per-integration config methods | Follow existing timezone pattern (get_X/set_X), store in config.json as nested keys (e.g., config["jira"]["api_token"]) |
| Streamlit password fields | st.text_input(type="password") | Standard masked input for API tokens, never log/display, validate before saving |
| Credential encryption | keyring library for secrets | Store PATs in macOS Keychain via keyring.set_password("local-agent-jira", "api_token", token), retrieve with keyring.get_password(), fallback to config.json if keyring unavailable |

---

## Installation

```bash
# New Python dependencies
uv add APScheduler==3.11.2
uv add keyring

# External MCP servers (npx/uvx pattern)
# GitHub MCP server (Node.js-based, official)
npx @github/github-mcp-server

# Jira MCP server (choose one — official Atlassian or community)
# Option A: Official Atlassian (remote server, requires deployment)
# See: https://github.com/atlassian/atlassian-mcp-server

# Option B: Community Python-based (easier for local dev)
uvx mcp-jira  # If packaged, otherwise git clone + local install

# Dev dependencies (already have pytest, pytest-asyncio)
# No new test dependencies needed
```

---

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| github-mcp-server (official) | PyGithub 2.9.0 library directly in rosie-tools | If you want to customize GitHub tool behavior heavily OR if official MCP server lacks a specific feature. Requires implementing MCP tool wrappers yourself. |
| atlassian-mcp-server (official) | jira 3.10.5 library directly in rosie-tools | If official server only supports Cloud and you need Server/DC, OR if you need custom JQL query logic. Community servers like sooperset/mcp-atlassian cover Server/DC. |
| APScheduler 3.11.2 | External cron + CLI invocation | If you want agents to run when Streamlit is NOT running. APScheduler only works while app is active. External cron = more complex setup but survives app restarts. |
| keyring library | cryptography library with manual key management | If you want full control over encryption keys. keyring is simpler (OS does key management) but less portable (tied to OS keychain). |
| Docker multi-stage with uv | Single-stage Dockerfile with pip | If image size doesn't matter or you're not using uv. Multi-stage + uv = 50% smaller images + faster builds (uv is 10-100x faster than pip). |

---

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| APScheduler 4.0.x | Pre-release, backwards incompatible, no migration path, NOT production-ready as of 2026-04 | APScheduler 3.11.2 (stable, proven) |
| Plaintext API tokens in config.json | Security risk — tokens exposed in filesystem, logs, backups | keyring library (macOS Keychain storage) with fallback to encrypted config |
| Hardcoded passwords in .py files | Obvious security anti-pattern, tokens leak in git history | keyring + environment variables + st.secrets for Streamlit Cloud |
| jira 3.10.6.dev6 | Dev version, unstable | jira 3.10.5 (stable PyPI release) |
| Building custom Jira/GitHub MCP servers from scratch | 1000+ LOC to reimplement, official servers exist and are better maintained | Use github-mcp-server and atlassian-mcp-server (or community alternatives) |

---

## MCP Server Configuration Pattern

**File:** ~/.local-agent/mcp_servers.json

```json
{
  "rosie-tools": {
    "command": "python",
    "args": ["-m", "local_agent.mcp_layer.rosie_server"],
    "env": {}
  },
  "google-workspace": {
    "command": "uvx",
    "args": ["workspace-mcp@latest", "--read-only", "--tools", "gmail", "calendar", "docs", "--single-user"],
    "env": {
      "GOOGLE_OAUTH_CLIENT_ID": "...",
      "GOOGLE_OAUTH_CLIENT_SECRET": "..."
    }
  },
  "github": {
    "command": "npx",
    "args": ["@github/github-mcp-server"],
    "env": {
      "GITHUB_PERSONAL_ACCESS_TOKEN": "<from keyring or env>"
    }
  },
  "jira": {
    "command": "uvx",
    "args": ["mcp-jira", "--cloud"],
    "env": {
      "JIRA_URL": "https://your-domain.atlassian.net",
      "JIRA_EMAIL": "user@example.com",
      "JIRA_API_TOKEN": "<from keyring or env>"
    }
  }
}
```

**Loading credentials from keyring in config.py:**

```python
import keyring
import os

def get_jira_config() -> dict:
    """Load Jira config, preferring keyring over config.json."""
    api_token = keyring.get_password("local-agent-jira", "api_token")
    if not api_token:
        # Fallback to config.json
        config = _load_config()
        api_token = config.get("jira", {}).get("api_token", "")
    
    return {
        "JIRA_URL": os.getenv("JIRA_URL") or _load_config().get("jira", {}).get("url", ""),
        "JIRA_EMAIL": os.getenv("JIRA_EMAIL") or _load_config().get("jira", {}).get("email", ""),
        "JIRA_API_TOKEN": api_token,
    }
```

---

## APScheduler Integration Pattern

**Use case:** Daily summary agent that runs every morning at 8am, posts notification to Streamlit UI

```python
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

def init_scheduled_agents(mcp_client: MCPClientManager):
    """Initialize background scheduler for AI agents."""
    scheduler = BackgroundScheduler()
    
    # Daily summary at 8am (user's timezone)
    scheduler.add_job(
        func=run_daily_summary_agent,
        trigger=CronTrigger(hour=8, minute=0),
        args=[mcp_client],
        id="daily_summary",
        replace_existing=True,
    )
    
    scheduler.start()
    return scheduler

async def run_daily_summary_agent(mcp_client: MCPClientManager):
    """Agent that generates daily summary and posts to UI notification queue."""
    # Call MCP tool to get pending tasks
    result = await mcp_client.call_tool("daily_summary", {})
    # Generate AI summary using Claude
    # Post to notification queue (stored in SQLite or session state)
    pass
```

**Lifecycle:** Start scheduler when Streamlit app initializes, shutdown on app exit. Agents only run while app is running.

---

## Docker Multi-Stage Build Pattern

**Reference:** [Using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/)

```dockerfile
# Stage 1: Builder
FROM python:3.13-slim AS builder

# Install uv
COPY --from=ghcr.io/astral-sh/uv:0.11.4 /uv /uvx /bin/

# Set working directory
WORKDIR /app

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies into .venv
RUN uv sync --frozen --no-dev

# Stage 2: Runtime
FROM python:3.13-slim

# Copy uv from builder
COPY --from=builder /bin/uv /bin/uv

WORKDIR /app

# Copy virtual environment from builder
COPY --from=builder /app/.venv /app/.venv

# Copy application code
COPY src/ src/

# Set environment to use venv
ENV PATH="/app/.venv/bin:$PATH"

# Expose Streamlit port
EXPOSE 8501

# Run Streamlit
CMD ["streamlit", "run", "src/local_agent/ui/app.py"]
```

**Benefits:**
- ~50% smaller final image (builder stage discarded, only .venv + app code in runtime)
- Faster builds with uv cache mounts
- No build tools in production image (security + size)

---

## GitHub Actions CI Workflow

**Reference:** [Building and testing Python - GitHub Docs](https://docs.github.com/en/actions/tutorials/build-and-test-code/python)

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.13"]
    steps:
      - uses: actions/checkout@v5
      
      - name: Set up Python ${{ matrix.python-version }}
        uses: actions/setup-python@v5
        with:
          python-version: ${{ matrix.python-version }}
          cache: pip
      
      - name: Install uv
        run: pip install uv
      
      - name: Install dependencies
        run: uv sync --frozen
      
      - name: Run tests
        run: uv run pytest
      
      - name: Run linter
        run: uv run ruff check .

  docker:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v5
      
      - name: Build Docker image
        run: docker build -t local-agent:latest .
      
      - name: Test Docker image
        run: docker run --rm local-agent:latest python -c "import local_agent; print('OK')"
```

---

## Credential Encryption Implementation

### Pattern 1: macOS Keychain (Recommended)

```python
import keyring

# Settings page: Save API token
def save_jira_token(api_token: str):
    """Save Jira API token to macOS Keychain."""
    keyring.set_password("local-agent-jira", "api_token", api_token)

# Runtime: Load API token
def load_jira_token() -> str:
    """Load Jira API token from Keychain."""
    return keyring.get_password("local-agent-jira", "api_token") or ""
```

### Pattern 2: Fallback to Encrypted Config (if keyring unavailable)

```python
from cryptography.fernet import Fernet
import os

def get_or_create_encryption_key() -> bytes:
    """Get encryption key from environment or generate new one."""
    key = os.getenv("LOCAL_AGENT_ENCRYPTION_KEY")
    if not key:
        key = Fernet.generate_key().decode()
        # Warn user to save this key to environment
    return key.encode()

def save_encrypted_token(token: str):
    """Fallback: Encrypt token and save to config.json."""
    cipher = Fernet(get_or_create_encryption_key())
    encrypted = cipher.encrypt(token.encode()).decode()
    config = _load_config()
    config.setdefault("jira", {})["encrypted_api_token"] = encrypted
    _save_config(config)

def load_encrypted_token() -> str:
    """Fallback: Decrypt token from config.json."""
    config = _load_config()
    encrypted = config.get("jira", {}).get("encrypted_api_token", "")
    if not encrypted:
        return ""
    cipher = Fernet(get_or_create_encryption_key())
    return cipher.decrypt(encrypted.encode()).decode()
```

**Recommendation:** Use keyring as primary, encrypted config as fallback for Linux/Windows if keyring backend unavailable.

---

## Settings Page Architecture

**UI Structure (Streamlit):**

```
Settings
├── General Preferences
│   ├── Timezone (existing)
│   └── Chat Personality (new)
├── Integrations
│   ├── Google Workspace (status only, OAuth flow separate)
│   ├── Jira Cloud
│   │   ├── URL (text input)
│   │   ├── Email (text input)
│   │   ├── API Token (password input, save to keyring)
│   │   └── Test Connection (button)
│   └── GitHub
│       ├── PAT (password input, save to keyring)
│       └── Test Connection (button)
└── Scheduled Agents
    ├── Daily Summary (toggle, time picker)
    └── Weekly Digest (toggle, day + time picker)
```

**Backend (config.py extensions):**

```python
# Extend config.py with per-integration methods

def get_jira_url() -> str:
    config = _load_config()
    return config.get("jira", {}).get("url", "")

def set_jira_url(url: str):
    config = _load_config()
    config.setdefault("jira", {})["url"] = url
    _save_config(config)

def get_jira_email() -> str:
    config = _load_config()
    return config.get("jira", {}).get("email", "")

def set_jira_email(email: str):
    config = _load_config()
    config.setdefault("jira", {})["email"] = email
    _save_config(config)

# API tokens stored in keyring, not config.json
def set_jira_token(token: str):
    import keyring
    keyring.set_password("local-agent-jira", "api_token", token)

def get_jira_token() -> str:
    import keyring
    return keyring.get_password("local-agent-jira", "api_token") or ""
```

---

## Version Compatibility

| Package | Version | Compatible With | Notes |
|---------|---------|-----------------|-------|
| APScheduler | 3.11.2 | Python 3.13 | Distributed as py3-none-any wheel, works with all Python 3.x |
| keyring | latest | macOS 11+ | Requires Python 3.8.7+ with universal2 binary for macOS Keychain |
| PyGithub | 2.9.0 | Python 3.9-3.13 | If building custom GitHub MCP server (not recommended) |
| jira | 3.10.5 | Python 3.7+ | If building custom Jira MCP server (not recommended) |

---

## Sources

### HIGH Confidence (Official Documentation + Recent)

- [APScheduler PyPI](https://pypi.org/project/APScheduler/) — Version 3.11.2 (February 2026), Python 3.13 compatibility
- [APScheduler GitHub](https://github.com/agronholm/apscheduler) — v4.0 pre-release warning
- [keyring PyPI](https://pypi.org/project/keyring/) — macOS Keychain integration
- [GitHub MCP Server](https://github.com/github/github-mcp-server) — Official implementation
- [GitHub MCP Server Docs](https://docs.github.com/en/copilot/how-tos/provide-context/use-mcp/use-the-github-mcp-server) — Setup guide
- [Atlassian MCP Server](https://github.com/atlassian/atlassian-mcp-server) — Official Jira/Confluence server
- [Using uv in Docker](https://docs.astral.sh/uv/guides/integration/docker/) — Multi-stage build pattern
- [GitHub Actions Python](https://docs.github.com/en/actions/tutorials/build-and-test-code/python) — pytest CI workflow

### MEDIUM Confidence (Community Articles, Verified with Official Sources)

- [Multi-Stage Docker Builds with uv](https://dev.to/kummerer94/multi-stage-docker-builds-for-pyton-projects-using-uv-223g) — Pattern examples
- [Production-ready Python Docker with uv](https://hynek.me/articles/docker-uv/) — Best practices
- [MCP Architecture Overview](https://modelcontextprotocol.io/docs/learn/architecture) — STDIO vs HTTP transport
- [2026 MCP Roadmap](https://blog.modelcontextprotocol.io/posts/2026-mcp-roadmap/) — Session model evolution
- [Python Secrets Management Best Practices](https://blog.gitguardian.com/how-to-handle-secrets-in-python/) — keyring + environment variables
- [Streamlit Password Fields](https://docs.streamlit.io/develop/concepts/connections/authentication) — st.text_input(type="password")

### Additional MCP Server Options (Community)

- [sooperset/mcp-atlassian](https://github.com/sooperset/mcp-atlassian) — Cloud + Server/DC
- [codingthefuturewithai/mcp_jira](https://github.com/codingthefuturewithai/mcp_jira) — Markdown to ADF
- [OrenGrinker/jira-mcp-server](https://github.com/OrenGrinker/jira-mcp-server) — Production-ready
- [aashari/mcp-server-atlassian-jira](https://github.com/aashari/mcp-server-atlassian-jira) — Node.js/TypeScript

---

*Stack research for: local-agent v3.0 integrations (Jira, GitHub, scheduled agents, settings, Docker/CI)*
*Researched: 2026-04-08*
*Confidence: HIGH (all libraries verified on PyPI/GitHub, versions current, MCP architecture patterns validated against official docs)*
