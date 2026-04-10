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


@pytest.fixture
def mock_labels_response():
    """Mock Gmail labels API response."""
    return {
        'labels': [
            {'id': 'Label_1', 'name': 'INBOX'},
            {'id': 'Label_42', 'name': 'Gemini'}
        ]
    }


@pytest.fixture
def sample_gemini_email_payload():
    """Sample Gemini email with Google Docs link."""
    import base64
    # HTML body with Google Docs link and a non-Docs link
    html_body = """
    <html>
    <body>
    <p>Here are the meeting notes:</p>
    <a href="https://docs.google.com/document/d/abc123/edit">Meeting notes</a>
    <p>And the spreadsheet:</p>
    <a href="https://docs.google.com/spreadsheets/d/xyz/edit">Budget</a>
    </body>
    </html>
    """
    encoded_body = base64.urlsafe_b64encode(html_body.encode('utf-8')).decode('utf-8')

    return {
        'id': 'gemini_msg1',
        'threadId': 'gemini_thread1',
        'historyId': '67890',
        'payload': {
            'headers': [
                {'name': 'From', 'value': 'gemini-notes@google.com'},
                {'name': 'To', 'value': 'user@example.com'},
                {'name': 'Subject', 'value': 'Meeting summary - Team Sync'},
                {'name': 'Date', 'value': 'Wed, 3 Apr 2026 12:00:00 +0000'}
            ],
            'mimeType': 'text/html',
            'body': {'data': encoded_body}
        }
    }


@pytest.fixture
def sample_gdoc_response():
    """Sample Google Docs API response."""
    return {
        'title': 'Team Sync - 2026-04-03',
        'documentId': 'abc123',
        'body': {
            'content': [
                {'paragraph': {'elements': [{'textRun': {'content': 'Meeting Summary\n'}}]}},
                {'paragraph': {'elements': [{'textRun': {'content': 'We discussed the Q2 roadmap.\n'}}]}},
                {'paragraph': {'elements': [{'textRun': {'content': 'Transcript\n'}}]}},
                {'paragraph': {'elements': [{'textRun': {'content': 'Alice: Let us begin.\n'}}]}},
                {'paragraph': {'elements': [{'textRun': {'content': 'Bob: Sounds good.\n'}}]}}
            ]
        }
    }


@pytest.fixture
def sample_gdoc_with_table():
    """Sample Google Doc with table structure."""
    return {
        'title': 'Document with Table',
        'documentId': 'table123',
        'body': {
            'content': [
                {'paragraph': {'elements': [{'textRun': {'content': 'Introduction\n'}}]}},
                {
                    'table': {
                        'tableRows': [
                            {
                                'tableCells': [
                                    {'content': [{'paragraph': {'elements': [{'textRun': {'content': 'Cell A1\n'}}]}}]},
                                    {'content': [{'paragraph': {'elements': [{'textRun': {'content': 'Cell A2\n'}}]}}]}
                                ]
                            },
                            {
                                'tableCells': [
                                    {'content': [{'paragraph': {'elements': [{'textRun': {'content': 'Cell B1\n'}}]}}]},
                                    {'content': [{'paragraph': {'elements': [{'textRun': {'content': 'Cell B2\n'}}]}}]}
                                ]
                            }
                        ]
                    }
                },
                {'paragraph': {'elements': [{'textRun': {'content': 'Conclusion\n'}}]}}
            ]
        }
    }


@pytest.fixture
def tmp_chroma_path(tmp_path):
    """Temporary path for ChromaDB test databases."""
    return str(tmp_path / "chroma_test")


@pytest.fixture
def vector_store(tmp_chroma_path):
    """VectorStore instance with temporary ChromaDB path."""
    from local_agent.embeddings.vectorstore import VectorStore
    return VectorStore(persist_path=tmp_chroma_path)


@pytest.fixture
def mock_vector_store():
    """Mock VectorStore for testing indexing pipeline."""
    mock = MagicMock()
    mock.add_chunks.return_value = 0
    mock.get_existing_hashes.return_value = set()
    mock.count.return_value = 0
    return mock


@pytest.fixture
def mock_anthropic_vertex():
    """Mock AnthropicVertex client for testing without API calls."""
    mock_client = MagicMock()
    mock_stream_ctx = MagicMock()
    mock_stream_ctx.__enter__ = MagicMock(return_value=mock_stream_ctx)
    mock_stream_ctx.__exit__ = MagicMock(return_value=False)
    mock_stream_ctx.text_stream = iter(["Hello", " world"])
    mock_stream_ctx.get_final_message.return_value = MagicMock(content=[MagicMock(text="Hello world")])
    mock_client.messages.stream.return_value = mock_stream_ctx
    return mock_client


@pytest.fixture
def mock_sync_daemon():
    """Mock SyncDaemon for testing."""
    daemon = MagicMock()
    daemon.is_sync_in_progress.return_value = False
    return daemon


@pytest.fixture
def mock_app_resources(db_conn, mock_vector_store, mock_sync_daemon, monkeypatch):
    """Mock shared resources that pages import from app module."""
    import local_agent.app as app_module
    monkeypatch.setattr(app_module, "conn", db_conn)
    monkeypatch.setattr(app_module, "vector_store", mock_vector_store)
    monkeypatch.setattr(app_module, "daemon", mock_sync_daemon)
    monkeypatch.setattr(app_module, "gmail_service", MagicMock())
    monkeypatch.setattr(app_module, "docs_service", MagicMock())
    return {
        "conn": db_conn,
        "vector_store": mock_vector_store,
        "daemon": mock_sync_daemon,
    }


@pytest.fixture
def sample_calendar_event():
    """Sample Calendar API event with timed start/end."""
    return {
        'id': 'abc123',
        'summary': 'Design Review',
        'start': {'dateTime': '2026-04-07T14:00:00-04:00'},
        'end': {'dateTime': '2026-04-07T15:00:00-04:00'},
        'attendees': [
            {'email': 'alice@example.com', 'responseStatus': 'accepted'},
            {'email': 'bob@example.com', 'responseStatus': 'tentative'},
        ],
        'htmlLink': 'https://calendar.google.com/calendar/event?eid=abc123',
        'description': 'Review the new dashboard design',
    }


@pytest.fixture
def sample_allday_event():
    """Sample Calendar API all-day event."""
    return {
        'id': 'def456',
        'summary': 'Company Holiday',
        'start': {'date': '2026-04-10'},
        'end': {'date': '2026-04-11'},
        'htmlLink': 'https://calendar.google.com/calendar/event?eid=def456',
    }


@pytest.fixture
def mock_encryption_key(monkeypatch, tmp_path):
    """Set a test Fernet key via environment variable."""
    from cryptography.fernet import Fernet
    test_key = Fernet.generate_key().decode()
    monkeypatch.setenv("LOCAL_AGENT_ENCRYPTION_KEY", test_key)
    return test_key
