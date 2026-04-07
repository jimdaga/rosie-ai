"""Tests for calendar event RAG formatting."""
import pytest
from local_agent.calendar.formatter import format_event_for_rag


def test_format_timed_event_returns_text_metadata_tuple():
    """Test format_event_for_rag with timed event returns correct tuple."""
    event = {
        'id': 'event123',
        'summary': 'Team Standup',
        'description': 'Daily sync meeting',
        'start': {'dateTime': '2026-04-07T10:00:00-04:00'},
        'end': {'dateTime': '2026-04-07T10:30:00-04:00'},
        'htmlLink': 'https://calendar.google.com/event?eid=event123',
        'attendees': [
            {'email': 'alice@example.com'},
            {'email': 'bob@example.com'}
        ]
    }

    text, metadata = format_event_for_rag(event)

    # Text contains summary, description, and attendees
    assert 'Team Standup' in text
    assert 'Daily sync meeting' in text
    assert 'Attendees:' in text
    assert 'alice@example.com' in text

    # Metadata structure
    assert metadata['source_type'] == 'calendar_event'
    assert metadata['event_id'] == 'event123'
    assert metadata['summary'] == 'Team Standup'
    assert metadata['start_time'] == '2026-04-07T10:00:00-04:00'
    assert metadata['end_time'] == '2026-04-07T10:30:00-04:00'
    assert 'alice@example.com' in metadata['attendees']
    assert metadata['event_url'] == 'https://calendar.google.com/event?eid=event123'
    assert metadata['content_hash']  # Non-empty hash
    assert len(metadata['content_hash']) == 64  # SHA256 hex


def test_format_event_with_attendees_includes_attendee_list():
    """Test event with attendees includes 'Attendees:' in text."""
    event = {
        'id': 'event456',
        'summary': 'Design Review',
        'start': {'dateTime': '2026-04-07T14:00:00Z'},
        'end': {'dateTime': '2026-04-07T15:00:00Z'},
        'attendees': [
            {'email': 'designer@example.com'},
            {'email': 'pm@example.com'}
        ]
    }

    text, metadata = format_event_for_rag(event)

    assert 'Attendees:' in text
    assert 'designer@example.com' in text
    assert 'pm@example.com' in text
    assert metadata['attendees'] == 'designer@example.com,pm@example.com'


def test_format_event_missing_description_has_only_summary():
    """Test event without description only includes summary in text."""
    event = {
        'id': 'event789',
        'summary': 'Quick Check-in',
        'start': {'dateTime': '2026-04-07T16:00:00Z'},
        'end': {'dateTime': '2026-04-07T16:15:00Z'},
    }

    text, metadata = format_event_for_rag(event)

    assert text == 'Quick Check-in'
    assert metadata['summary'] == 'Quick Check-in'
    assert metadata['attendees'] == ''


def test_format_allday_event_uses_date_field():
    """Test all-day event uses start.date instead of start.dateTime."""
    event = {
        'id': 'allday123',
        'summary': 'Team Offsite',
        'start': {'date': '2026-04-10'},
        'end': {'date': '2026-04-11'},
    }

    text, metadata = format_event_for_rag(event)

    assert text == 'Team Offsite'
    assert metadata['start_time'] == '2026-04-10'
    assert metadata['end_time'] == '2026-04-11'


def test_format_event_content_hash_uniqueness():
    """Test that different events produce different content hashes."""
    event1 = {
        'id': 'event1',
        'summary': 'Meeting A',
        'start': {'dateTime': '2026-04-07T10:00:00Z'},
        'end': {'dateTime': '2026-04-07T11:00:00Z'},
    }
    event2 = {
        'id': 'event2',
        'summary': 'Meeting B',
        'start': {'dateTime': '2026-04-07T14:00:00Z'},
        'end': {'dateTime': '2026-04-07T15:00:00Z'},
    }

    _, meta1 = format_event_for_rag(event1)
    _, meta2 = format_event_for_rag(event2)

    assert meta1['content_hash'] != meta2['content_hash']
