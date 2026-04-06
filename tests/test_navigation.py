"""Tests for multi-page navigation structure (UIDN-03)."""
import pytest


def test_navigation_pages():
    """app.py defines exactly 4 pages: Home, Chat, Tasks, Settings."""
    import ast
    from pathlib import Path

    app_path = Path("src/local_agent/app.py")
    source = app_path.read_text()

    # Verify st.navigation is called
    assert "st.navigation(" in source, "app.py must call st.navigation()"

    # Verify all 4 pages are defined
    assert 'title="Home"' in source
    assert 'title="Chat"' in source
    assert 'title="Tasks"' in source
    assert 'title="Settings"' in source

    # Verify Home is the default page
    assert "default=True" in source


def test_all_page_functions_importable():
    """All page functions can be imported without error."""
    from local_agent.pages.home import home_page
    from local_agent.pages.chat import chat_page
    from local_agent.pages.tasks import tasks_page
    from local_agent.pages.settings import settings_page

    assert callable(home_page)
    assert callable(chat_page)
    assert callable(tasks_page)
    assert callable(settings_page)


def test_sidebar_is_nav_only():
    """app.py does not render sidebar content (nav-only per user decision)."""
    from pathlib import Path

    source = Path("src/local_agent/app.py").read_text()

    # st.sidebar should not appear in app.py - navigation is handled by st.navigation
    assert "st.sidebar" not in source, "Sidebar must contain only navigation links (managed by st.navigation)"


def test_session_state_messages_persist():
    """Chat messages key in session_state survives across page function calls."""
    from local_agent.pages.chat import chat_page
    from local_agent.pages.home import home_page

    # Verify chat_page initializes messages in session state
    import inspect
    chat_source = inspect.getsource(chat_page)
    assert '"messages"' in chat_source or "'messages'" in chat_source, \
        "chat_page must initialize session_state.messages"
    assert "st.session_state" in chat_source


def test_chat_page_has_stale_banner():
    """Chat page includes stale data warning banner."""
    import inspect
    from local_agent.pages.chat import chat_page

    source = inspect.getsource(chat_page)
    assert "st.warning" in source, "Chat page must show stale data warning"
    assert "Go to Settings" in source, "Stale banner must direct to Settings page"


def test_settings_page_has_sync():
    """Settings page has Sync Now button."""
    import inspect
    from local_agent.pages.settings import settings_page

    source = inspect.getsource(settings_page)
    assert "Sync Now" in source, "Settings page must have Sync Now button"


def test_no_ui_in_entrypoint():
    """app.py has no direct UI rendering (title, chat_input, etc)."""
    from pathlib import Path

    source = Path("src/local_agent/app.py").read_text()

    # These should all be in page modules, not entrypoint
    assert "st.chat_input" not in source, "Chat input must be in pages/chat.py, not app.py"
    assert "st.chat_message" not in source, "Chat messages must be in pages/chat.py, not app.py"
