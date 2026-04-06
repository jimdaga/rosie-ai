"""Streamlit web chat UI for Rosie."""
import os
import warnings
import logging
from pathlib import Path

# Suppress torchvision import warnings from transformers library (used by sentence-transformers)
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
warnings.filterwarnings("ignore", message=".*torchvision.*")
logging.getLogger("transformers").setLevel(logging.ERROR)
# Suppress Streamlit's file watcher tracebacks for modules with missing optional deps
logging.getLogger("streamlit.watcher.local_sources_watcher").setLevel(logging.ERROR)

import streamlit as st

_ASSETS_DIR = Path(__file__).parent / "assets"

# Page config must be first Streamlit command
st.set_page_config(
    page_title="Rosie",
    page_icon=str(_ASSETS_DIR / "rosie.webp"),
    layout="centered",
    initial_sidebar_state="expanded"
)

import time
from datetime import datetime, timedelta
from dotenv import load_dotenv
import humanize
import structlog

logger = structlog.get_logger()
from local_agent.query import QueryEngine
from local_agent.embeddings.vectorstore import VectorStore
from local_agent.sync.daemon import SyncDaemon
from local_agent.storage.database import get_db_connection, init_schema
from local_agent.storage.models import get_sync_state, update_sync_state
from local_agent.auth.oauth import get_credentials
from local_agent.gmail.client import build_gmail_service
from local_agent.gmail.sync import sync_messages
from local_agent.gdocs.client import build_docs_service
from local_agent.indexing.orchestrator import run_indexing


@st.cache_resource
def get_engine():
    """Initialize QueryEngine and VectorStore as cached resources."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    chroma_path = str(data_dir / 'chroma_db')
    vector_store = VectorStore(persist_path=chroma_path)
    return QueryEngine(vector_store=vector_store), vector_store


@st.cache_resource
def get_services():
    """Initialize DB connection, Gmail/Docs services as cached resources."""
    load_dotenv()
    data_dir = Path(os.getenv('LOCAL_AGENT_DATA_DIR', '~/.local-agent/data')).expanduser()
    secrets_path = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))
    token_path = data_dir / 'token.json'
    db_path = data_dir / 'emails.db'

    creds = get_credentials(secrets_path, token_path)
    gmail_service = build_gmail_service(creds)
    docs_service = build_docs_service(creds)
    conn = get_db_connection(db_path)
    init_schema(conn)
    return conn, gmail_service, docs_service


@st.cache_resource
def get_sync_daemon(_vector_store, _conn, _gmail_service, _docs_service):
    """Initialize and start sync daemon (singleton across reruns)."""
    def do_sync():
        sync_messages(_gmail_service, _conn)
        run_indexing(_conn, _gmail_service, _docs_service, _vector_store)
        update_sync_state(_conn, int(time.time()), "")

    daemon = SyncDaemon(sync_fn=do_sync, sync_interval=300)
    daemon.start()
    return daemon


# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Main heading
st.title("Rosie")

# Get engine and vector store
engine, vector_store = get_engine()

# Initialize services and start daemon
conn, gmail_service, docs_service = get_services()
daemon = get_sync_daemon(vector_store, conn, gmail_service, docs_service)

# Sidebar
with st.sidebar:
    st.header("Knowledge Base")
    chunk_count = vector_store.count()
    st.metric("Indexed Chunks", chunk_count)

    # Freshness indicator
    sync_state = get_sync_state(conn)
    if sync_state['last_synced_at']:
        last_sync = datetime.fromtimestamp(sync_state['last_synced_at'])
        st.caption(f"Last synced: {humanize.naturaltime(last_sync)}")
    else:
        st.caption("Last synced: Never")

    # Sync button with in-progress check
    if st.button("Sync Now"):
        if daemon.is_sync_in_progress():
            st.warning("Sync already in progress")
        else:
            with st.spinner("Syncing..."):
                try:
                    sync_messages(gmail_service, conn)
                    result = run_indexing(conn, gmail_service, docs_service, vector_store)
                    update_sync_state(conn, int(time.time()), "")
                    st.success(f"Indexed {result['email_chunks']} email + {result['doc_chunks']} doc chunks. Last synced: a few seconds ago")
                    st.cache_resource.clear()
                    st.rerun()
                except Exception as e:
                    st.error(f"Sync failed: {e}")

    # Rosie pinned to bottom-right of sidebar
    _rosie_b64 = __import__('base64').b64encode((_ASSETS_DIR / 'rosie.webp').read_bytes()).decode()
    st.markdown(
        f'<div style="position:fixed; bottom:0.5rem; right:0.5rem; z-index:1; pointer-events:none;">'
        f'<img src="data:image/webp;base64,{_rosie_b64}" width="70">'
        f'</div>',
        unsafe_allow_html=True,
    )

# Stale warning banner
if sync_state['last_synced_at']:
    last_sync = datetime.fromtimestamp(sync_state['last_synced_at'])
    time_since_sync = datetime.now() - last_sync
    if time_since_sync > timedelta(minutes=10):
        st.warning(
            f"Data may be stale. Last sync was {humanize.naturaltime(last_sync)}. "
            "Click \"Sync Now\" in the sidebar to refresh.",
            icon="\u26a0\ufe0f"
        )

# Empty knowledge base guard
if chunk_count == 0:
    st.info('No indexed data found. Run "local-agent index" from your terminal to build the knowledge base.')
else:
    # Display chat history
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    # Chat input and response
    if prompt := st.chat_input("Ask about your team's work..."):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            try:
                response_text = st.write_stream(engine.query(prompt))
                st.session_state.messages.append({"role": "assistant", "content": response_text})
            except Exception as e:
                logger.error("chat_query_failed", error=str(e), error_type=type(e).__name__)
                st.error(f"Something went wrong: {e}")

    # Sync conversation history to engine
    engine.conversation_history = [
        (st.session_state.messages[i]["content"], st.session_state.messages[i+1]["content"])
        for i in range(0, len(st.session_state.messages) - 1, 2)
    ]
