# Architecture Patterns: v3.0 Integrations

**Project:** Local Agent (Rosie) v3.0
**Researched:** 2026-04-08
**Confidence:** HIGH

## Executive Summary

v3.0 adds five major integration categories to the existing Streamlit+SQLite+SyncDaemon architecture:

1. **Jira Cloud Integration** — Sprint board data via PAT auth
2. **GitHub Integration** — Repository monitoring and PR tracking via PAT auth
3. **Settings Page Overhaul** — Per-integration configuration framework
4. **AI Scheduled Agents** — Server-side scheduled prompts with notifications
5. **Repo Cleanup** — GitHub publishing infrastructure

All new features follow the existing architectural patterns established in v1.0-v2.0: SQLite for persistence with schema migrations, cached resources pattern in `resources.py`, multi-page Streamlit with `st.navigation`, and background threading via SyncDaemon.

## Current Architecture (v2.0 Baseline)

### Module Structure
```
src/local_agent/
├── auth/             OAuth2 for Google Workspace
├── calendar/         Google Calendar integration
├── embeddings/       ChromaDB + sentence-transformers
├── gdocs/           Google Docs API client
├── gmail/           Gmail API client + sync
├── indexing/        Document ingestion orchestrator
├── pages/           Streamlit UI pages (home, chat, tasks, calendar, settings)
├── query/           Agentic query engine (tool use, Phase 1-2-3 loop)
├── storage/         SQLite database + models
├── sync/            SyncDaemon with exponential backoff
├── ui/              Streamlit UI components
├── app.py           Multi-page entrypoint
├── resources.py     Cached resource initialization
└── cli.py           Rich REPL interface
```

### Data Flow (Gmail/Calendar Sync)
```
┌─────────────────┐
│   SyncDaemon    │ (background thread, 10min interval)
│  (sync_fn)      │
└────────┬────────┘
         │
         ├──> sync_messages(gmail_service, conn)
         │    └──> SQLite messages table
         │
         ├──> run_indexing(conn, gmail_service, docs_service, vector_store)
         │    └──> ChromaDB embeddings
         │
         └──> post_sync_hooks
              └──> extract_email_suggestions(ai_client, conn)
                   └──> SQLite task_suggestions table
```

### Schema Versioning (PRAGMA user_version)
```python
# database.py
current_version = conn.execute("PRAGMA user_version").fetchone()[0]

if current_version < 1:
    conn.executescript("""...""")
    conn.execute("PRAGMA user_version = 1")
    conn.commit()

if current_version < 2:
    conn.executescript("""...""")
    conn.execute("PRAGMA user_version = 2")
    conn.commit()
```

Current schema version: **v4**
- v1: messages, sync_state, todos, processed_docs
- v2: task_notes (task annotations)
- v3: todos.event_id (calendar linking)
- v4: task_suggestions (AI proactive suggestions)

### Cached Resource Pattern
```python
# resources.py
@st.cache_resource
def get_services():
    creds = get_credentials(secrets_path, token_path)
    gmail_service = build_gmail_service(creds)
    calendar_service = build_calendar_service(creds) if check_calendar_scope(creds) else None
    conn = get_db_connection(db_path)
    init_schema(conn)
    return conn, gmail_service, docs_service, calendar_service

# app.py
vector_store, conn, gmail_service, docs_service, calendar_service, daemon = init_resources()
```

## v3.0 Integration Architecture

### 1. Jira Cloud Integration

#### Integration Points
- **Authentication:** New PAT-based auth pattern (differs from Google OAuth2)
- **Storage:** New SQLite tables for Jira data (sprints, issues, boards)
- **Sync:** New `JiraSyncDaemon` or extend existing `SyncDaemon`
- **UI:** New components in `pages/tasks.py` for sprint cards

#### New Components

##### `src/local_agent/jira/client.py`
```python
"""Jira Cloud API client with PAT authentication."""
from jira import JIRA

def build_jira_client(jira_url: str, pat: str) -> JIRA:
    """Build Jira client with PAT bearer token auth.
    
    Args:
        jira_url: https://your-domain.atlassian.net
        pat: Personal Access Token from Jira Cloud
    
    Returns:
        Authenticated JIRA client
    """
    headers = JIRA.DEFAULT_OPTIONS["headers"].copy()
    headers["Authorization"] = f"Bearer {pat}"
    return JIRA(server=jira_url, options={"headers": headers})
```

**Library:** `jira` (pycontribs/jira) — better docs, more examples than atlassian-python-api  
**Confidence:** HIGH

##### `src/local_agent/jira/sync.py`
```python
"""Sync Jira sprint data to local SQLite."""

def sync_jira_sprint(jira_client: JIRA, board_id: int, conn: sqlite3.Connection) -> int:
    """Fetch active sprint data and sync to SQLite.
    
    Returns count of issues synced.
    """
    # GET /rest/agile/1.0/board/{boardId}/sprint?state=active
    # GET /rest/agile/1.0/sprint/{sprintId}/issue
    # INSERT OR REPLACE INTO jira_issues (...)
```

