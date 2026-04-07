"""Tests for calendar incremental sync with syncToken."""
import pytest
from unittest.mock import Mock, MagicMock
from googleapiclient.errors import HttpError
from local_agent.calendar.sync import sync_calendar_events, _fetch_events_incremental


def test_fetch_events_incremental_without_sync_token_uses_single_events():
    """Test _fetch_events_incremental without sync_token sets singleEvents=True."""
    mock_service = Mock()
    mock_events_resource = Mock()
    mock_list = Mock()

    mock_service.events.return_value = mock_events_resource
    mock_events_resource.list.return_value = mock_list
    mock_list.execute.return_value = {
        'items': [{'id': 'event1', 'summary': 'Test Event'}],
        'nextSyncToken': 'new_token_123'
    }

    events, sync_token = _fetch_events_incremental(mock_service, sync_token=None)

    # Verify singleEvents=True was passed for full sync
    call_args = mock_events_resource.list.call_args
    assert call_args[1]['singleEvents'] is True
    assert 'syncToken' not in call_args[1]
    assert events == [{'id': 'event1', 'summary': 'Test Event'}]
    assert sync_token == 'new_token_123'


def test_fetch_events_incremental_with_sync_token_passes_token():
    """Test _fetch_events_incremental with sync_token passes it to API."""
    mock_service = Mock()
    mock_events_resource = Mock()
    mock_list = Mock()

    mock_service.events.return_value = mock_events_resource
    mock_events_resource.list.return_value = mock_list
    mock_list.execute.return_value = {
        'items': [{'id': 'event2', 'summary': 'Updated Event'}],
        'nextSyncToken': 'new_token_456'
    }

    events, sync_token = _fetch_events_incremental(mock_service, sync_token='old_token_123')

    # Verify syncToken was passed
    call_args = mock_events_resource.list.call_args
    assert call_args[1]['syncToken'] == 'old_token_123'
    assert events == [{'id': 'event2', 'summary': 'Updated Event'}]
    assert sync_token == 'new_token_456'


def test_fetch_events_incremental_410_error_triggers_full_resync():
    """Test 410 error clears sync token and retries with full sync."""
    mock_service = Mock()
    mock_events_resource = Mock()
    mock_list = Mock()

    mock_service.events.return_value = mock_events_resource
    mock_events_resource.list.return_value = mock_list

    # First call with syncToken raises 410
    mock_resp = Mock()
    mock_resp.status = 410
    http_error = HttpError(mock_resp, b'Sync token invalid')

    # Second call (full sync) succeeds
    call_count = 0

    def execute_side_effect():
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise http_error
        else:
            return {
                'items': [{'id': 'event3', 'summary': 'Full Sync Event'}],
                'nextSyncToken': 'fresh_token_789'
            }

    mock_list.execute.side_effect = execute_side_effect

    events, sync_token = _fetch_events_incremental(mock_service, sync_token='expired_token')

    # Verify retry happened (2 calls total)
    assert call_count == 2
    assert events == [{'id': 'event3', 'summary': 'Full Sync Event'}]
    assert sync_token == 'fresh_token_789'


def test_sync_calendar_events_stores_new_sync_token():
    """Test sync_calendar_events stores new sync token in DB."""
    mock_service = Mock()
    mock_vector_store = Mock()
    mock_conn = Mock()

    # Mock DB queries
    mock_cursor = Mock()
    mock_cursor.fetchone.return_value = None  # No existing token
    mock_conn.execute.return_value = mock_cursor

    # Mock calendar API response
    mock_events_resource = Mock()
    mock_list = Mock()
    mock_service.events.return_value = mock_events_resource
    mock_events_resource.list.return_value = mock_list
    mock_list.execute.return_value = {
        'items': [
            {'id': 'event1', 'summary': 'Event 1', 'start': {'dateTime': '2026-04-07T10:00:00Z'}, 'end': {'dateTime': '2026-04-07T11:00:00Z'}}
        ],
        'nextSyncToken': 'token_abc_123'
    }

    count = sync_calendar_events(mock_service, mock_vector_store, mock_conn)

    # Verify token was stored
    insert_call = [call for call in mock_conn.execute.call_args_list if 'INSERT OR REPLACE' in str(call)]
    assert len(insert_call) == 1
    assert 'sync_token' in str(insert_call[0])
    assert 'token_abc_123' in str(insert_call[0])

    # Verify chunks were added
    assert mock_vector_store.add_chunks.called
    assert count == 1


def test_sync_calendar_events_skips_cancelled_events():
    """Test sync_calendar_events filters out events with status='cancelled'."""
    mock_service = Mock()
    mock_vector_store = Mock()
    mock_conn = Mock()

    # Mock DB queries
    mock_cursor = Mock()
    mock_cursor.fetchone.return_value = None
    mock_conn.execute.return_value = mock_cursor

    # Mock calendar API response with cancelled event
    mock_events_resource = Mock()
    mock_list = Mock()
    mock_service.events.return_value = mock_events_resource
    mock_events_resource.list.return_value = mock_list
    mock_list.execute.return_value = {
        'items': [
            {'id': 'event1', 'summary': 'Active Event', 'status': 'confirmed', 'start': {'dateTime': '2026-04-07T10:00:00Z'}, 'end': {'dateTime': '2026-04-07T11:00:00Z'}},
            {'id': 'event2', 'summary': 'Cancelled Event', 'status': 'cancelled', 'start': {'dateTime': '2026-04-07T14:00:00Z'}, 'end': {'dateTime': '2026-04-07T15:00:00Z'}},
        ],
        'nextSyncToken': 'token_def_456'
    }

    count = sync_calendar_events(mock_service, mock_vector_store, mock_conn)

    # Verify only 1 chunk was added (cancelled event skipped)
    assert count == 1
    chunks_added = mock_vector_store.add_chunks.call_args[0][0]
    assert len(chunks_added) == 1
    assert 'Active Event' in chunks_added[0][0]
