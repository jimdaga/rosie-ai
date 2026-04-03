import pytest
import json
from pathlib import Path
from unittest.mock import MagicMock
from local_agent.storage.database import get_db_connection, init_schema


@pytest.fixture
def tmp_db_path(tmp_path):
    return tmp_path / "test_emails.db"


@pytest.fixture
def db_conn(tmp_db_path):
    conn = get_db_connection(tmp_db_path)
    init_schema(conn)
    yield conn
    conn.close()


@pytest.fixture
def mock_credentials():
    """Mock Google OAuth credentials."""
    creds = MagicMock()
    creds.valid = True
    creds.expired = False
    creds.refresh_token = "mock_refresh_token"
    creds.to_json.return_value = json.dumps({
        "token": "mock_access_token",
        "refresh_token": "mock_refresh_token",
        "token_uri": "https://oauth2.googleapis.com/token",
        "client_id": "mock_client_id",
        "client_secret": "mock_client_secret",
        "scopes": ["https://www.googleapis.com/auth/gmail.readonly"]
    })
    return creds


@pytest.fixture
def tmp_token_path(tmp_path):
    return tmp_path / "token.json"


@pytest.fixture
def tmp_secrets_path(tmp_path):
    secrets = tmp_path / "credentials.json"
    secrets.write_text(json.dumps({
        "installed": {
            "client_id": "test_client_id",
            "client_secret": "test_client_secret",
            "redirect_uris": ["http://localhost"]
        }
    }))
    return secrets
