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
from dotenv import load_dotenv

load_dotenv()

_ASSETS_DIR = Path(__file__).parent / "assets"
_DATA_DIR = Path(os.getenv('ROSIE_DATA_DIR', os.getenv('LOCAL_AGENT_DATA_DIR', '~/.rosie/data'))).expanduser()
_TOKEN_PATH = _DATA_DIR / 'token.json'
_SECRETS_PATH = Path(os.getenv('GOOGLE_CLIENT_SECRETS_PATH', 'credentials.json'))

# Page config must be first Streamlit command
st.set_page_config(
    page_title="Rosie",
    page_icon=str(_ASSETS_DIR / "rosie.webp"),
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inject theme CSS early (login page needs it too)
st.markdown(get_theme_css(), unsafe_allow_html=True)


def _render_login_page():
    """Render a branded login page with Google sign-in."""
    import base64

    # Hide sidebar on login page
    st.markdown(
        "<style>"
        "[data-testid='stSidebar'] { display: none; }"
        "[data-testid='stSidebarCollapsedControl'] { display: none; }"
        "</style>",
        unsafe_allow_html=True
    )

    # Centered login card
    _spacer_top, col_center, _spacer_bot = st.columns([1, 2, 1])
    with col_center:
        st.markdown("<div style='height: 8vh;'></div>", unsafe_allow_html=True)

        # Logo
        logo_b64 = base64.b64encode((_ASSETS_DIR / "rosie_logo.png").read_bytes()).decode()
        st.markdown(
            f"<div style='text-align: center; margin-bottom: 1.5rem;'>"
            f"<img src='data:image/png;base64,{logo_b64}' height='80' alt='Rosie'>"
            f"</div>",
            unsafe_allow_html=True
        )

        st.markdown(
            "<h2 style='text-align: center; margin-bottom: 0.25rem;'>Welcome to Rosie</h2>",
            unsafe_allow_html=True
        )
        st.markdown(
            "<p style='text-align: center; opacity: 0.5; margin-bottom: 2rem;'>"
            "Your AI work assistant for emails, meetings, and tasks</p>",
            unsafe_allow_html=True
        )

        # Google sign-in button
        with st.container(border=True):
            st.markdown(
                "<p style='text-align: center; font-size: 0.85rem; opacity: 0.6; margin-bottom: 0.75rem;'>"
                "Sign in with your Google Workspace account to get started.</p>",
                unsafe_allow_html=True
            )

            _btn_l, btn_center, _btn_r = st.columns([1, 2, 1])
            with btn_center:
                if st.button(
                    ":material/login: Sign in with Google",
                    use_container_width=True,
                    type="primary",
                    key="google_signin_btn"
                ):
                    _do_google_login()

            st.markdown(
                "<p style='text-align: center; font-size: 0.75rem; opacity: 0.35; margin-top: 1rem;'>"
                "Rosie accesses Gmail, Calendar, and Docs in read-only mode.<br>"
                "Your data stays on this machine.</p>",
                unsafe_allow_html=True
            )

        # Missing credentials warning
        if not _SECRETS_PATH.exists():
            st.error(
                "OAuth client secrets not found. "
                f"Place your `credentials.json` at `{_SECRETS_PATH}` "
                "(download from GCP Console → APIs & Services → Credentials)."
            )


def _do_google_login():
    """Trigger the Google OAuth browser flow."""
    try:
        from local_agent.auth.oauth import get_credentials
        get_credentials(_SECRETS_PATH, _TOKEN_PATH)
        st.cache_resource.clear()
        st.rerun()
    except FileNotFoundError as e:
        st.error(str(e))
    except Exception as e:
        st.error(f"Authentication failed: {e}")


def _handle_logout():
    """Clear credentials and cached resources, return to login."""
    from local_agent.auth.oauth import clear_credentials
    clear_credentials(_TOKEN_PATH)
    st.cache_resource.clear()
    st.session_state.clear()
    st.rerun()


# --- Auth gate ---
from local_agent.auth.oauth import has_valid_credentials

if not has_valid_credentials(_TOKEN_PATH):
    _render_login_page()
    st.stop()

# --- Authenticated app below ---
from local_agent.resources import init_resources, get_user_info

# Initialize shared resources (cached, only runs once)
vector_store, conn, calendar_service, mcp_client, mcp_loop = init_resources()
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

# Rosie mascot pinned to bottom-right of page
import base64
_rosie_b64 = base64.b64encode((_ASSETS_DIR / "rosie.webp").read_bytes()).decode()
st.markdown(
    f'<div class="rosie-mascot">'
    f'<img src="data:image/webp;base64,{_rosie_b64}" width="70">'
    f'</div>',
    unsafe_allow_html=True,
)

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

# Sidebar user content: greeting + logout + logo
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
            f'<div class="user-greeting">'
            f'<img src="{_photo_url}" width="32" height="32" '
            f'style="border-radius:50%; border:2px solid rgba(59,107,165,0.6);">'
            f'<span>{_time_greeting}, {_name}!</span>'
            f'</div>',
            unsafe_allow_html=True
        )
    else:
        st.sidebar.markdown(
            f'<div class="user-greeting"><span>{_time_greeting}, {_name}!</span></div>',
            unsafe_allow_html=True,
        )

# Logout button in sidebar (above logo)
if st.sidebar.button(":material/logout: Sign out", key="logout_btn", use_container_width=True, type="tertiary"):
    _handle_logout()

import base64 as _b64
_logo_b64 = _b64.b64encode((_ASSETS_DIR / "rosie_logo.png").read_bytes()).decode()
st.sidebar.markdown(
    f'<div class="brand-logo">'
    f'<img src="data:image/png;base64,{_logo_b64}" alt="Rosie">'
    f'</div>',
    unsafe_allow_html=True,
)

pg.run()
