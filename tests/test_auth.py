"""Tests for OAuth2 authentication."""
import pytest
import json
from unittest.mock import MagicMock, patch, Mock
from pathlib import Path
from google.auth.exceptions import RefreshError


def test_get_credentials_loads_existing_valid_token(tmp_token_path, tmp_secrets_path, mock_credentials):
    """get_credentials loads existing valid token from token.json without opening browser."""
    from local_agent.auth.oauth import get_credentials

    # Write valid token to disk
    tmp_token_path.write_text(mock_credentials.to_json())

    with patch('local_agent.auth.oauth.Credentials.from_authorized_user_file') as mock_from_file:
        mock_from_file.return_value = mock_credentials

        creds = get_credentials(tmp_secrets_path, tmp_token_path)

        assert creds == mock_credentials
        mock_from_file.assert_called_once()


def test_get_credentials_refreshes_expired_token(tmp_token_path, tmp_secrets_path, mock_credentials):
    """get_credentials calls creds.refresh() when token exists but is expired and has refresh_token."""
    from local_agent.auth.oauth import get_credentials

    # Create expired credentials with refresh_token
    expired_creds = MagicMock()
    expired_creds.valid = False
    expired_creds.expired = True
    expired_creds.refresh_token = "mock_refresh_token"
    expired_creds.to_json.return_value = json.dumps({
        "token": "refreshed_access_token",
        "refresh_token": "mock_refresh_token"
    })

    tmp_token_path.write_text(json.dumps({"refresh_token": "mock_refresh_token"}))

    with patch('local_agent.auth.oauth.Credentials.from_authorized_user_file') as mock_from_file, \
         patch('local_agent.auth.oauth.Request') as mock_request:

        mock_from_file.return_value = expired_creds

        # After refresh, mark as valid
        def refresh_side_effect(request):
            expired_creds.valid = True
        expired_creds.refresh.side_effect = refresh_side_effect

        creds = get_credentials(tmp_secrets_path, tmp_token_path)

        expired_creds.refresh.assert_called_once()
        assert creds.valid


def test_get_credentials_initiates_flow_when_no_token_exists(tmp_token_path, tmp_secrets_path, mock_credentials):
    """get_credentials initiates InstalledAppFlow when no token.json exists."""
    from local_agent.auth.oauth import get_credentials

    # Ensure token file doesn't exist
    assert not tmp_token_path.exists()

    with patch('local_agent.auth.oauth.InstalledAppFlow.from_client_secrets_file') as mock_flow_class:
        mock_flow = MagicMock()
        mock_flow.run_local_server.return_value = mock_credentials
        mock_flow_class.return_value = mock_flow

        creds = get_credentials(tmp_secrets_path, tmp_token_path)

        mock_flow_class.assert_called_once()
        mock_flow.run_local_server.assert_called_once_with(port=0)
        assert creds == mock_credentials


def test_get_credentials_initiates_flow_when_refresh_fails(tmp_token_path, tmp_secrets_path, mock_credentials):
    """get_credentials initiates InstalledAppFlow when refresh fails (RefreshError)."""
    from local_agent.auth.oauth import get_credentials

    # Create expired credentials that fail to refresh
    expired_creds = MagicMock()
    expired_creds.valid = False
    expired_creds.expired = True
    expired_creds.refresh_token = "mock_refresh_token"
    expired_creds.refresh.side_effect = RefreshError("Token revoked")

    tmp_token_path.write_text(json.dumps({"refresh_token": "mock_refresh_token"}))

    with patch('local_agent.auth.oauth.Credentials.from_authorized_user_file') as mock_from_file, \
         patch('local_agent.auth.oauth.InstalledAppFlow.from_client_secrets_file') as mock_flow_class, \
         patch('local_agent.auth.oauth.Request'):

        mock_from_file.return_value = expired_creds

        mock_flow = MagicMock()
        mock_flow.run_local_server.return_value = mock_credentials
        mock_flow_class.return_value = mock_flow

        creds = get_credentials(tmp_secrets_path, tmp_token_path)

        expired_creds.refresh.assert_called_once()
        mock_flow.run_local_server.assert_called_once_with(port=0)
        assert creds == mock_credentials


def test_get_credentials_saves_token_after_auth_flow(tmp_token_path, tmp_secrets_path, mock_credentials):
    """get_credentials saves token to disk after successful auth flow."""
    from local_agent.auth.oauth import get_credentials

    assert not tmp_token_path.exists()

    with patch('local_agent.auth.oauth.InstalledAppFlow.from_client_secrets_file') as mock_flow_class:
        mock_flow = MagicMock()
        mock_flow.run_local_server.return_value = mock_credentials
        mock_flow_class.return_value = mock_flow

        creds = get_credentials(tmp_secrets_path, tmp_token_path)

        assert tmp_token_path.exists()
        saved_data = json.loads(tmp_token_path.read_text())
        assert "refresh_token" in saved_data


def test_get_credentials_saves_token_after_refresh(tmp_token_path, tmp_secrets_path, mock_credentials):
    """get_credentials saves token to disk after successful refresh."""
    from local_agent.auth.oauth import get_credentials

    # Create expired credentials with refresh_token
    expired_creds = MagicMock()
    expired_creds.valid = False
    expired_creds.expired = True
    expired_creds.refresh_token = "mock_refresh_token"
    expired_creds.to_json.return_value = json.dumps({
        "token": "refreshed_access_token",
        "refresh_token": "mock_refresh_token"
    })

    tmp_token_path.write_text(json.dumps({"refresh_token": "mock_refresh_token"}))

    with patch('local_agent.auth.oauth.Credentials.from_authorized_user_file') as mock_from_file, \
         patch('local_agent.auth.oauth.Request'):

        mock_from_file.return_value = expired_creds

        def refresh_side_effect(request):
            expired_creds.valid = True
        expired_creds.refresh.side_effect = refresh_side_effect

        creds = get_credentials(tmp_secrets_path, tmp_token_path)

        assert tmp_token_path.exists()
        saved_data = json.loads(tmp_token_path.read_text())
        assert saved_data["token"] == "refreshed_access_token"


def test_get_credentials_raises_file_not_found_if_client_secrets_missing(tmp_token_path):
    """get_credentials raises FileNotFoundError if client secrets file missing."""
    from local_agent.auth.oauth import get_credentials

    missing_secrets = Path("/tmp/nonexistent_credentials.json")

    with pytest.raises(FileNotFoundError) as exc_info:
        get_credentials(missing_secrets, tmp_token_path)

    assert "OAuth client secrets not found" in str(exc_info.value)


def test_saved_token_contains_refresh_token(tmp_token_path, tmp_secrets_path, mock_credentials):
    """Saved token.json contains refresh_token field (not None)."""
    from local_agent.auth.oauth import get_credentials

    with patch('local_agent.auth.oauth.InstalledAppFlow.from_client_secrets_file') as mock_flow_class:
        mock_flow = MagicMock()
        mock_flow.run_local_server.return_value = mock_credentials
        mock_flow_class.return_value = mock_flow

        creds = get_credentials(tmp_secrets_path, tmp_token_path)

        saved_data = json.loads(tmp_token_path.read_text())
        assert saved_data.get("refresh_token") is not None
        assert saved_data["refresh_token"] == "mock_refresh_token"