##### Schema Migration (v4 → v5)
```python
# storage/database.py - add to init_schema()

if current_version < 5:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS jira_config (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            jira_url TEXT,
            pat TEXT,  -- Encrypted at rest
            board_id INTEGER,
            enabled BOOLEAN DEFAULT 0
        );
        INSERT OR IGNORE INTO jira_config (id) VALUES (1);
        
        CREATE TABLE IF NOT EXISTS jira_issues (
            issue_key TEXT PRIMARY KEY,
            summary TEXT NOT NULL,
            status TEXT NOT NULL,
            priority TEXT,
            assignee TEXT,
            sprint_id INTEGER,
            sprint_name TEXT,
            updated_at INTEGER NOT NULL,
            url TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_jira_sprint ON jira_issues(sprint_id, status);
    """)
    conn.execute("PRAGMA user_version = 5")
    conn.commit()
```

##### Storage Models
```python
# storage/models.py

def get_jira_config(conn: sqlite3.Connection) -> dict | None:
    """Get Jira configuration (URL, PAT, board_id, enabled)."""
    
def update_jira_config(conn: sqlite3.Connection, jira_url: str, pat: str, 
                       board_id: int, enabled: bool) -> None:
    """Update Jira configuration."""
    
def list_jira_sprint_issues(conn: sqlite3.Connection, sprint_id: int) -> list[dict]:
    """List issues for a specific sprint."""
```

#### Modified Components

##### `resources.py`
```python
@st.cache_resource
def get_jira_client(_conn):
    """Initialize Jira client if enabled in config."""
    from local_agent.jira.client import build_jira_client
    config = get_jira_config(_conn)
    if not config or not config.get('enabled'):
        return None
    return build_jira_client(config['jira_url'], config['pat'])

def init_resources():
    # ... existing code ...
    jira_client = get_jira_client(conn)
    return vector_store, conn, gmail_service, docs_service, calendar_service, daemon, jira_client
```

##### `sync/daemon.py`
Option 1: Separate daemon for Jira  
Option 2: Extend existing daemon with multiple sync functions

**Recommendation:** Separate `JiraSyncDaemon` to isolate Jira-specific error handling and backoff logic from Gmail sync.

```python
# New jira/daemon.py
class JiraSyncDaemon(SyncDaemon):
    """Jira-specific sync daemon with API rate limit handling."""
    def __init__(self, jira_client, conn, sync_interval=1800):  # 30min default
        sync_fn = lambda: sync_jira_sprint(jira_client, board_id, conn)
        super().__init__(sync_fn, sync_interval)
```

##### `pages/tasks.py`
```python
# Add sprint card section
if jira_client and st.session_state.get('jira_enabled'):
    st.subheader("Active Sprint")
    sprint_issues = list_jira_sprint_issues(conn, sprint_id=active_sprint_id)
    for issue in sprint_issues:
        with st.container():
            st.markdown(f"**[{issue['issue_key']}]({issue['url']})** {issue['summary']}")
            st.caption(f"{issue['status']} • {issue['assignee']}")
```

#### Data Flow
```
┌──────────────────┐
│ JiraSyncDaemon   │ (30min interval)
└────────┬─────────┘
         │
         ├──> jira_client.boards(board_id).sprints(state='active')
         │    └──> Get active sprint ID
         │
         ├──> jira_client.sprint(sprint_id).issues()
         │    └──> Fetch sprint issues
         │
         └──> INSERT OR REPLACE INTO jira_issues (...)
              └──> SQLite persistence
              
┌──────────────────┐
│  pages/tasks.py  │
└────────┬─────────┘
         │
         └──> list_jira_sprint_issues(conn, sprint_id)
              └──> Render sprint cards with st.container()
```

---

### 2. GitHub Integration

#### Integration Points
- **Authentication:** PAT with Bearer token (similar to Jira pattern)
- **Storage:** New SQLite tables for repositories, pull requests, events
- **Sync:** New `GitHubSyncDaemon` for polling repos/PRs
- **UI:** New GitHub activity feed, PR tracking section

#### New Components

##### `src/local_agent/github/client.py`
```python
"""GitHub REST API client with PAT authentication."""
from github import Github  # PyGithub library

def build_github_client(pat: str) -> Github:
    """Build GitHub client with PAT authentication.
    
    Args:
        pat: Personal Access Token from GitHub
        
    Returns:
        Authenticated PyGithub client
    """
    return Github(pat)

def get_repo_pull_requests(client: Github, repo_full_name: str, state='open') -> list:
    """Fetch pull requests for a repository."""
    repo = client.get_repo(repo_full_name)
    return list(repo.get_pulls(state=state))
```

**Library:** `PyGithub` — Typed, well-documented, active maintenance  
**Confidence:** HIGH

##### `src/local_agent/github/sync.py`
```python
"""Sync GitHub repository and PR data to local SQLite."""

def sync_github_repos(github_client: Github, repo_names: list[str], 
                      conn: sqlite3.Connection) -> dict:
    """Sync monitored repositories and their PRs.
    
    Returns summary of synced items.
    """
    # For each monitored repo:
    #   - Fetch repo metadata
    #   - Fetch open PRs
    #   - INSERT OR REPLACE INTO github_repos, github_prs
    #   - Record activity events (new PRs, merged PRs, etc.)
```

