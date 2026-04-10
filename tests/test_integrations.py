import pytest
from unittest.mock import patch, MagicMock
import requests


# Jira connection tests


def test_jira_connection_returns_display_name():
    """Test that test_jira_connection returns display name on 200."""
    from local_agent.integrations.jira import test_jira_connection

    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "displayName": "John Doe",
            "accountId": "abc123"
        }
        mock_get.return_value = mock_response

        result = test_jira_connection(
            "user@company.com",
            "valid-token",
            "https://myco.atlassian.net"
        )

        assert result == "John Doe"
        # Verify Basic Auth was used
        mock_get.assert_called_once()
        call_args = mock_get.call_args
        assert call_args[1]['auth'] == ("user@company.com", "valid-token")


def test_jira_connection_401_unauthorized():
    """Test that test_jira_connection raises Exception with 401 on invalid token."""
    from local_agent.integrations.jira import test_jira_connection

    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.reason = "Unauthorized"
        mock_get.return_value = mock_response

        with pytest.raises(Exception) as exc_info:
            test_jira_connection(
                "user@company.com",
                "invalid-token",
                "https://myco.atlassian.net"
            )

        error_msg = str(exc_info.value)
        assert "401" in error_msg or "Unauthorized" in error_msg


def test_jira_connection_network_error():
    """Test that test_jira_connection raises Exception with descriptive message on network error."""
    from local_agent.integrations.jira import test_jira_connection

    with patch("requests.get") as mock_get:
        mock_get.side_effect = requests.ConnectionError("Connection failed")

        with pytest.raises(Exception) as exc_info:
            test_jira_connection(
                "user@company.com",
                "token",
                "https://unreachable.atlassian.net"
            )

        error_msg = str(exc_info.value)
        # Should contain URL and helpful message
        assert "unreachable.atlassian.net" in error_msg or "Cannot reach" in error_msg or "network" in error_msg.lower()


# GitHub connection tests


def test_github_connection_returns_user_info():
    """Test that test_github_connection returns dict with username and name on 200."""
    from local_agent.integrations.github import test_github_connection

    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "login": "octocat",
            "name": "The Octocat"
        }
        mock_get.return_value = mock_response

        result = test_github_connection("ghp_validtoken")

        assert result == {
            "username": "octocat",
            "name": "The Octocat"
        }
        # Verify Bearer token was used
        mock_get.assert_called_once()
        call_args = mock_get.call_args
        assert call_args[1]['headers']['Authorization'] == "Bearer ghp_validtoken"


def test_github_connection_invalid_token():
    """Test that test_github_connection raises Exception with 'Invalid token' on 401."""
    from local_agent.integrations.github import test_github_connection

    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_get.return_value = mock_response

        with pytest.raises(Exception) as exc_info:
            test_github_connection("ghp_invalidtoken")

        error_msg = str(exc_info.value)
        assert "Invalid token" in error_msg


def test_github_connection_rate_limit():
    """Test that test_github_connection raises Exception containing 'Rate limit' or '403' on 403."""
    from local_agent.integrations.github import test_github_connection

    with patch("requests.get") as mock_get:
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_get.return_value = mock_response

        with pytest.raises(Exception) as exc_info:
            test_github_connection("ghp_token")

        error_msg = str(exc_info.value)
        assert "Rate limit" in error_msg or "403" in error_msg


def test_github_connection_network_error():
    """Test that test_github_connection raises Exception on network error."""
    from local_agent.integrations.github import test_github_connection

    with patch("requests.get") as mock_get:
        mock_get.side_effect = requests.ConnectionError("Connection failed")

        with pytest.raises(Exception) as exc_info:
            test_github_connection("ghp_token")

        error_msg = str(exc_info.value)
        assert "Cannot reach" in error_msg or "network" in error_msg.lower()
