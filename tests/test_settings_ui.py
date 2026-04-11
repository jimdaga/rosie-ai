"""Tests for settings page UI components."""
import pytest
from unittest.mock import MagicMock, patch


def test_settings_page_imports():
    """Test that settings_page function imports without error."""
    from local_agent.pages.settings import settings_page
    assert callable(settings_page)


def test_render_status_badge_disabled(monkeypatch):
    """Test status badge renders 'Disabled' when integration is disabled."""
    from local_agent.pages.settings import _render_status_badge

    mock_conn = MagicMock()
    markdown_calls = []

    def mock_get_integration_enabled(service):
        return False

    def mock_get_credential(conn, service):
        return None

    def mock_markdown(html, unsafe_allow_html=False):
        markdown_calls.append(html)

    monkeypatch.setattr("local_agent.config.get_integration_enabled", mock_get_integration_enabled)
    monkeypatch.setattr("local_agent.storage.models.get_credential", mock_get_credential)
    monkeypatch.setattr("streamlit.markdown", mock_markdown)

    _render_status_badge("jira", mock_conn)

    assert len(markdown_calls) == 1
    assert "Disabled" in markdown_calls[0]
    assert "244, 67, 54" in markdown_calls[0]  # red color


def test_render_status_badge_not_configured(monkeypatch):
    """Test status badge renders 'Not configured' when enabled but no credential."""
    from local_agent.pages.settings import _render_status_badge

    mock_conn = MagicMock()
    markdown_calls = []

    def mock_get_integration_enabled(service):
        return True

    def mock_get_credential(conn, service):
        return None

    def mock_markdown(html, unsafe_allow_html=False):
        markdown_calls.append(html)

    monkeypatch.setattr("local_agent.config.get_integration_enabled", mock_get_integration_enabled)
    monkeypatch.setattr("local_agent.storage.models.get_credential", mock_get_credential)
    monkeypatch.setattr("streamlit.markdown", mock_markdown)

    _render_status_badge("jira", mock_conn)

    assert len(markdown_calls) == 1
    assert "Not configured" in markdown_calls[0]
    assert "128, 128, 128" in markdown_calls[0]  # gray color


def test_render_status_badge_connected(monkeypatch):
    """Test status badge renders 'Connected' when enabled and credential exists."""
    from local_agent.pages.settings import _render_status_badge

    mock_conn = MagicMock()
    markdown_calls = []

    def mock_get_integration_enabled(service):
        return True

    def mock_get_credential(conn, service):
        return {"email": "test@test.com", "token": "test123"}

    def mock_markdown(html, unsafe_allow_html=False):
        markdown_calls.append(html)

    monkeypatch.setattr("local_agent.config.get_integration_enabled", mock_get_integration_enabled)
    monkeypatch.setattr("local_agent.storage.models.get_credential", mock_get_credential)
    monkeypatch.setattr("streamlit.markdown", mock_markdown)

    _render_status_badge("github", mock_conn)

    assert len(markdown_calls) == 1
    assert "Connected" in markdown_calls[0]
    assert "76, 175, 125" in markdown_calls[0]  # green color


def test_settings_page_has_all_required_imports():
    """Test that settings_page imports all required functions."""
    from local_agent.pages.settings import settings_page
    import inspect

    source = inspect.getsource(settings_page)

    # Check for integration with config
    assert "get_integration_enabled" in source
    assert "set_integration_enabled" in source
    assert "get_personality_text" in source
    assert "set_personality_text" in source

    # Check for credential operations
    assert "save_credential" in source
    assert "get_credential" in source

    # Check for connection testers
    assert "test_jira_connection" in source
    assert "test_github_connection" in source


def test_settings_page_has_tabs():
    """Test that settings_page uses st.tabs with 5 Material icon tabs."""
    from local_agent.pages.settings import settings_page
    import inspect

    source = inspect.getsource(settings_page)

    assert "st.tabs" in source
    assert ":material/person: User" in source
    assert ":material/tune: General" in source
    assert ":material/work: Jira" in source
    assert ":material/code: GitHub" in source
    assert ":material/cloud: Google" in source


def test_settings_page_no_st_form():
    """Test that settings_page does NOT use st.form (per Pitfall 2)."""
    from local_agent.pages.settings import settings_page
    import inspect

    source = inspect.getsource(settings_page)

    assert "st.form" not in source


def test_settings_page_has_disabled_forms():
    """Test that settings_page disables form inputs when integration is off."""
    from local_agent.pages.settings import settings_page
    import inspect

    source = inspect.getsource(settings_page)

    assert "disabled=not" in source


def test_settings_page_has_password_inputs():
    """Test that settings_page uses password type for tokens."""
    from local_agent.pages.settings import settings_page
    import inspect

    source = inspect.getsource(settings_page)

    assert 'type="password"' in source


def test_settings_page_has_personality_section():
    """Test that settings_page includes Chat Personality section."""
    from local_agent.pages.settings import settings_page
    import inspect

    source = inspect.getsource(settings_page)

    assert "Chat Personality" in source
    assert "Save Personality" in source


def test_settings_page_has_save_and_test():
    """Test that settings_page includes Save & Test Connection buttons."""
    from local_agent.pages.settings import settings_page
    import inspect

    source = inspect.getsource(settings_page)

    assert "Save & Test Connection" in source