##### Schema Migration (v5 → v6)
```python
# storage/database.py

if current_version < 6:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS github_config (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            pat TEXT,  -- Encrypted at rest
            enabled BOOLEAN DEFAULT 0
        );
        INSERT OR IGNORE INTO github_config (id) VALUES (1);
        
        CREATE TABLE IF NOT EXISTS github_repos (
            repo_full_name TEXT PRIMARY KEY,
            description TEXT,
            last_activity INTEGER,
            monitored BOOLEAN DEFAULT 1
        );
        
        CREATE TABLE IF NOT EXISTS github_prs (
            pr_id INTEGER PRIMARY KEY,
            repo_full_name TEXT NOT NULL,
            pr_number INTEGER NOT NULL,
            title TEXT NOT NULL,
            state TEXT NOT NULL,
            author TEXT,
            created_at INTEGER NOT NULL,
            updated_at INTEGER NOT NULL,
            merged_at INTEGER,
            url TEXT NOT NULL,
            ai_summary TEXT,  -- Generated summary
            FOREIGN KEY (repo_full_name) REFERENCES github_repos(repo_full_name)
        );
        CREATE INDEX IF NOT EXISTS idx_github_pr_state ON github_prs(state, updated_at DESC);
        
        CREATE TABLE IF NOT EXISTS github_activity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,  -- 'pr_opened', 'pr_merged', 'pr_closed'
            repo_full_name TEXT NOT NULL,
            pr_number INTEGER,
            title TEXT,
            created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
        );
        CREATE INDEX IF NOT EXISTS idx_github_activity_time ON github_activity(created_at DESC);
    """)
    conn.execute("PRAGMA user_version = 6")
    conn.commit()
```

##### Storage Models
```python
# storage/models.py

def get_github_config(conn: sqlite3.Connection) -> dict | None:
    """Get GitHub configuration (PAT, enabled)."""
    
def update_github_config(conn: sqlite3.Connection, pat: str, enabled: bool) -> None:
    """Update GitHub configuration."""
    
def add_monitored_repo(conn: sqlite3.Connection, repo_full_name: str) -> None:
    """Add repository to monitoring list."""
    
def list_github_prs(conn: sqlite3.Connection, state: str = 'open') -> list[dict]:
    """List pull requests with optional state filter."""
    
def get_github_activity(conn: sqlite3.Connection, limit: int = 20) -> list[dict]:
    """Get recent GitHub activity events."""
```

##### AI PR Summaries
```python
# github/summarize.py
"""Generate AI summaries for pull requests."""

def generate_pr_summary(pr_data: dict, ai_client: AnthropicVertex) -> str:
    """Generate concise summary of PR using Claude.
    
    Args:
        pr_data: PR metadata (title, description, changed files)
        ai_client: AnthropicVertex client
        
    Returns:
        2-3 sentence summary of PR purpose and impact
    """
```

#### Modified Components

##### `resources.py`
```python
@st.cache_resource
def get_github_client(_conn):
    """Initialize GitHub client if enabled in config."""
    from local_agent.github.client import build_github_client
    config = get_github_config(_conn)
    if not config or not config.get('enabled'):
        return None
    return build_github_client(config['pat'])
```

##### New Page: `pages/github.py`
```python
def github_page():
    """GitHub integration page with PR tracking and activity feed."""
    st.title("GitHub")
    
    # Activity feed
    st.subheader("Recent Activity")
    activity = get_github_activity(conn, limit=10)
    for event in activity:
        st.markdown(f"**{event['event_type']}** — {event['title']}")
    
    # Open PRs
    st.subheader("Open Pull Requests")
    prs = list_github_prs(conn, state='open')
    for pr in prs:
        with st.expander(f"#{pr['pr_number']} {pr['title']}"):
            st.write(pr['ai_summary'] or "Generating summary...")
            st.markdown(f"[View on GitHub]({pr['url']})")
```

#### Data Flow
```
┌───────────────────┐
│ GitHubSyncDaemon  │ (15min interval)
└────────┬──────────┘
         │
         ├──> github_client.get_repo(repo_name)
         │    └──> Fetch repo metadata
         │
         ├──> repo.get_pulls(state='open')
         │    └──> Fetch open PRs
         │
         ├──> For each new PR:
         │    └──> generate_pr_summary(pr_data, ai_client)
         │         └──> Store in github_prs.ai_summary
         │
         └──> Detect new/merged PRs
              └──> INSERT INTO github_activity (...)
```

---

### 3. Settings Page Overhaul

#### Integration Points
- **UI Pattern:** Multi-tab settings page with per-integration config sections
- **Storage:** New `user_preferences` table for app-wide settings
- **Security:** Credential encryption for PATs (Jira, GitHub)

#### New Components

##### Schema Migration (v6 → v7)
```python
# storage/database.py

if current_version < 7:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS user_preferences (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL,
            updated_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
        );
        
        -- Default preferences
        INSERT OR IGNORE INTO user_preferences (key, value) VALUES
            ('chat_personality', 'helpful'),
            ('sync_interval_minutes', '10'),
            ('theme', 'light');
    """)
    conn.execute("PRAGMA user_version = 7")
    conn.commit()
```

##### Storage Models
```python
# storage/models.py

def get_preference(conn: sqlite3.Connection, key: str) -> str | None:
    """Get user preference value."""
    
def set_preference(conn: sqlite3.Connection, key: str, value: str) -> None:
    """Set user preference value."""
    
def get_all_preferences(conn: sqlite3.Connection) -> dict:
    """Get all user preferences as dict."""
```

