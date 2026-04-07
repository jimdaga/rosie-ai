import pytest
from datetime import datetime
from unittest.mock import MagicMock
from googleapiclient.errors import HttpError


def test_get_event_start_timed_event(sample_calendar_event):
    """Test get_event_start with timed event returns correct datetime."""
    from local_agent.calendar.client import get_event_start

    start_dt = get_event_start(sample_calendar_event)

    assert isinstance(start_dt, datetime)
    # Event is at 2026-04-07T14:00:00-04:00
    assert start_dt.hour == 14 or start_dt.hour == 18  # Depends on UTC conversion


def test_get_event_start_allday_event(sample_allday_event):
    """Test get_event_start with all-day event returns midnight UTC."""
    from local_agent.calendar.client import get_event_start

    start_dt = get_event_start(sample_allday_event)

    assert isinstance(start_dt, datetime)
    assert start_dt.hour == 0
    assert start_dt.minute == 0
    assert start_dt.second == 0


def test_get_event_duration_minutes(sample_calendar_event):
    """Test get_event_duration_minutes returns correct duration."""
    from local_agent.calendar.client import get_event_duration_minutes

    duration = get_event_duration_minutes(sample_calendar_event)

    assert duration == 60  # 1 hour event


def test_format_event_time_timed_event(sample_calendar_event):
    """Test format_event_time returns formatted time string."""
    from local_agent.calendar.client import format_event_time

    time_str = format_event_time(sample_calendar_event)

    assert isinstance(time_str, str)
    assert time_str != 'All day'
    # Should contain time like "2:00 PM"
    assert 'M' in time_str


def test_format_event_time_allday_event(sample_allday_event):
    """Test format_event_time returns 'All day' for all-day events."""
    from local_agent.calendar.client import format_event_time

    time_str = format_event_time(sample_allday_event)

    assert time_str == 'All day'


def test_get_event_by_id_not_found():
    """Test get_event_by_id returns None on 404 error."""
    from local_agent.calendar.client import get_event_by_id

    # Mock service
    mock_service = MagicMock()

    # Create mock HttpError with 404 status
    mock_resp = MagicMock()
    mock_resp.status = 404
    http_error = HttpError(resp=mock_resp, content=b'Not found')

    mock_service.events().get().execute.side_effect = http_error

    result = get_event_by_id(mock_service, 'nonexistent_id')

    assert result is None


def test_get_event_end_timed_event(sample_calendar_event):
    """Test get_event_end with timed event returns correct datetime."""
    from local_agent.calendar.client import get_event_end

    end_dt = get_event_end(sample_calendar_event)

    assert isinstance(end_dt, datetime)
    # Event ends at 2026-04-07T15:00:00-04:00
    assert end_dt.hour == 15 or end_dt.hour == 19  # Depends on UTC conversion


def test_get_event_end_allday_event(sample_allday_event):
    """Test get_event_end with all-day event returns midnight UTC."""
    from local_agent.calendar.client import get_event_end

    end_dt = get_event_end(sample_allday_event)

    assert isinstance(end_dt, datetime)
    assert end_dt.hour == 0
    assert end_dt.minute == 0
