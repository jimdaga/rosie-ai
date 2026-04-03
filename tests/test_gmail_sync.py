"""Tests for Gmail client and sync pipeline."""
import pytest
import base64
from unittest.mock import MagicMock, patch, Mock
from googleapiclient.errors import HttpError


def test_build_gmail_service(mock_credentials):
    """build_gmail_service returns a service object from credentials."""
    from local_agent.gmail.client import build_gmail_service

    with patch('local_agent.gmail.client.build') as mock_build:
        mock_service = MagicMock()
        mock_build.return_value = mock_service

        service = build_gmail_service(mock_credentials)

        mock_build.assert_called_once_with('gmail', 'v1', credentials=mock_credentials)
        assert service == mock_service


def test_parse_message_payload_full_format(sample_message_payload):
    """parse_message_payload extracts from, to, cc, subject, date, body_text from full format message."""
    from local_agent.gmail.client import parse_message_payload

    parsed = parse_message_payload(sample_message_payload)

    assert parsed['message_id'] == 'msg1'
    assert parsed['thread_id'] == 'thread1'
    assert parsed['from_addr'] == 'alice@example.com'
    assert parsed['to_addr'] == 'bob@example.com'
    assert parsed['cc_addr'] == 'charlie@example.com'
    assert parsed['subject'] == 'Test Email'
    assert parsed['date'] == 1704110400  # 2024-01-01 12:00:00 UTC
    assert parsed['body_text'] == 'Hello World'


def test_parse_message_payload_multipart():
    """parse_message_payload handles multipart message (text/plain part extracted)."""
    from local_agent.gmail.client import parse_message_payload

    multipart_message = {
        'id': 'msg2',
        'threadId': 'thread2',
        'historyId': '67890',
        'payload': {
            'headers': [
                {'name': 'From', 'value': 'sender@example.com'},
                {'name': 'Subject', 'value': 'Multipart Email'},
                {'name': 'Date', 'value': 'Tue, 2 Jan 2024 10:30:00 +0000'}
            ],
            'parts': [
                {
                    'mimeType': 'text/plain',
                    'body': {'data': base64.urlsafe_b64encode(b'Plain text part').decode()}
                },
                {
                    'mimeType': 'text/html',
                    'body': {'data': base64.urlsafe_b64encode(b'<html>HTML part</html>').decode()}
                }
            ]
        }
    }

    parsed = parse_message_payload(multipart_message)

    assert parsed['body_text'] == 'Plain text part'
    assert parsed['subject'] == 'Multipart Email'


def test_parse_message_payload_simple_message():
    """parse_message_payload handles simple message without parts."""
    from local_agent.gmail.client import parse_message_payload

    simple_message = {
        'id': 'msg3',
        'threadId': 'thread3',
        'historyId': '11111',
        'payload': {
            'headers': [
                {'name': 'From', 'value': 'simple@example.com'},
                {'name': 'Subject', 'value': 'Simple Email'},
                {'name': 'Date', 'value': 'Wed, 3 Jan 2024 14:15:00 +0000'}
            ],
            'body': {'data': base64.urlsafe_b64encode(b'Simple body text').decode()}
        }
    }

    parsed = parse_message_payload(simple_message)

    assert parsed['body_text'] == 'Simple body text'
    assert parsed['from_addr'] == 'simple@example.com'


def test_parse_message_payload_missing_headers():
    """parse_message_payload handles missing headers gracefully (empty string defaults)."""
    from local_agent.gmail.client import parse_message_payload

    minimal_message = {
        'id': 'msg4',
        'threadId': 'thread4',
        'historyId': '22222',
        'payload': {
            'headers': [
                {'name': 'From', 'value': 'minimal@example.com'}
            ],
            'body': {'data': base64.urlsafe_b64encode(b'Minimal message').decode()}
        }
    }

    parsed = parse_message_payload(minimal_message)

    assert parsed['from_addr'] == 'minimal@example.com'
    assert parsed['to_addr'] == ''
    assert parsed['cc_addr'] == ''
    assert parsed['subject'] == ''
    assert parsed['body_text'] == 'Minimal message'


def test_full_sync_fetches_with_pagination(mock_gmail_service, db_conn):
    """full_sync fetches all message IDs via pagination (handles nextPageToken)."""
    from local_agent.gmail.sync import full_sync

    # Mock paginated list response
    list_call = mock_gmail_service.users().messages().list
    list_call().execute.side_effect = [
        {
            'messages': [
                {'id': 'msg1', 'threadId': 'thread1'},
                {'id': 'msg2', 'threadId': 'thread1'}
            ],
            'nextPageToken': 'page2_token'
        },
        {
            'messages': [
                {'id': 'msg3', 'threadId': 'thread2'}
            ],
        }
    ]

    # Mock messages.get() for individual fetches
    def mock_get_execute(*args, **kwargs):
        return {
            'id': 'msg1',
            'threadId': 'thread1',
            'historyId': '12345',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'alice@example.com'},
                    {'name': 'To', 'value': 'bob@example.com'},
                    {'name': 'Subject', 'value': 'Test'},
                    {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
                ],
                'body': {'data': base64.urlsafe_b64encode(b'Test body').decode()}
            }
        }

    mock_gmail_service.users().messages().get().execute.side_effect = mock_get_execute

    with patch('local_agent.gmail.sync.fetch_message', side_effect=lambda s, mid: mock_get_execute()):
        count = full_sync(mock_gmail_service, db_conn, days_back=30)

    assert count == 3


