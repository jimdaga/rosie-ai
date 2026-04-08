# Stack Research: v3.0 Integration Features

**Domain:** Developer productivity hub — Jira/GitHub integrations, settings management, scheduled AI agents, repo publishing
**Researched:** 2026-04-08
**Confidence:** HIGH

## Recommended Stack Additions

### API Integration Libraries

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| jira | 3.10.5 | Jira Cloud REST API client | Industry-standard Python library for Jira integration; supports PAT (Bearer token) auth for Cloud; well-maintained by pycontribs community; comprehensive API coverage for issues, sprints, projects |
| PyGithub | 2.9.0 | GitHub REST API v3 client | Official typed interactions library; actively maintained (released Mar 22, 2026); supports PAT auth; comprehensive coverage of repos, PRs, issues; Python 3.9-3.14 compatible |

### Background Task Scheduling

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| APScheduler | 3.11.2 | In-process job scheduler | Production-ready, in-process scheduler (no external broker required); supports cron-like triggers, interval-based, and one-off scheduling; SQLite persistence for job state; battle-tested in Streamlit apps; simpler than Celery for single-process use case |

### Testing Additions

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| pytest-asyncio | 1.3.0+ | Async test support | Latest stable version (1.4.0a0 pre-release as of Mar 2026); supports Python 3.10-3.14; enables async def fixtures and @pytest.mark.asyncio tests; required for testing scheduled agents with async operations |

### DevOps & Publishing

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Docker base image | python:3.13-slim-bookworm | Container base for Streamlit app | Official Python image; slim variant reduces size (~150MB vs ~1GB); Debian bookworm for compatibility with Python 3.13; includes essential packages for wheels (NumPy, cryptography, etc.) |
| GitHub Actions | actions/setup-python@v6<br>actions/checkout@v6 | CI/CD workflow | Latest major versions (v6 as of early 2026); setup-python upgraded to node24; supports Python 3.13; built-in dependency caching with pip |

## Supporting Libraries (Already in Stack)

| Library | Version | Purpose | Notes |
|---------|---------|---------|-------|
| SQLite (stdlib) | Python 3.13 built-in | Settings persistence | Already used for todos, calendar events; extend with `settings` table for per-integration config (Jira URL, GitHub repos, preferences); use WAL mode for concurrency |
| Streamlit | Current | Settings page UI | st.Page + st.navigation pattern for settings sub-pages; st.session_state for runtime config; st.set_page_config per-page overrides |

## Installation

```bash
# API integrations
uv add jira==3.10.5
uv add PyGithub==2.9.0

# Background scheduling
uv add APScheduler==3.11.2

# Testing (dev)
uv add --dev pytest-asyncio>=1.3.0

# Docker and CI — no pip install needed (workflow/Dockerfile only)
```

## Integration Points with Existing Stack

### 1. Jira Integration → Existing Stack

```python
# Use existing SQLite for Jira settings
# Table: settings (key TEXT PRIMARY KEY, value TEXT, integration TEXT)
# Store: jira_url, jira_email, jira_pat_token, jira_project_keys

from jira import JIRA
import sqlite3

# Fetch Jira config from settings table
conn = sqlite3.connect("local_agent.db")
jira_url = conn.execute("SELECT value FROM settings WHERE key='jira_url'").fetchone()[0]
jira_pat = conn.execute("SELECT value FROM settings WHERE key='jira_pat_token'").fetchone()[0]

# PAT auth with jira library
headers = JIRA.DEFAULT_OPTIONS["headers"].copy()
headers["Authorization"] = f"Bearer {jira_pat}"
jira_client = JIRA(server=jira_url, options={"headers": headers})

# Ingest issues into ChromaDB for RAG + SQLite for structured queries
issues = jira_client.search_issues("project=PROJ AND sprint in openSprints()")
```

### 2. GitHub Integration → Existing Stack

```python
# Use existing SQLite for GitHub settings
# Store: github_pat_token, github_repos (JSON array), github_pr_filter

from github import Github
import sqlite3

# Fetch GitHub config from settings table
conn = sqlite3.connect("local_agent.db")
gh_pat = conn.execute("SELECT value FROM settings WHERE key='github_pat_token'").fetchone()[0]

# PAT auth with PyGithub
gh = Github(gh_pat)

# Monitor repos and ingest PR descriptions/comments into ChromaDB
repos = ["owner/repo1", "owner/repo2"]
for repo_name in repos:
    repo = gh.get_repo(repo_name)
    prs = repo.get_pulls(state="open")
    # Add PR data to ChromaDB + SQLite for tasks page display
```

### 3. Settings Page → Streamlit Multi-Page

