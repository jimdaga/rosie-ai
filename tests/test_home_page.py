"""Tests for dashboard tile layout (UIDN-01, UIDN-02)."""
import inspect


def test_dashboard_title():
    """Dashboard page uses 'Dashboard' title."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "Dashboard" in source, "Page must use Dashboard title"


def test_stat_cards_row():
    """Dashboard has stat cards for key metrics."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "INDEXED CHUNKS" in source, "Must show indexed chunks stat"
    assert "LAST SYNCED" in source, "Must show last synced stat"
    assert "PENDING TASKS" in source, "Must show pending tasks stat"
    assert "COMPLETED" in source, "Must show completed tasks stat"
    assert "st.columns(5" in source, "Stats must use 5-column layout"
    assert "NEXT MEETING" in source, "Must show next meeting stat"


def test_recent_tasks_card():
    """Dashboard has Recent Tasks card with View all button."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "Recent Tasks" in source, "Must have Recent Tasks card"
    assert "View all" in source, "Must have View all button"
    assert "list_todos" in source, "Must show tasks from database"


def test_quick_ask_card():
    """Dashboard has Quick Ask card with text input and chat navigation."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "Quick Ask" in source, "Must have Quick Ask card"
    assert "text_input" in source, "Must have text input for quick questions"
    assert "nav_chat" in source, "Must have Full chat navigation"


def test_new_task_button():
    """Dashboard has primary New Task button."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "New Task" in source, "Must have New Task button"
    assert 'type="primary"' in source, "New Task button must be primary (blue)"


def test_tile_navigation():
    """Dashboard tiles navigate using st.switch_page."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "st.switch_page" in source, "Must use st.switch_page for navigation"


def test_priority_indicators():
    """Tasks show priority indicators."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "high" in source and "medium" in source and "low" in source, \
        "Priority indicators must cover high, medium, low"


def test_no_sync_button_on_dashboard():
    """Dashboard does NOT have Sync Now button."""
    from local_agent.pages.home import home_page
    source = inspect.getsource(home_page)
    assert "Sync Now" not in source, "Dashboard must NOT have Sync Now button"
