"""Shared cached resources for all pages. Import from here, not app.py."""
import asyncio
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from local_agent.embeddings.vectorstore import VectorStore
from local_agent.storage.database import get_db_connection, init_schema
from local_agent.auth.oauth import get_credentials, check_calendar_scope, get_user_profile
from local_agent.calendar.client import build_calendar_service
from local_agent.mcp_layer.client import MCPClientManager
from local_agent.mcp_layer.config import load_mcp_config


@st.cache_resource
def get_vector_store():
    """Initialize VectorStore as cached resource."""
    load_dotenv()
    data_dir = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()
    chroma_path = str(data_dir / 'chroma_db')
    return VectorStore(persist_path=chroma_path)


@st.cache_resource
def get_services():
    """Initialize DB connection and Calendar service as cached resources."""
    load_dotenv()
    data_dir = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    token_path = data_dir / 'token.json'
    db_path = data_dir / 'emails.db'

    creds = get_credentials(secrets_path, token_path)

    # Build calendar service only if scope is available
    calendar_service = None
    if check_calendar_scope(creds):
        calendar_service = build_calendar_service(creds)

    conn = get_db_connection(db_path)
    init_schema(conn)
    return conn, calendar_service


@st.cache_resource
def get_user_info():
    """Fetch and cache Google user profile (name, photo URL)."""
    load_dotenv()
    data_dir = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    token_path = data_dir / 'token.json'
    creds = get_credentials(secrets_path, token_path)
    return get_user_profile(creds)


@st.cache_resource
def get_mcp_client(_conn, _vector_store):
    """Create MCPClientManager and connect to configured servers.

    Returns (client, loop) — the loop must be reused for all MCP calls
    because the client sessions are bound to it.
    """
    config = load_mcp_config()
    client = MCPClientManager()
    loop = asyncio.new_event_loop()
    loop.run_until_complete(client.connect(config))
    return client, loop


def init_resources():
    """Initialize all shared resources. Call once from app.py."""
    vector_store = get_vector_store()
    conn, calendar_service = get_services()
    mcp_client, mcp_loop = get_mcp_client(conn, vector_store)
    return vector_store, conn, calendar_service, mcp_client, mcp_loop
