"""Streamlit web chat UI for Rosie - Multi-page entrypoint."""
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

from local_agent.resources import init_resources

# Initialize shared resources (cached, only runs once)
vector_store, conn, gmail_service, docs_service, daemon = init_resources()

# Import page functions
from local_agent.pages.home import home_page
from local_agent.pages.chat import chat_page
from local_agent.pages.tasks import tasks_page
from local_agent.pages.settings import settings_page

# Define pages and navigation
chat_pg = st.Page(chat_page, title="Chat", icon=":material/chat:")
tasks_pg = st.Page(tasks_page, title="Tasks", icon=":material/task_alt:")
pages = [
    st.Page(home_page, title="Home", icon=":material/home:", default=True),
    chat_pg,
    tasks_pg,
    st.Page(settings_page, title="Settings", icon=":material/settings:"),
]

# Store page references for st.switch_page in other modules
st.session_state["_page_chat"] = chat_pg
st.session_state["_page_tasks"] = tasks_pg

pg = st.navigation(pages, position="sidebar")
pg.run()