##### Credential Encryption
```python
# security/crypto.py
"""Simple credential encryption for PATs using cryptography library."""
from cryptography.fernet import Fernet
import os
from pathlib import Path

def get_encryption_key() -> bytes:
    """Load or generate encryption key stored in LOCAL_AGENT_DATA_DIR."""
    key_path = Path(os.getenv('LOCAL_AGENT_DATA_DIR')).expanduser() / 'secret.key'
    if not key_path.exists():
        key = Fernet.generate_key()
        key_path.write_bytes(key)
        key_path.chmod(0o600)  # Owner read/write only
        return key
    return key_path.read_bytes()

def encrypt_credential(plaintext: str) -> str:
    """Encrypt a credential (PAT) for storage."""
    f = Fernet(get_encryption_key())
    return f.encrypt(plaintext.encode()).decode()

def decrypt_credential(ciphertext: str) -> str:
    """Decrypt a credential (PAT) from storage."""
    f = Fernet(get_encryption_key())
    return f.decrypt(ciphertext.encode()).decode()
```

**Library:** `cryptography` — Industry-standard, actively maintained  
**Confidence:** HIGH

#### Modified Components

##### `pages/settings.py`
```python
def settings_page():
    """Multi-tab settings page with per-integration config."""
    st.title("Settings")
    
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "General", "Gmail", "Calendar", "Jira", "GitHub"
    ])
    
    with tab1:
        st.subheader("User Preferences")
        personality = st.selectbox(
            "Chat personality",
            ["helpful", "concise", "friendly"],
            index=["helpful", "concise", "friendly"].index(
                get_preference(conn, 'chat_personality') or 'helpful'
            )
        )
        if st.button("Save"):
            set_preference(conn, 'chat_personality', personality)
            st.success("Saved")
    
    with tab2:
        st.subheader("Gmail Sync")
        # Existing sync controls moved from root settings page
        
    with tab3:
        st.subheader("Google Calendar")
        # Calendar sync controls
        
    with tab4:
        st.subheader("Jira Cloud")
        jira_url = st.text_input("Jira URL", placeholder="https://your-domain.atlassian.net")
        jira_pat = st.text_input("Personal Access Token", type="password")
        board_id = st.number_input("Board ID", min_value=1)
        enabled = st.checkbox("Enable Jira integration")
        
        if st.button("Save Jira Config"):
            from local_agent.security.crypto import encrypt_credential
            encrypted_pat = encrypt_credential(jira_pat)
            update_jira_config(conn, jira_url, encrypted_pat, board_id, enabled)
            st.success("Jira config saved")
            st.cache_resource.clear()  # Invalidate cached jira_client
            st.rerun()
    
    with tab5:
        st.subheader("GitHub")
        github_pat = st.text_input("Personal Access Token", type="password")
        enabled = st.checkbox("Enable GitHub integration")
        
        # Monitored repos
        st.write("Monitored Repositories")
        new_repo = st.text_input("Add repo (owner/name)", key="new_repo")
        if st.button("Add Repository"):
            add_monitored_repo(conn, new_repo)
            st.success(f"Added {new_repo}")
        
        if st.button("Save GitHub Config"):
            from local_agent.security.crypto import encrypt_credential
            encrypted_pat = encrypt_credential(github_pat)
            update_github_config(conn, encrypted_pat, enabled)
            st.success("GitHub config saved")
            st.cache_resource.clear()
            st.rerun()
```

---

### 4. AI Scheduled Agents

#### Integration Points
- **Scheduler:** APScheduler BackgroundScheduler with ThreadPoolExecutor
- **Prompts:** Configurable scheduled prompts (daily summaries, weekly reports)
- **Notifications:** In-app notification system (toast-style alerts)
- **Storage:** New `scheduled_agents`, `agent_runs`, `notifications` tables

#### New Components

##### Schema Migration (v7 → v8)
```python
# storage/database.py

if current_version < 8:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS scheduled_agents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            prompt TEXT NOT NULL,
            schedule_cron TEXT NOT NULL,  -- '0 9 * * *' for 9am daily
            enabled BOOLEAN DEFAULT 1,
            created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now'))
        );
        
        CREATE TABLE IF NOT EXISTS agent_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id INTEGER NOT NULL,
            started_at INTEGER NOT NULL,
            completed_at INTEGER,
            status TEXT NOT NULL CHECK (status IN ('running', 'success', 'failed')),
            result_text TEXT,
            error TEXT,
            FOREIGN KEY (agent_id) REFERENCES scheduled_agents(id) ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_agent_runs_time ON agent_runs(started_at DESC);
        
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            message TEXT,
            source TEXT NOT NULL,  -- 'agent', 'sync', 'system'
            created_at INTEGER NOT NULL DEFAULT (strftime('%s', 'now')),
            read BOOLEAN DEFAULT 0
        );
        CREATE INDEX IF NOT EXISTS idx_notifications_unread ON notifications(read, created_at DESC);
        
        -- Default agent: Daily summary
        INSERT INTO scheduled_agents (name, prompt, schedule_cron) VALUES
            ('Daily Summary', 'Summarize my top priorities for today based on calendar and tasks', '0 9 * * *');
    """)
    conn.execute("PRAGMA user_version = 8")
    conn.commit()
```

##### Storage Models
```python
# storage/models.py

def create_scheduled_agent(conn: sqlite3.Connection, name: str, prompt: str, 
                          schedule_cron: str) -> int:
    """Create a new scheduled agent."""
    
def list_scheduled_agents(conn: sqlite3.Connection) -> list[dict]:
    """List all scheduled agents."""
    
def update_agent_enabled(conn: sqlite3.Connection, agent_id: int, enabled: bool) -> None:
    """Enable/disable a scheduled agent."""
    
def record_agent_run(conn: sqlite3.Connection, agent_id: int, status: str, 
                    result_text: str = None, error: str = None) -> int:
    """Record an agent run."""
    
def create_notification(conn: sqlite3.Connection, title: str, message: str, 
                       source: str = 'agent') -> int:
    """Create a new notification."""
    
def list_notifications(conn: sqlite3.Connection, unread_only: bool = False) -> list[dict]:
    """List notifications with optional unread filter."""
    
def mark_notification_read(conn: sqlite3.Connection, notification_id: int) -> None:
    """Mark notification as read."""
```