def test_full_sync_updates_sync_state(mock_gmail_service, db_conn):
    """full_sync updates sync_state with latest historyId."""
    from local_agent.gmail.sync import full_sync
    from local_agent.storage.models import get_sync_state

    mock_gmail_service.users().messages().list().execute.return_value = {
        'messages': [
            {'id': 'msg1', 'threadId': 'thread1'}
        ],
    }

    def mock_get_execute(*args, **kwargs):
        return {
            'id': 'msg1',
            'threadId': 'thread1',
            'historyId': '99999',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'alice@example.com'},
                    {'name': 'Date', 'value': 'Mon, 1 Jan 2024 12:00:00 +0000'}
                ],
                'body': {'data': base64.urlsafe_b64encode(b'Test').decode()}
            }
        }

    with patch('local_agent.gmail.sync.fetch_message', side_effect=lambda s, mid: mock_get_execute()):
        count = full_sync(mock_gmail_service, db_conn, days_back=30)

    sync_state = get_sync_state(db_conn)
    assert sync_state['last_history_id'] == '99999'
    assert sync_state['last_synced_at'] is not None


def test_incremental_sync_fetches_new_messages(mock_gmail_service, db_conn):
    """incremental_sync uses stored historyId to fetch only new messages."""
    from local_agent.gmail.sync import incremental_sync

    # Mock history.list() response
    mock_gmail_service.users().history().list().execute.return_value = {
        'history': [
            {
                'messagesAdded': [
                    {'message': {'id': 'new_msg1'}},
                    {'message': {'id': 'new_msg2'}}
                ]
            }
        ],
        'historyId': '55555'
    }

    def mock_get_execute(*args, **kwargs):
        return {
            'id': 'new_msg1',
            'threadId': 'thread_new',
            'historyId': '55555',
            'payload': {
                'headers': [
                    {'name': 'From', 'value': 'new@example.com'},
                    {'name': 'Date', 'value': 'Thu, 4 Jan 2024 09:00:00 +0000'}
                ],
                'body': {'data': base64.urlsafe_b64encode(b'New message').decode()}
            }
        }

    with patch('local_agent.gmail.sync.fetch_message', side_effect=lambda s, mid: mock_get_execute()):
        count = incremental_sync(mock_gmail_service, db_conn, start_history_id='12345')

    assert count == 2


def test_incremental_sync_fallback_on_404(mock_gmail_service, db_conn):
    """incremental_sync falls back to full_sync on HTTP 404 (expired historyId)."""
    from local_agent.gmail.sync import incremental_sync

    # Mock 404 error
    error_resp = Mock()
    error_resp.status = 404
    http_error = HttpError(resp=error_resp, content=b'historyId expired')

    mock_gmail_service.users().history().list().execute.side_effect = http_error

    count = incremental_sync(mock_gmail_service, db_conn, start_history_id='expired_id')

    assert count == -1  # Signal to caller to do full_sync


def test_sync_messages_calls_incremental_when_history_id_exists(mock_gmail_service, db_conn):
    """sync_messages calls incremental_sync when last_history_id exists."""
    from local_agent.gmail.sync import sync_messages
    from local_agent.storage.models import update_sync_state

    # Set existing sync state
    update_sync_state(db_conn, last_synced_at=1704110400, last_history_id='existing_id')

    with patch('local_agent.gmail.sync.incremental_sync', return_value=5) as mock_incremental:
        count = sync_messages(mock_gmail_service, db_conn, days_back=30)

    mock_incremental.assert_called_once_with(mock_gmail_service, db_conn, 'existing_id')
    assert count == 5


def test_sync_messages_calls_full_sync_when_no_history_id(mock_gmail_service, db_conn):
    """sync_messages calls full_sync when last_history_id is None."""
    from local_agent.gmail.sync import sync_messages

    with patch('local_agent.gmail.sync.full_sync', return_value=10) as mock_full:
        count = sync_messages(mock_gmail_service, db_conn, days_back=30)

    mock_full.assert_called_once_with(mock_gmail_service, db_conn, days_back=30)
    assert count == 10


def test_fetch_message_retries_on_429(mock_gmail_service):
    """fetch_message retries on HttpError 429 (rate limit)."""
    from local_agent.gmail.client import fetch_message

    error_resp = Mock()
    error_resp.status = 429
    http_error = HttpError(resp=error_resp, content=b'Rate limit exceeded')

    # Fail twice, then succeed
    mock_gmail_service.users().messages().get().execute.side_effect = [
        http_error,
        http_error,
        {
            'id': 'msg1',
            'threadId': 'thread1',
            'payload': {
                'headers': [],
                'body': {'data': base64.urlsafe_b64encode(b'Success').decode()}
            }
        }
    ]

    # Note: This test will be slow due to retry backoff
    # In real implementation, fetch_message should retry with exponential backoff
    result = fetch_message(mock_gmail_service, 'msg1')

    assert result['id'] == 'msg1'
