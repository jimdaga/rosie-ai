"""Tests for Gmail label querying."""
import pytest
from unittest.mock import MagicMock
from local_agent.gmail.labels import fetch_gemini_notes


def test_fetch_gemini_notes_returns_messages(mock_labels_response):
    """Should return messages when Gemini label exists."""
    service = MagicMock()

    # Mock labels.list() call
    service.users().labels().list().execute.return_value = mock_labels_response

    # Mock messages.list() call
    service.users().messages().list().execute.return_value = {
        'messages': [
            {'id': 'msg1', 'threadId': 'thread1'},
            {'id': 'msg2', 'threadId': 'thread1'}
        ]
    }

    messages = fetch_gemini_notes(service)

    assert len(messages) == 2
    assert messages[0]['id'] == 'msg1'
    assert messages[1]['id'] == 'msg2'

    # Verify correct label ID was used
    call_kwargs = service.users().messages().list.call_args[1]
    assert 'Label_42' in call_kwargs['labelIds']


def test_fetch_gemini_notes_no_label():
    """Should return empty list when Gemini label does not exist."""
    service = MagicMock()

    # Mock labels.list() with no Gemini label
    service.users().labels().list().execute.return_value = {
        'labels': [
            {'id': 'Label_1', 'name': 'INBOX'},
            {'id': 'Label_2', 'name': 'IMPORTANT'}
        ]
    }

    messages = fetch_gemini_notes(service)

    assert messages == []
    # Should not call messages.list if label not found
    service.users().messages().list.assert_not_called()


def test_fetch_gemini_notes_pagination():
    """Should handle nextPageToken to fetch all pages."""
    service = MagicMock()

    # Mock labels.list()
    service.users().labels().list().execute.return_value = {
        'labels': [{'id': 'Label_42', 'name': 'Gemini'}]
    }

    # Mock messages.list() with pagination
    call_count = [0]
    def mock_execute():
        call_count[0] += 1
        if call_count[0] == 1:
            return {
                'messages': [{'id': 'msg1', 'threadId': 'thread1'}],
                'nextPageToken': 'token123'
            }
        else:
            return {
                'messages': [{'id': 'msg2', 'threadId': 'thread1'}]
            }

    service.users().messages().list().execute = mock_execute

    messages = fetch_gemini_notes(service)

    assert len(messages) == 2
    assert messages[0]['id'] == 'msg1'
    assert messages[1]['id'] == 'msg2'
    assert call_count[0] == 2
