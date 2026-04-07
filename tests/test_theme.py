"""Tests for theme module."""
import pytest
from local_agent.theme import get_theme_css


def test_theme_css_structure():
    """Test that get_theme_css() returns valid CSS wrapped in style tags."""
    css = get_theme_css()
    assert isinstance(css, str)
    assert "<style>" in css
    assert "</style>" in css
    assert len(css) > 100  # Should be substantial


def test_css_variables_defined():
    """Test that all required CSS variables are defined."""
    css = get_theme_css()

    # Color variables
    assert "--primary-blue" in css
    assert "--accent-teal" in css
    assert "--success-green" in css
    assert "--error-red" in css
    assert "--bg-primary" in css
    assert "--bg-secondary" in css
    assert "--text-primary" in css
    assert "--text-secondary" in css

    # Transition variables
    assert "--transition-quick" in css
    assert "--transition-smooth" in css


def test_font_import():
    """Test that Google Fonts Work Sans is imported with correct weights."""
    css = get_theme_css()
    assert "fonts.googleapis.com" in css
    assert "Work+Sans" in css
    assert "wght@400;600" in css


def test_skeleton_loader_css():
    """Test that skeleton loader styles are present."""
    css = get_theme_css()
    assert "@keyframes shimmer" in css
    assert ".skeleton" in css
    assert "animation: shimmer" in css


def test_dark_theme_overrides():
    """Test that dark theme media query is present."""
    css = get_theme_css()
    assert "prefers-color-scheme: dark" in css


def test_brand_elements():
    """Test that brand logo and mascot styles are defined."""
    css = get_theme_css()
    assert ".brand-logo" in css
    assert ".rosie-mascot" in css


def test_error_states():
    """Test that error and empty state styles are defined."""
    css = get_theme_css()
    assert ".error-banner" in css
    assert ".empty-state" in css


def test_no_page_css_constants():
    """Page files must not define their own CSS constants — all CSS lives in theme.py."""
    import inspect
    from pathlib import Path

    pages_dir = Path(__file__).parent.parent / "src" / "local_agent" / "pages"
    css_patterns = ["_CSS", "_CHAT_CSS", "_TASK_LIST_CSS", "_CALENDAR_CSS"]

    for page_file in pages_dir.glob("*.py"):
        if page_file.name == "__init__.py":
            continue
        content = page_file.read_text()
        for pattern in css_patterns:
            # Check for variable assignment (e.g., _CHAT_CSS = """)
            assert f'{pattern} = """' not in content, (
                f"{page_file.name} still defines {pattern} — move to theme.py"
            )
            assert f"{pattern} = '''" not in content, (
                f"{page_file.name} still defines {pattern} — move to theme.py"
            )
