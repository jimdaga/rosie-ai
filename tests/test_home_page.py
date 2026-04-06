"""Tests for homepage tile layout (UIDN-01, UIDN-02)."""
import pytest
from pathlib import Path
import inspect


def test_homepage_tiles_rendered():
    """Home page defines two-column tile layout with Chat and Tasks."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)

    # Two-column layout for tiles
    assert "st.columns(2" in source, "Homepage must use st.columns(2) for tile layout"

    # Both tiles present
    assert "Chat" in source, "Homepage must have Chat tile"
    assert "Tasks" in source, "Homepage must have Tasks tile"


def test_tiles_content():
    """Tiles show correct content elements."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)

    # Chat tile content
    assert "conversations today" in source or "No conversations yet" in source, \
        "Chat tile must show conversation status"
    assert "Start chatting" in source, "Chat tile must have Start chatting button"

    # Tasks tile content
    assert "list_todos" in source, "Tasks tile must show pending tasks from database"
    assert "View all tasks" in source, "Tasks tile must have View all tasks button"


def test_tiles_use_columns():
    """Tiles use st.columns for responsive layout (UIDN-02)."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)

    # Must use st.columns(2) for responsive two-column layout
    assert 'st.columns(2' in source, "Must use st.columns(2) for responsive tile layout"
    # Must use container with border for tile cards
    assert 'st.container(' in source, "Must use st.container for tile cards"
    assert 'border=True' in source, "Tile containers must have border=True"


def test_quick_actions_row():
    """Quick actions row has Add Task, sync status, and KB stats."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)

    assert "Add Task" in source, "Quick actions must have Add Task button"
    assert "Last synced" in source, "Quick actions must show last synced time"
    assert "Indexed Chunks" in source or "chunk_count" in source, \
        "Quick actions must show indexed chunks metric"


def test_tile_navigation_buttons():
    """Tile buttons trigger page navigation."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)

    assert "st.switch_page" in source, "Tiles must navigate using st.switch_page"
    assert 'key="nav_chat"' in source, "Chat navigation button must have key nav_chat"
    assert 'key="nav_tasks"' in source, "Tasks navigation button must have key nav_tasks"


def test_priority_indicators():
    """Tasks in tile show priority emoji indicators."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)

    # Priority mapping must exist
    assert "high" in source and "medium" in source and "low" in source, \
        "Priority indicators must cover high, medium, low"


def test_no_sync_button_on_homepage():
    """Homepage does NOT have Sync Now button (moved to Settings per user decision)."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)

    assert "Sync Now" not in source, "Homepage must NOT have Sync Now button (it's on Settings page)"
