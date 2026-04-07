"""Shared cached resources for all pages. Import from here, not app.py."""
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from local_agent.embeddings.vectorstore import VectorStore
from local_agent.sync.daemon import SyncDaemon
from local_agent.storage.database import get_db_connection, init_schema
from local_agent.auth.oauth import get_credentials, check_calendar_scope
from local_agent.gmail.client import build_gmail_service
from local_agent.gmail.sync import sync_messages
from local_agent.gdocs.client import build_docs_service
from local_agent.calendar.client import build_calendar_service
from local_agent.indexing.orchestrator import run_indexing


@st.cache_resource
def get_vector_store():
    """Initialize VectorStore as cached resource."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    chroma_path = str(data_dir / 'chroma_db')
    return VectorStore(persist_path=chroma_path)


@st.cache_resource
def get_services():
    """Initialize DB connection, Gmail/Docs/Calendar services as cached resources."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    token_path = data_dir / 'token.json'
    db_path = data_dir / 'emails.db'

    creds = get_credentials(secrets_path, token_path)
    gmail_service = build_gmail_service(creds)
    docs_service = build_docs_service(creds)

    # Build calendar service only if scope is available
    calendar_service = None
    if check_calendar_scope(creds):
        calendar_service = build_calendar_service(creds)

    conn = get_db_connection(db_path)
    init_schema(conn)
    return conn, gmail_service, docs_service, calendar_service


@st.cache_resource
def get_sync_daemon(_vector_store, _conn, _gmail_service, _docs_service, _calendar_service):
    """Initialize and start sync daemon (singleton across reruns)."""
    def do_sync():
        count = sync_messages(_gmail_service, _conn)
        if count > 0:
            run_indexing(_conn, _gmail_service, _docs_service, _vector_store)

        # Calendar sync if available
        if _calendar_service is not None:
            from local_agent.calendar.sync import sync_calendar_events
            sync_calendar_events(_calendar_service, _vector_store, _conn)

    daemon = SyncDaemon(sync_fn=do_sync, sync_interval=600)
    daemon.start()
    return daemon


def init_resources():
    """Initialize all shared resources. Call once from app.py."""
    vector_store = get_vector_store()
    conn, gmail_service, docs_service, calendar_service = get_services()
    daemon = get_sync_daemon(vector_store, conn, gmail_service, docs_service, calendar_service)
    return vector_store, conn, gmail_service, docs_service, calendar_service, daemon
