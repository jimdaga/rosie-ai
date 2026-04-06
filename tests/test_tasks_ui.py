"""
Wave 0 test stubs for Phase 6 enhanced tasks page UI.
Tests verify code structure via source inspection (no Streamlit server needed).
All stubs xfail until Plan 03 implements the enhanced tasks page.
"""
import pytest
import inspect


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")
def test_side_panel_layout():
    """Tasks page uses side-panel layout with st.columns([0.4, 0.6])."""
    from local_agent.pages.tasks import tasks_page
    source = inspect.getsource(tasks_page)
    assert "st.columns([0.4, 0.6]" in source, "Missing side-panel column layout"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")
def test_filter_tabs():
    """Tasks page has Pending/Completed/All filter tabs."""
    from local_agent.pages.tasks import tasks_page
    source = inspect.getsource(tasks_page)
    assert "st.tabs" in source, "Missing st.tabs call"
    assert "Pending" in source, "Missing Pending tab"
    assert "Completed" in source, "Missing Completed tab"
    assert "All" in source, "Missing All tab"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")
def test_detail_view_display():
    """Tasks page has detail view with selected_task_id session state."""
    from local_agent.pages.tasks import tasks_page
    source = inspect.getsource(tasks_page)
    assert "selected_task_id" in source, "Missing selected_task_id session state"
    assert "Select a task to view details" in source, "Missing empty state message"
    assert "get_todo_by_id" in source, "Missing get_todo_by_id call"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")
def test_edit_task_form():
    """Tasks page has editable form for title and priority."""
    from local_agent.pages.tasks import tasks_page
    source = inspect.getsource(tasks_page)
    assert "edit_task_form" in source, "Missing edit_task_form"
    assert "Save Changes" in source, "Missing Save Changes button"
    assert "update_todo" in source, "Missing update_todo call"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")
def test_notes_display():
    """Tasks page displays notes with author attribution."""
    from local_agent.pages.tasks import tasks_page
    source = inspect.getsource(tasks_page)
    assert "list_notes" in source, "Missing list_notes call"
    assert "add_note_form" in source, "Missing add_note_form"
    assert '"You"' in source or "'You'" in source, "Missing 'You' author label"
    assert '"Rosie"' in source or "'Rosie'" in source, "Missing 'Rosie' author label"


@pytest.mark.xfail(reason="Wave 0 stub - awaiting Plan 03 implementation")
def test_source_provenance():
    """Tasks page shows source provenance with links."""
    from local_agent.pages.tasks import tasks_page
    source = inspect.getsource(tasks_page)
    assert "get_source_url" in source, "Missing get_source_url call"
    assert "User-created" in source, "Missing user-created label"
    assert "AI-extracted" in source, "Missing AI-extracted label"
    assert "target='_blank'" in source or 'target="_blank"' in source, "Missing target=_blank for new tab"
