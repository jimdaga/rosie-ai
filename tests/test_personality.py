"""Tests for personality injection into QueryEngine system prompt."""
from unittest.mock import MagicMock


def test_default_personality_not_injected(monkeypatch):
    """Test that default personality does NOT add 'Personality instructions:' to prompt."""
    def mock_get_personality_text():
        return "Friendly and helpful. Keep responses concise but thorough."

    monkeypatch.setattr("local_agent.config.get_personality_text", mock_get_personality_text)

    from local_agent.query.engine import QueryEngine

    mock_mcp = MagicMock()
    mock_mcp.get_claude_tools.return_value = []

    engine = QueryEngine(
        mcp_client=mock_mcp,
        user_name="Test User",
        user_email="test@test.com"
    )

    # Default personality should not inject extra text
    assert "Personality instructions:" not in engine.system_prompt
    # User context should still be prepended
    assert "The current user is Test User" in engine.system_prompt


def test_custom_personality_injected(monkeypatch):
    """Test that custom personality adds 'Personality instructions:' to prompt."""
    def mock_get_personality_text():
        return "Be very sarcastic and use lots of puns"

    monkeypatch.setattr("local_agent.config.get_personality_text", mock_get_personality_text)

    from local_agent.query.engine import QueryEngine

    mock_mcp = MagicMock()
    mock_mcp.get_claude_tools.return_value = []

    engine = QueryEngine(
        mcp_client=mock_mcp,
        user_name="Test User",
        user_email="test@test.com"
    )

    # Custom personality should inject
    assert "Personality instructions: Be very sarcastic" in engine.system_prompt


def test_personality_appears_before_base_prompt(monkeypatch):
    """Test that personality text appears BEFORE the base SYSTEM_PROMPT content."""
    def mock_get_personality_text():
        return "Custom personality text"

    monkeypatch.setattr("local_agent.config.get_personality_text", mock_get_personality_text)

    from local_agent.query.engine import QueryEngine
    from local_agent.query.prompts import SYSTEM_PROMPT

    mock_mcp = MagicMock()
    mock_mcp.get_claude_tools.return_value = []

    engine = QueryEngine(mcp_client=mock_mcp)

    # Find positions of personality and base prompt text
    personality_pos = engine.system_prompt.find("Personality instructions:")
    # Get a distinctive fragment from base prompt to locate it
    base_prompt_sample = SYSTEM_PROMPT[:50]  # First 50 chars as marker
    base_pos = engine.system_prompt.find(base_prompt_sample)

    # Personality should come before base prompt
    assert personality_pos != -1, "Personality text not found"
    assert base_pos != -1, "Base prompt not found"
    assert personality_pos < base_pos, "Personality should appear before base prompt"


def test_user_context_appears_before_personality(monkeypatch):
    """Test that user context (user_name) still appears BEFORE personality in final prompt."""
    def mock_get_personality_text():
        return "Custom personality"

    monkeypatch.setattr("local_agent.config.get_personality_text", mock_get_personality_text)

    from local_agent.query.engine import QueryEngine

    mock_mcp = MagicMock()
    mock_mcp.get_claude_tools.return_value = []

    engine = QueryEngine(
        mcp_client=mock_mcp,
        user_name="Alice",
        user_email="alice@test.com"
    )

    # User context should appear first
    user_context_pos = engine.system_prompt.find("The current user is Alice")
    personality_pos = engine.system_prompt.find("Personality instructions:")

    assert user_context_pos != -1, "User context not found"
    assert personality_pos != -1, "Personality not found"
    assert user_context_pos < personality_pos, "User context should appear before personality"


def test_empty_personality_not_injected(monkeypatch):
    """Test that empty personality text does not add extra content."""
    def mock_get_personality_text():
        return ""

    monkeypatch.setattr("local_agent.config.get_personality_text", mock_get_personality_text)

    from local_agent.query.engine import QueryEngine
    from local_agent.query.prompts import SYSTEM_PROMPT

    mock_mcp = MagicMock()
    mock_mcp.get_claude_tools.return_value = []

    engine = QueryEngine(mcp_client=mock_mcp)

    # Empty personality should not inject
    assert "Personality instructions:" not in engine.system_prompt
    # Prompt should still contain base content
    assert SYSTEM_PROMPT in engine.system_prompt
