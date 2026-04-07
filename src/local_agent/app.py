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

# Sidebar branding — generate light + dark logo variants
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
import base64

try:
    _font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 42)
except (OSError, IOError):
    _font = ImageFont.load_default(size=42)


def _make_logo(text_color):
    logo = Image.new("RGBA", (200, 52), (0, 0, 0, 0))
    ImageDraw.Draw(logo).text((4, 2), "Rosie", fill=text_color, font=_font)
    buf = BytesIO()
    logo.save(buf, format="PNG")
    return buf.getvalue()


def _make_icon(text_color):
    icon = Image.new("RGBA", (48, 48), (0, 0, 0, 0))
    ImageDraw.Draw(icon).text((8, 0), "R", fill=text_color, font=_font)
    buf = BytesIO()
    icon.save(buf, format="PNG")
    return buf.getvalue()


# Detect theme — check explicit setting, then background color hint
_theme_base = st.get_option("theme.base")
_bg_color = st.get_option("theme.backgroundColor")
if _theme_base == "dark":
    _is_dark = True
elif _theme_base == "light":
    _is_dark = False
elif _bg_color and _bg_color.lower() not in ("#ffffff", "#fff", "white"):
    _is_dark = True
else:
    _is_dark = False
_text_color = (240, 240, 240) if _is_dark else (10, 10, 10)
st.logo(_make_logo(_text_color), icon_image=_make_icon(_text_color), size="large")

# Rosie mascot pinned to bottom-right of page
import base64
_rosie_b64 = base64.b64encode((_ASSETS_DIR / "rosie.webp").read_bytes()).decode()
st.markdown(
    f'<div style="position:fixed; bottom:0.5rem; right:0.5rem; z-index:1; pointer-events:none;">'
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
            f'style="border-radius:50%; border:2px solid rgba(74,144,217,0.6);">'
            f'<span style="font-size:0.9rem;">{_time_greeting}, {_name}!</span>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.sidebar.markdown(f"{_time_greeting}, {_name}!")

# CSS: layout fixes
st.markdown("""
<style>
/* --- Sidebar logo sizing + top padding --- */
[data-testid="stSidebarHeader"] {
    padding-top: 1.25rem;
    padding-bottom: 0.75rem;
}
[data-testid="stSidebarLogo"] {
    height: 44px !important;
    width: auto !important;
}

/* --- Reduce whitespace above main content --- */
.stMainBlockContainer {
    max-width: 100% !important;
    padding-top: 1rem !important;
    padding-left: 2rem;
    padding-right: 2rem;
}
[data-testid="stHeader"] {
    height: 2.5rem;
}

/* --- Sidebar: logo divider + Settings pinned to bottom --- */
[data-testid="stSidebarHeader"] {
    border-bottom: 1px solid rgba(49, 51, 63, 0.15);
    padding-bottom: 0.75rem;
}
[data-testid="stSidebarContent"] {
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
}
[data-testid="stSidebarNav"] {
    flex: 1;
    display: flex;
    flex-direction: column;
    min-height: 0;
}
[data-testid="stSidebarNavItems"] {
    flex: 1;
    display: flex;
    flex-direction: column;
}
[data-testid="stSidebarNavItems"] > div:last-child {
    margin-top: auto;
    border-top: 1px solid rgba(49, 51, 63, 0.15);
    padding-top: 0.5rem;
    padding-bottom: 0.5rem;
}
[data-testid="stSidebarNavItems"] > div:last-child > header {
    display: none;
}
[data-testid="stSidebarUserContent"] {
    flex-shrink: 0;
    padding: 0.5rem 1rem 1.5rem;
    border-top: 1px solid rgba(49, 51, 63, 0.15);
}

/* --- Tighter card padding --- */
[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] > div > div {
    padding-top: 0.5rem;
    padding-bottom: 0.5rem;
}

/* --- Suggestion chip buttons: smaller, rounded pill style (theme-aware) --- */
button[data-testid="stBaseButton-secondary"][kind="secondary"] {
    font-size: 0.78rem;
    padding: 0.3rem 0.5rem;
    border-radius: 1rem;
    border: 1px solid var(--secondary-background-color);
    color: var(--text-color);
    background: var(--secondary-background-color);
    line-height: 1.3;
    opacity: 0.8;
}
button[data-testid="stBaseButton-secondary"][kind="secondary"]:hover {
    opacity: 1;
    border-color: var(--text-color);
}
</style>
""", unsafe_allow_html=True)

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
