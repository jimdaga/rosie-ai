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
from local_agent.theme import get_theme_css

_ASSETS_DIR = Path(__file__).parent / "assets"

# Page config must be first Streamlit command
st.set_page_config(
    page_title="Rosie",
    page_icon=str(_ASSETS_DIR / "rosie.webp"),
    layout="wide",
    initial_sidebar_state="expanded"
)

from local_agent.resources import init_resources, get_user_info

# Initialize shared resources (cached, only runs once)
vector_store, conn, gmail_service, docs_service, calendar_service, daemon = init_resources()
st.session_state['_calendar_service'] = calendar_service
st.session_state['calendar_available'] = calendar_service is not None

# Fetch and cache user profile
user_info = get_user_info()
st.session_state['_user_info'] = user_info

# Import page functions
from local_agent.pages.home import home_page
from local_agent.pages.chat import chat_page
from local_agent.pages.tasks import tasks_page
from local_agent.pages.calendar import calendar_page
from local_agent.pages.settings import settings_page

# Sidebar branding — PNG logo
import base64 as _b64
_logo_b64 = _b64.b64encode((_ASSETS_DIR / "rosie_logo.png").read_bytes()).decode()
st.sidebar.markdown(
    f'<div class="brand-logo">'
    f'<img src="data:image/png;base64,{_logo_b64}" alt="Rosie">'
    f'</div>',
    unsafe_allow_html=True,
)

# Rosie mascot pinned to bottom-right of page
import base64
_rosie_b64 = base64.b64encode((_ASSETS_DIR / "rosie.webp").read_bytes()).decode()
st.markdown(
    f'<div class="rosie-mascot">'
    f'<img src="data:image/webp;base64,{_rosie_b64}" width="70">'
    f'</div>',
    unsafe_allow_html=True,
)

# User profile in sidebar (above Settings)
if user_info.get('given_name'):
    from datetime import datetime as _dt
    _hour = _dt.now().hour
    if _hour < 12:
        _time_greeting = "Good morning"
    elif _hour < 17:
        _time_greeting = "Good afternoon"
    else:
        _time_greeting = "Good evening"
    _name = user_info['given_name']
    _photo_url = user_info.get('picture', '')
    if _photo_url:
        st.sidebar.markdown(
            f'<div style="display:flex; align-items:center; gap:0.6rem; padding:0.5rem 0;">'
            f'<img src="{_photo_url}" width="32" height="32" '
            f'style="border-radius:50%; border:2px solid rgba(59,107,165,0.6);">'
            f'<span style="font-size:0.9rem;">{_time_greeting}, {_name}!</span>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.sidebar.markdown(f"{_time_greeting}, {_name}!")

# Inject centralized theme CSS
st.markdown(get_theme_css(), unsafe_allow_html=True)

# Define pages with sections (Settings at bottom in its own section)
dashboard_pg = st.Page(home_page, title="Dashboard", icon=":material/dashboard:", default=True)
chat_pg = st.Page(chat_page, title="Chat", icon=":material/chat:")
tasks_pg = st.Page(tasks_page, title="Tasks", icon=":material/task_alt:")
calendar_pg = st.Page(calendar_page, title="Calendar", icon=":material/calendar_month:")
settings_pg = st.Page(settings_page, title="Settings", icon=":material/settings:")

pages = {
    "": [dashboard_pg, chat_pg, tasks_pg, calendar_pg],
    "System": [settings_pg],
}

# Store page references for st.switch_page in other modules
st.session_state["_page_chat"] = chat_pg
st.session_state["_page_tasks"] = tasks_pg
st.session_state["_page_calendar"] = calendar_pg

pg = st.navigation(pages, position="sidebar")
pg.run()
