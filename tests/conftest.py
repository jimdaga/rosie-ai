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


@pytest.fixture
def mock_gmail_service():
    """Mock Gmail API service."""
    service = MagicMock()
    # Mock messages.list() - single page
    service.users().messages().list().execute.return_value = {
        'messages': [
            {'id': 'msg1', 'threadId': 'thread1'},
            {'id': 'msg2', 'threadId': 'thread1'}
        ],
    }
    # Reset call tracking for chained mocks
    service.users.reset_mock()
    return service


@pytest.fixture
def sample_message_payload():
    """Sample Gmail API message response in full format."""
    return {
        'id': 'msg1',
        'threadId': 'thread1',
        'historyId': '12345',
        'payload': {
            'headers': [
                {'name': 'From', 'value': 'alice@example.com'},
                {'name': 'To', 'value': 'bob@example.com'},
                {'name': 'Cc', 'value': 'charlie@example.com'},
                {'name': 'Subject', 'value': 'Test Email'},
                {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
            ],
            'body': {'data': 'SGVsbG8gV29ybGQ='}  # "Hello World" base64url
        }
    }