##### Agent Scheduler
```python
# agents/scheduler.py
"""Scheduled agent execution with APScheduler."""
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import structlog

logger = structlog.get_logger()

class AgentScheduler:
    def __init__(self, conn, ai_client, vector_store):
        self.conn = conn
        self.ai_client = ai_client
        self.vector_store = vector_store
        self.scheduler = BackgroundScheduler()
        
    def start(self):
        """Load scheduled agents from DB and start scheduler."""
        agents = list_scheduled_agents(self.conn)
        for agent in agents:
            if not agent['enabled']:
                continue
            
            self.scheduler.add_job(
                func=lambda: self._run_agent(agent['id'], agent['prompt']),
                trigger=CronTrigger.from_crontab(agent['schedule_cron']),
                id=f"agent_{agent['id']}",
                name=agent['name']
            )
        
        self.scheduler.start()
        logger.info("agent_scheduler_started", num_agents=len(agents))
    
    def _run_agent(self, agent_id: int, prompt: str):
        """Execute agent prompt and store result."""
        run_id = record_agent_run(self.conn, agent_id, status='running')
        
        try:
            # Execute query using existing query engine
            from local_agent.query.engine import run_query
            result = run_query(prompt, self.vector_store, self.conn, self.ai_client)
            
            # Store result
            record_agent_run(self.conn, agent_id, status='success', 
                           result_text=result['answer'])
            
            # Create notification
            agent = get_scheduled_agent(self.conn, agent_id)
            create_notification(
                self.conn,
                title=agent['name'],
                message=result['answer'][:200] + "...",
                source='agent'
            )
            
            logger.info("agent_run_success", agent_id=agent_id)
        except Exception as e:
            record_agent_run(self.conn, agent_id, status='failed', error=str(e))
            logger.error("agent_run_failed", agent_id=agent_id, error=str(e))
```

**Library:** `APScheduler` (BackgroundScheduler) — Industry-standard, thread-based, I/O-friendly  
**Confidence:** HIGH

##### Notification UI Component
```python
# ui/notifications.py
"""Notification toast component for Streamlit."""

def show_notifications(conn: sqlite3.Connection):
    """Display unread notifications as toasts."""
    notifications = list_notifications(conn, unread_only=True)
    for notif in notifications[:3]:  # Show max 3 at a time
        st.toast(f"**{notif['title']}** — {notif['message']}", icon="🔔")
        mark_notification_read(conn, notif['id'])
```

#### Modified Components

##### `resources.py`
```python
@st.cache_resource
def get_agent_scheduler(_conn, _ai_client, _vector_store):
    """Initialize and start agent scheduler (singleton)."""
    from local_agent.agents.scheduler import AgentScheduler
    scheduler = AgentScheduler(_conn, _ai_client, _vector_store)
    scheduler.start()
    return scheduler

def init_resources():
    # ... existing code ...
    
    # Initialize AI client for agents
    from anthropic import AnthropicVertex
    import os
    ai_client = AnthropicVertex(
        project_id=os.getenv("ANTHROPIC_VERTEX_PROJECT_ID"),
        region=os.getenv("CLOUD_ML_REGION", "us-east5"),
    )
    
    agent_scheduler = get_agent_scheduler(conn, ai_client, vector_store)
    
    return (vector_store, conn, gmail_service, docs_service, calendar_service, 
            daemon, jira_client, github_client, agent_scheduler)
```

##### `app.py`
```python
# Add notification display to main app
from local_agent.ui.notifications import show_notifications

# After page navigation, before pg.run()
show_notifications(conn)

pg.run()
```

##### New Settings Tab: Agents
```python
# pages/settings.py - add new tab

with tab6:
    st.subheader("Scheduled Agents")
    
    agents = list_scheduled_agents(conn)
    for agent in agents:
        with st.expander(agent['name']):
            st.write(f"**Prompt:** {agent['prompt']}")
            st.write(f"**Schedule:** {agent['schedule_cron']}")
            enabled = st.checkbox("Enabled", value=agent['enabled'], key=f"agent_{agent['id']}")
            if st.button("Update", key=f"update_{agent['id']}"):
                update_agent_enabled(conn, agent['id'], enabled)
                st.success("Updated")
    
    # Create new agent
    st.divider()
    st.write("**Create New Agent**")
    name = st.text_input("Agent Name")
    prompt = st.text_area("Prompt")
    schedule = st.text_input("Cron Schedule", placeholder="0 9 * * *")
    if st.button("Create Agent"):
        create_scheduled_agent(conn, name, prompt, schedule)
        st.success("Agent created. Restart app to activate.")
```

#### Data Flow
```
┌──────────────────────┐
│  AgentScheduler      │ (APScheduler BackgroundScheduler)
│  (ThreadPoolExecutor)│
└──────────┬───────────┘
           │
           ├──> Cron trigger fires (e.g., 9am daily)
           │
           ├──> _run_agent(agent_id, prompt)
           │    │
           │    ├──> run_query(prompt, vector_store, conn, ai_client)
           │    │    └──> Existing agentic query engine (Phase 1-2-3 loop)
           │    │
           │    ├──> record_agent_run(conn, status='success', result_text=...)
           │    │
           │    └──> create_notification(conn, title, message, source='agent')
           │
           └──> On next page render:
                └──> show_notifications(conn)
                     └──> st.toast() for unread notifications
```