```python
# Use st.Page + st.navigation for settings sub-pages
import streamlit as st

# In main.py entrypoint
settings_jira = st.Page("pages/settings_jira.py", title="Jira", icon="🎯")
settings_github = st.Page("pages/settings_github.py", title="GitHub", icon="🐙")
settings_prefs = st.Page("pages/settings_preferences.py", title="Preferences", icon="⚙️")

pg = st.navigation({
    "Chat": [chat_page],
    "Tasks": [tasks_page],
    "Calendar": [calendar_page],
    "Settings": [settings_jira, settings_github, settings_prefs]
})

# Settings persistence: SQLite settings table
# No need for external config files — reuse existing DB
```

### 4. Scheduled Agents → APScheduler + Existing Stack

```python
# Run APScheduler in-process when Streamlit app starts
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
import atexit

# Persist scheduled jobs in SQLite (same DB as rest of app)
jobstores = {
    'default': SQLAlchemyJobStore(url='sqlite:///local_agent.db')
}
scheduler = BackgroundScheduler(jobstores=jobstores)
scheduler.start()
atexit.register(lambda: scheduler.shutdown())

# Define agent job (runs while Streamlit app is running)
def daily_summary_agent():
    # Query ChromaDB for today's emails/events
    # Generate summary with AnthropicVertex
    # Store notification in SQLite notifications table
    # Display in Streamlit sidebar on next page load
    pass

# Schedule daily at 5pm
scheduler.add_job(
    daily_summary_agent,
    trigger='cron',
    hour=17,
    minute=0,
    id='daily_summary',
    replace_existing=True
)
```

### 5. Docker → Existing Stack

```dockerfile
# Use python:3.13-slim-bookworm as base
FROM python:3.13-slim-bookworm

WORKDIR /app

# Install uv for dependency management (same as dev)
RUN pip install --no-cache-dir uv

# Copy project files
COPY pyproject.toml uv.lock ./
COPY src/ ./src/

# Install dependencies with uv
RUN uv sync --frozen --no-dev

# Expose Streamlit port (default 8501, configurable for Cloud Run)
ENV PORT=8501
EXPOSE 8501

# Run Streamlit app
CMD streamlit run src/local_agent/main.py \
    --server.port=${PORT} \
    --server.address=0.0.0.0 \
    --server.headless=true
```

### 6. GitHub Actions CI → Existing Stack

