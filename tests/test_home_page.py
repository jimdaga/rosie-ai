"""Tests for dashboard tile layout."""
import inspect
from local_agent.pages import home as home_module


def _get_module_source():
    return inspect.getsource(home_module)


def test_dashboard_title():
    """Dashboard page uses 'Dashboard' title."""
    source = _get_module_source()
    assert "Dashboard" in source, "Page must use Dashboard title"


def test_stat_cards_row():
    """Dashboard has stat cards for key metrics."""
    source = _get_module_source()
    assert "PENDING TASKS" in source, "Must show pending tasks stat"
    assert "COMPLETED" in source, "Must show completed tasks stat"
    assert "NEXT MEETING" in source, "Must show next meeting stat"
    assert "MCP SERVERS" in source, "Must show MCP servers stat"
    assert "st.columns(len(stats)" in source, "Stats must use dynamic column layout"


def test_tasks_card():
    """Dashboard has Tasks card with View all button."""
    source = _get_module_source()
    assert "Tasks" in source, "Must have Tasks card"
    assert "View all" in source, "Must have View all button"
    assert "list_todos" in source, "Must show tasks from database"


def test_quick_ask_card():
    """Dashboard has Quick Ask card with text input and chat navigation."""
    source = _get_module_source()
    assert "Quick Ask" in source, "Must have Quick Ask card"
    assert "text_input" in source, "Must have text input for quick questions"
    assert "nav_chat" in source, "Must have Full chat navigation"


def test_new_task_button():
    """Dashboard has New Task button."""
    source = _get_module_source()
    assert "New Task" in source, "Must have New Task button"


def test_tile_navigation():
    """Dashboard tiles navigate using st.switch_page."""
    source = _get_module_source()
    assert "st.switch_page" in source, "Must use st.switch_page for navigation"


def test_priority_indicators():
    """Tasks show priority indicators."""
    source = _get_module_source()
    assert "high" in source and "medium" in source and "low" in source, \
        "Priority indicators must cover high, medium, low"


def test_no_sync_button_on_dashboard():
    """Dashboard does NOT have Sync Now button."""
    source = _get_module_source()
    assert "Sync Now" not in source, "Dashboard must NOT have Sync Now button"