---

### 5. Repo Cleanup & GitHub Publishing

#### Integration Points
- **Documentation:** README.md, LICENSE, CONTRIBUTING.md
- **Containerization:** Dockerfile, docker-compose.yml
- **CI/CD:** GitHub Actions for tests, linting
- **Project Structure:** Move scripts to `/scripts`, update imports

#### New Components

##### `Dockerfile`
```dockerfile
FROM python:3.13-slim

WORKDIR /app

# Install uv package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Copy dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --frozen

# Copy source code
COPY src/ ./src/

# Expose Streamlit port
EXPOSE 8501

# Run Streamlit app
CMD ["uv", "run", "streamlit", "run", "src/local_agent/app.py"]
```

##### `docker-compose.yml`
```yaml
version: '3.8'

services:
  local-agent:
    build: .
    ports:
      - "8501:8501"
    volumes:
      - ~/.local-agent/data:/root/.local-agent/data
      - ./credentials.json:/app/credentials.json
    environment:
      - LOCAL_AGENT_DATA_DIR=/root/.local-agent/data
      - GOOGLE_CLIENT_SECRETS_PATH=/app/credentials.json
      - ANTHROPIC_VERTEX_PROJECT_ID=${ANTHROPIC_VERTEX_PROJECT_ID}
      - CLOUD_ML_REGION=us-east5
```

##### `.github/workflows/ci.yml`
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
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          python-version: "3.13"
      - run: uv sync
      - run: uv run pytest tests/
      - run: uv run ruff check src/
```

##### `README.md`
```markdown
# Rosie — Local AI Agent for Google Workspace

Personal AI assistant that runs locally and continuously ingests email, meeting notes, and calendar events from Google Workspace, building a queryable knowledge base about what you and your small team are working on.

## Features
- 📧 Gmail/Docs/Calendar sync
- 💬 Agentic chat interface
- ✅ Task management with AI suggestions
- 📊 Jira sprint integration
- 🔀 GitHub PR tracking
- 🤖 Scheduled AI agents

## Quick Start
\`\`\`bash
# Clone repo
git clone https://github.com/jimdaga/local-agent.git
cd local-agent

# Install dependencies
uv sync

# Configure Google OAuth
# 1. Create OAuth client in GCP Console
# 2. Download credentials.json
# 3. Set up .env

# Run app
uv run streamlit run src/local_agent/app.py
\`\`\`

## Documentation
- [Setup Guide](docs/setup.md)
- [Architecture](docs/architecture.md)
- [Contributing](CONTRIBUTING.md)

## License
MIT
```

##### `LICENSE`
```
MIT License

Copyright (c) 2026 Jim DAgostino

Permission is hereby granted, free of charge...
```

##### `.gitignore` Updates
```gitignore
# Local data
.local-agent/
credentials.json
token.json
*.db
*.db-shm
*.db-wal

# Python
__pycache__/
*.pyc
.venv/
uv.lock

# IDE
.vscode/
.idea/

# Secrets
.env
secret.key
```

#### Modified Components

**Project Structure Cleanup:**
```
Before:
src/local_agent/
├── ... (all modules)
└── cli.py

After:
src/local_agent/
├── ... (all modules)
scripts/
├── cli.py (moved, update imports)
├── migrate_db.py
└── export_data.py
```

---

## Suggested Build Order (Dependency-Aware)

### Phase 1: Settings Infrastructure (CRITICAL PATH)
**Goal:** Build settings framework that other integrations depend on

1. **Schema migration for user_preferences** (v7)
2. **Credential encryption** (`security/crypto.py`)
3. **Settings page overhaul** (`pages/settings.py` with tabs)
4. **Storage models** for preferences, config (Jira, GitHub)

**Why first:** Jira and GitHub integrations need settings pages to configure PATs and URLs. Without settings infra, they can't be tested end-to-end.

**Dependencies:** None  
**Enables:** Jira integration, GitHub integration

---

### Phase 2: Jira Cloud Integration
**Goal:** Sprint cards on tasks page

1. **Schema migration for jira_config, jira_issues** (v5)
2. **Jira client** (`jira/client.py` with PAT auth)
3. **Jira sync** (`jira/sync.py`)
4. **JiraSyncDaemon** (`jira/daemon.py`)
5. **Storage models** (get/update jira config, list sprint issues)
6. **Settings tab** (Jira config page)
7. **Tasks page sprint cards** (`pages/tasks.py` modifications)
8. **Resources integration** (`resources.py` cached jira_client)

**Why second:** Simpler than GitHub (single board focus), validates PAT auth pattern for GitHub, demonstrates per-integration settings.

**Dependencies:** Settings infrastructure (Phase 1)  
**Enables:** Pattern for GitHub integration

---

### Phase 3: GitHub Integration
**Goal:** PR tracking with AI summaries

1. **Schema migration for github_config, github_repos, github_prs, github_activity** (v6)
2. **GitHub client** (`github/client.py` with PAT auth)
3. **GitHub sync** (`github/sync.py`)
4. **AI PR summaries** (`github/summarize.py`)
5. **GitHubSyncDaemon** (`github/daemon.py`)
6. **Storage models** (get/update github config, list PRs, activity)
7. **Settings tab** (GitHub config page with repo management)
8. **New GitHub page** (`pages/github.py` with activity feed, PR list)
9. **Resources integration** (`resources.py` cached github_client)