```yaml
# .github/workflows/ci.yml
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
        python-version: ['3.11', '3.12', '3.13']
    
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-python@v6
        with:
          python-version: ${{ matrix.python-version }}
          cache: 'pip'
      
      - name: Install uv
        run: pip install uv
      
      - name: Install dependencies
        run: uv sync
      
      - name: Run pytest
        run: uv run pytest --cov=src --cov-report=xml
      
      - name: Upload coverage
        uses: codecov/codecov-action@v4
        if: matrix.python-version == '3.13'
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| jira (3.10.5) | atlassian-python-api | Use atlassian-python-api if you need Confluence + Jira + Bitbucket in one library; for Jira-only, jira library is more focused and widely used |
| PyGithub | github3.py | Use github3.py if you prefer a different API style; PyGithub is more popular (10K+ stars) and actively maintained |
| APScheduler | Celery + Redis | Use Celery if you need distributed task queue across multiple machines; overkill for single-process local app; requires external broker (Redis/RabbitMQ) |
| APScheduler | schedule library | Use schedule if you only need very simple cron-like tasks and don't need persistence; APScheduler offers job persistence in SQLite and more trigger types |
| APScheduler | Rocketry | Use Rocketry (new in 2026) if you want more advanced task pipelining and custom conditions; APScheduler is more battle-tested |
| python:3.13-slim-bookworm | python:3.13-alpine | Use Alpine for minimal size (~50MB vs ~150MB); avoid Alpine if using wheels (NumPy, etc.) due to musl libc compatibility issues; Streamlit apps typically use slim |
| pytest | unittest | Already using pytest; no reason to switch |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| Basic auth (user:password) for Jira Cloud | Deprecated by Atlassian in 2024; Cloud requires API tokens or PAT | PAT (Personal Access Token) with Bearer auth |
| OAuth flow for Jira/GitHub in local app | Requires web server callback, user redirect, refresh token storage; too complex for single-user local app | PAT tokens stored in SQLite settings table |
| External cron for scheduling | Requires OS-level configuration, doesn't work on Windows easily, jobs don't run if app isn't running | APScheduler in-process scheduler |
| Docker Alpine for Streamlit | Breaks prebuilt wheels (NumPy, pandas, sentence-transformers); slow compiles; musl libc compatibility issues | python:3.13-slim-bookworm |
| Hardcoding API tokens in code | Security risk, accidental Git commits | Store in SQLite settings table (local DB only, not committed) |
| Separate config file (YAML/JSON) for settings | Adds another file to manage; no transactional updates; harder to query | SQLite settings table (same DB, transactional, queryable) |

## Stack Patterns by Feature

### If building Jira sprint view on tasks page:
- Use jira library to fetch `jira.search_issues("sprint in openSprints()")`
- Store issue key, summary, status in SQLite `jira_issues` table
- Display in Streamlit tasks page with st.dataframe or custom cards
- Refresh on page load or background sync with APScheduler (every 15 min)

### If building GitHub PR tracking:
- Use PyGithub to fetch `repo.get_pulls(state="open", sort="updated")`
- Store PR number, title, author, url in SQLite `github_prs` table
- Use AnthropicVertex to generate AI summary of PR diff (once per PR)
- Store summary in ChromaDB for RAG queries ("What PRs touch the auth code?")
- Display in Streamlit with activity feed (most recent updates)

### If building settings page with secrets:
- Use Streamlit st.text_input(type="password") for PAT tokens
- Store encrypted tokens in SQLite (or plaintext if local-only, low risk)
- Use st.session_state to load settings once per session
- Validate tokens on save (test API call to Jira/GitHub)

### If building AI scheduled agents:
- Define agent function (queries ChromaDB, calls Claude, stores result)
- Use APScheduler cron trigger for daily/weekly schedules
- Store agent results in SQLite `notifications` table
- Display notifications in Streamlit sidebar (st.sidebar.info)
- Allow user to configure agent schedules in settings page

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| jira 3.10.5 | Python 3.8-3.13 | No known conflicts with existing stack |
| PyGithub 2.9.0 | Python 3.9-3.14 | Requires Python >=3.9; compatible with 3.13 |
| APScheduler 3.11.2 | SQLite 3.x (Python stdlib) | Uses SQLAlchemyJobStore for persistence; compatible with existing SQLite DB |
| pytest-asyncio 1.3.0 | pytest 7.x-8.x | No conflicts; works with existing pytest setup |
| python:3.13-slim-bookworm | uv, Streamlit, all deps | Official image; tested with Python 3.13 |

## SQLite Schema Additions

### Settings Table (Per-Integration Config)

```sql
-- Add to existing schema migration (v4 → v5)
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    integration TEXT,  -- 'jira', 'github', 'preferences', NULL
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Example rows:
-- ('jira_url', 'https://company.atlassian.net', 'jira', '...')
-- ('jira_pat_token', 'ATATT...', 'jira', '...')
-- ('github_pat_token', 'ghp_...', 'github', '...')
-- ('github_repos', '["owner/repo1","owner/repo2"]', 'github', '...')
-- ('chat_personality', 'professional', 'preferences', '...')
```

### Jira Issues Table (Sprint Cards)

```sql
CREATE TABLE IF NOT EXISTS jira_issues (
    issue_key TEXT PRIMARY KEY,
    summary TEXT NOT NULL,
    status TEXT,
    assignee TEXT,
    sprint_name TEXT,
    priority TEXT,
    issue_type TEXT,
    url TEXT,
    synced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### GitHub PRs Table (PR Tracking)

```sql
CREATE TABLE IF NOT EXISTS github_prs (
    pr_id INTEGER PRIMARY KEY,
    repo_name TEXT NOT NULL,
    pr_number INTEGER NOT NULL,
    title TEXT NOT NULL,
    author TEXT,
    state TEXT,
    url TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    ai_summary TEXT,  -- Generated by Claude
    synced_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(repo_name, pr_number)
);
```

### Notifications Table (AI Agent Results)

```sql
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    category TEXT,  -- 'agent', 'system', 'integration'
    priority TEXT DEFAULT 'normal',  -- 'low', 'normal', 'high'
    read BOOLEAN DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## SQLite Best Practices for v3.0

### 1. Enable WAL Mode (Concurrency)
```python
conn = sqlite3.connect("local_agent.db")
conn.execute("PRAGMA journal_mode=WAL")
# Allows APScheduler background jobs to write while Streamlit reads
```

### 2. Parameterized Queries (Security)
```python
# NEVER use f-strings for SQL
# BAD: conn.execute(f"SELECT * FROM settings WHERE key='{user_input}'")

# GOOD: Use ? placeholders
conn.execute("SELECT * FROM settings WHERE key=?", (user_input,))
```

### 3. Context Managers (Connection Safety)
```python
# Ensure connections close properly
with sqlite3.connect("local_agent.db") as conn:
    conn.execute("INSERT INTO settings (key, value) VALUES (?, ?)", (key, val))
    conn.commit()
```

### 4. Foreign Keys (Referential Integrity)
```python
conn.execute("PRAGMA foreign_keys=ON")
# Enforce relationships (e.g., task_id in jira_issues references todos.id)
```

## Sources

### API Integration Libraries
- [How to create Jira issues using Python script with PAT](https://support.atlassian.com/jira/kb/how-to-create-jira-issues-using-python-script-with-pat-personal-access-token-as-the-authentication-mechanism/) — Atlassian official PAT auth guide
- [jira · PyPI](https://pypi.org/project/jira/) — jira library 3.10.5 package page
- [Python Jira Documentation](https://jira.readthedocs.io/) — jira library docs
- [PyGithub · PyPI](https://pypi.org/project/PyGithub/) — PyGithub 2.9.0 package page (Mar 22, 2026 release)
- [PyGithub GitHub](https://github.com/PyGithub/PyGithub) — Official PyGithub repository
- [PyGithub Documentation](https://pygithub.readthedocs.io/) — PyGithub docs

### Background Scheduling
- [APScheduler · PyPI](https://pypi.org/project/APScheduler/) — APScheduler 3.11.2 package page
- [Is it possible to include a kind of scheduler within Streamlit?](https://discuss.streamlit.io/t/is-it-possible-to-include-a-kind-of-scheduler-within-streamlit/31279) — Community discussion on APScheduler + Streamlit
- [APScheduler User Guide](https://apscheduler.readthedocs.io/en/3.x/userguide.html) — Official docs
- [Compare 7 Python Job Scheduling Methods](https://aimultiple.com/python-job-scheduling) — Alternatives analysis
- [Scheduling Tasks in Python APScheduler Versus Schedule](https://leapcell.io/blog/scheduling-tasks-in-python-apscheduler-versus-schedule) — APScheduler vs alternatives

### Streamlit Patterns
- [Session State - Streamlit Docs](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.session_state) — Official session state docs
- [Add statefulness to apps - Streamlit Docs](https://docs.streamlit.io/develop/concepts/architecture/session-state) — Session state architecture
- [Define multipage apps with st.Page and st.navigation](https://docs.streamlit.io/develop/concepts/multipage-apps/page-and-navigation) — Multi-page settings pattern
- [Best Practices for Streamlit Development](https://medium.com/@jashuamrita360/best-practices-for-streamlit-development-structuring-code-and-managing-session-state-0bdcfb91a745) — Structuring code and session state

### SQLite Best Practices
- [How to Set Up SQLite for Production Use](https://oneuptime.com/blog/post/2026-02-02-sqlite-production-setup/view) — 2026 production settings guide
- [How to Work with SQLite Database in Python](https://oneuptime.com/blog/post/2026-01-25-sqlite-database-python/view) — 2026 Python integration guide
- [Going Fast with SQLite and Python](https://charlesleifer.com/blog/going-fast-with-sqlite-and-python/) — Performance patterns
- [Python SQLite3 Tutorial](https://docs.kanaries.net/topics/Python/python-sqlite3) — Comprehensive guide

### Docker & CI/CD
- [Deploy Streamlit using Docker - Streamlit Docs](https://docs.streamlit.io/deploy/tutorials/docker) — Official Streamlit Docker guide
- [The best Docker base image for your Python application (February 2026)](https://pythonspeed.com/articles/base-image-python-docker-images/) — slim-bookworm vs Alpine analysis
- [Python Docker Image: Proven Hacks for Best Builds in 2026!](https://cyberpanel.net/blog/python-docker-image) — 2026 best practices
- [Building and testing Python - GitHub Docs](https://docs.github.com/en/actions/guides/building-and-testing-python) — Official GitHub Actions guide
- [GitHub Actions Complete Guide: Build Your First CI/CD Pipeline in 2026](https://dev.to/_d7eb1c1703182e3ce1782/github-actions-complete-guide-build-your-first-cicd-pipeline-in-2026-6m6) — 2026 CI/CD patterns
- [actions/setup-python](https://github.com/actions/setup-python) — setup-python@v6 docs

### Testing
- [pytest-asyncio · PyPI](https://pypi.org/project/pytest-asyncio/) — pytest-asyncio 1.3.0+ package page
- [A Practical Guide To Async Testing With Pytest-Asyncio](https://pytest-with-eric.com/pytest-advanced/pytest-asyncio/) — Testing patterns
- [pytest-asyncio Documentation](https://pytest-asyncio.readthedocs.io/en/latest/concepts.html) — Official docs

---
*Stack research for: Local Agent v3.0 Integrations & Agents*  
*Researched: 2026-04-08*