**Why third:** Builds on Jira's PAT auth pattern, adds AI summary capability, introduces activity feed pattern.

**Dependencies:** Settings infrastructure (Phase 1), Jira integration validates pattern (Phase 2)  
**Enables:** AI scheduled agents (uses AI client pattern)

---

### Phase 4: AI Scheduled Agents
**Goal:** Server-side scheduled prompts with notifications

1. **Schema migration for scheduled_agents, agent_runs, notifications** (v8)
2. **Agent scheduler** (`agents/scheduler.py` with APScheduler)
3. **Storage models** (CRUD for agents, runs, notifications)
4. **Notification UI component** (`ui/notifications.py`)
5. **Settings tab** (Agent management page)
6. **Resources integration** (`resources.py` cached agent_scheduler, AI client)
7. **App integration** (`app.py` notification display)

**Why fourth:** Depends on AI client pattern from GitHub, adds new scheduling infrastructure, requires notification system.

**Dependencies:** GitHub integration's AI client pattern (Phase 3)  
**Enables:** Autonomous agentic behavior

---

### Phase 5: Repo Cleanup & Publishing
**Goal:** GitHub-ready repository

1. **Documentation** (README.md, CONTRIBUTING.md, docs/)
2. **Containerization** (Dockerfile, docker-compose.yml)
3. **CI/CD** (.github/workflows/ci.yml)
4. **Project structure cleanup** (move scripts, update imports)
5. **License** (MIT LICENSE file)
6. **.gitignore updates** (security-focused)
7. **GitHub publish** (public repository)

**Why last:** Requires stable codebase, all features implemented, demonstrates working integrations in README.

**Dependencies:** All integrations complete (Phases 1-4)  
**Enables:** Public release, community contributions

---

## Data Flow: Complete v3.0 System

```
┌─────────────────────────────────────────────────────────────────┐
│                        STREAMLIT APP                            │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐       │
│  │   Home   │  │   Chat   │  │  Tasks   │  │ Calendar │       │
│  └──────────┘  └──────────┘  └────┬─────┘  └──────────┘       │
│                                    │                             │
│                           ┌────────┴─────────┐                  │
│                           │  Jira Sprint     │                  │
│                           │  Cards           │                  │
│                           └──────────────────┘                  │
│  ┌──────────┐  ┌──────────────────────────────────────┐       │
│  │ GitHub   │  │         Settings (Tabs)              │       │
│  │ Page     │  │ General│Gmail│Calendar│Jira│GitHub│  │       │
│  └──────────┘  └──────────────────────────────────────┘       │
└─────────────────────────────────────────────────────────────────┘
                            ▲
                            │ (reads from SQLite, ChromaDB)
                            │
┌───────────────────────────┴─────────────────────────────────────┐
│                      CACHED RESOURCES                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │ VectorStore │  │   SQLite    │  │ API Clients │            │
│  │  (ChromaDB) │  │   (v4→v8)   │  │ (Gmail,Docs)│            │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐            │
│  │ Jira Client │  │GitHub Client│  │  AI Client  │            │
│  │  (PAT auth) │  │  (PAT auth) │  │(Anthropic)  │            │
│  └─────────────┘  └─────────────┘  └─────────────┘            │
└─────────────────────────────────────────────────────────────────┘
                            ▲
                            │ (writes to SQLite, ChromaDB)
                            │
┌───────────────────────────┴─────────────────────────────────────┐
│                    BACKGROUND THREADS                           │
│  ┌─────────────────────┐  ┌─────────────────────┐             │
│  │   SyncDaemon        │  │  JiraSyncDaemon     │             │
│  │  (Gmail/Calendar)   │  │  (Sprint data)      │             │
│  │  10min interval     │  │  30min interval     │             │
│  └─────────────────────┘  └─────────────────────┘             │
│  ┌─────────────────────┐  ┌─────────────────────┐             │
│  │ GitHubSyncDaemon    │  │  AgentScheduler     │             │
│  │  (Repos/PRs)        │  │  (APScheduler)      │             │
│  │  15min interval     │  │  Cron triggers      │             │
│  └─────────────────────┘  └─────────────────────┘             │
└─────────────────────────────────────────────────────────────────┘
```

## Security Considerations

### Credential Storage
- **Google OAuth:** Refresh token in `token.json` (existing, file permissions 0o600)
- **Jira PAT:** Encrypted with Fernet in `jira_config.pat` column
- **GitHub PAT:** Encrypted with Fernet in `github_config.pat` column
- **Encryption key:** Stored in `~/.local-agent/data/secret.key` (0o600 permissions)

**Rationale:** PATs are long-lived credentials that require encryption at rest. Google OAuth refresh tokens are already handled by google-auth library's token.json pattern. Fernet (symmetric encryption from `cryptography` library) provides authenticated encryption suitable for local credential storage.

### API Rate Limits
- **Jira Cloud:** 10 requests/second/IP (handled by JiraSyncDaemon backoff)
- **GitHub API:** 5000 requests/hour for authenticated (monitored in sync logic)
- **Gmail API:** 250 quota units/user/second (existing SyncDaemon backoff)

### Data Privacy
- **All data stored locally:** SQLite (emails, tasks, Jira issues, GitHub PRs) + ChromaDB (embeddings)
- **Cloud AI:** Claude API processes data for summaries/queries (existing pattern)
- **No external analytics:** No telemetry, tracking, or third-party data sharing

## Scalability Considerations

| Concern | At 10 Users (Today) | At 50 Repos (v3.0) | At 100 Agents |
|---------|---------------------|-------------------|---------------|
| SQLite write contention | Low (WAL mode) | Medium (3 sync daemons) | Medium (APScheduler threads) |
| Memory (Streamlit) | 200-300MB | 300-400MB (cached clients) | 400-500MB (scheduler + embeddings) |
| Background threads | 2 (SyncDaemon, calendar) | 5 (Gmail, Calendar, Jira, GitHub, Agents) | 10+ (APScheduler ThreadPoolExecutor) |
| Disk usage | 50MB (emails, vectors) | 100-150MB (+ Jira/GitHub data) | 150-200MB (+ agent run history) |

**Bottlenecks:**
- **SQLite writes:** Multiple daemons writing concurrently → use `busy_timeout=5000` (existing)
- **AI API costs:** Scheduled agents multiply API calls → budget monitoring needed
- **ChromaDB query time:** Large vector DBs slow down → consider periodic pruning

**Mitigation:**
- Keep sync intervals reasonable (10-30min, not 1min)
- Limit scheduled agents to 5-10 max
- Implement agent run history pruning (keep last 30 days)

## Architectural Patterns Summary

### 1. Schema Migration Pattern (PRAGMA user_version)
```python
current_version = conn.execute("PRAGMA user_version").fetchone()[0]
if current_version < N:
    conn.executescript("""...""")
    conn.execute("PRAGMA user_version = N")
    conn.commit()
```

### 2. Cached Resource Pattern
```python
@st.cache_resource
def get_X_client(_conn):
    config = get_X_config(_conn)
    if not config or not config.get('enabled'):
        return None
    return build_X_client(config['pat'])
```

### 3. Daemon Pattern (Background Sync)
```python
class XSyncDaemon(SyncDaemon):
    def __init__(self, client, conn, sync_interval=1800):
        sync_fn = lambda: sync_X_data(client, conn)
        super().__init__(sync_fn, sync_interval)
```

### 4. Per-Integration Settings Pattern
```python
CREATE TABLE IF NOT EXISTS X_config (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    pat TEXT,  -- Encrypted
    enabled BOOLEAN DEFAULT 0
);
```

### 5. Notification Pattern
```python
# Create notification
create_notification(conn, title="Agent Complete", message=result, source='agent')

# Display in UI
show_notifications(conn)  # st.toast() for unread
```

## Integration Testing Strategy

### Phase 1: Settings Infrastructure
- ✅ Encrypt/decrypt PAT roundtrip
- ✅ Save/load preferences from SQLite
- ✅ Settings page tab navigation

### Phase 2: Jira Integration
- ✅ PAT auth with test Jira instance
- ✅ Fetch active sprint data
- ✅ Sync sprint issues to SQLite
- ✅ Render sprint cards in tasks page

### Phase 3: GitHub Integration
- ✅ PAT auth with test repo
- ✅ Fetch PRs and generate AI summaries
- ✅ Sync PR data to SQLite
- ✅ Display activity feed

### Phase 4: AI Scheduled Agents
- ✅ Create agent with cron schedule
- ✅ Agent runs on schedule (verify cron trigger)
- ✅ Notification created and displayed

### Phase 5: Repo Cleanup
- ✅ Dockerfile builds and runs
- ✅ CI workflow passes
- ✅ README instructions work for fresh clone

## Open Questions & Risks

### Open Questions
1. **Multi-board Jira support?** — Start with single board, add board selector later
2. **GitHub webhook vs polling?** — Polling for v3.0 (simpler), webhooks for v4.0
3. **Agent prompt versioning?** — Store in DB as TEXT, manual edit in UI for v3.0
4. **Notification persistence?** — Keep 30 days, auto-prune older

### Risks
1. **PAT expiration handling** — Jira/GitHub PATs expire, need UI warning when API calls fail with 401
2. **APScheduler thread count** — Default 10 threads may be insufficient for 20+ agents, make configurable
3. **SQLite write contention** — 5 concurrent daemons may hit busy_timeout, monitor logs
4. **AI API costs** — Scheduled agents multiply costs, add budget alerts in settings

## Sources

- [Jira Cloud REST API Sprint Endpoints](https://developer.atlassian.com/cloud/jira/software/rest/api-group-sprint/)
- [Jira Python PAT Authentication](https://support.atlassian.com/jira/kb/how-to-create-jira-issues-using-python-script-with-pat-personal-access-token-as-the-authentication-mechanism/)
- [GitHub REST API Pull Requests](https://docs.github.com/en/rest/pulls/pulls)
- [GitHub REST API Authentication](https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api)
- [PyGithub Library](https://pypi.org/project/PyGithub/)
- [jira-python Library Comparison](https://community.atlassian.com/forums/Jira-questions/JIra-Best-API-Library/qaq-p/1807695)
- [APScheduler Background Scheduler](https://apscheduler.readthedocs.io/en/3.x/modules/schedulers/background.html)
- [Streamlit ASGI Integration (v1.55.0)](https://discuss.streamlit.io/t/how-to-run-a-background-task-in-streamlit-and-notify-the-ui-when-it-finishes/95033)
- [APScheduler ThreadPoolExecutor Guide](https://betterstack.com/community/guides/scaling-python/apscheduler-scheduled-tasks/)
