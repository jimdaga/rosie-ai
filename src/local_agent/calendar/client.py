"""Google Calendar API client for live event queries."""
import structlog
from datetime import datetime, timedelta, timezone
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logger = structlog.get_logger()


def build_calendar_service(credentials):
    """Build Google Calendar API v3 service object."""
    return build('calendar', 'v3', credentials=credentials)


def fetch_today_events(service, max_results=5, include_past=False):
    """Fetch events for today in the user's configured timezone.
    If include_past=True, returns ALL events from start of day.
    Otherwise returns only remaining events (now -> end of day).
    Returns list of Calendar API event dicts.
    Used by homepage calendar tile.
    """
    from local_agent.config import start_of_day_local, end_of_day_local
    now = datetime.now(timezone.utc)
    if include_past:
        time_min = start_of_day_local()
    else:
        time_min = now
    end_of_day = end_of_day_local()
    response = service.events().list(
        calendarId='primary',
        timeMin=time_min.isoformat(),
        timeMax=end_of_day.isoformat(),
        singleEvents=True,
        orderBy='startTime',
        maxResults=max_results
    ).execute()
    return response.get('items', [])


def fetch_upcoming_events(service, days_ahead=7, max_results=250):
    """Fetch events for next N days (for calendar page and event linking dropdown).
    Returns list of Calendar API event dicts sorted by startTime.
    """
    now = datetime.now(timezone.utc)
    future = now + timedelta(days=days_ahead)
    response = service.events().list(
        calendarId='primary',
        timeMin=now.isoformat(),
        timeMax=future.isoformat(),
        singleEvents=True,
        orderBy='startTime',
        maxResults=max_results
    ).execute()
    return response.get('items', [])


def fetch_week_events(service, week_start_date, week_end_date, max_results=250):
    """Fetch all events within a date range (inclusive), including past days.
    Used by calendar page to show the full week.
    """
    time_min = datetime(week_start_date.year, week_start_date.month, week_start_date.day, tzinfo=timezone.utc)
    time_max = datetime(week_end_date.year, week_end_date.month, week_end_date.day, tzinfo=timezone.utc) + timedelta(days=1)
    response = service.events().list(
        calendarId='primary',
        timeMin=time_min.isoformat(),
        timeMax=time_max.isoformat(),
        singleEvents=True,
        orderBy='startTime',
        maxResults=max_results
    ).execute()
    return response.get('items', [])


def get_event_by_id(service, event_id):
    """Fetch a single event by ID. Returns event dict or None."""
    try:
        return service.events().get(calendarId='primary', eventId=event_id).execute()
    except HttpError as e:
        if e.resp.status == 404:
            logger.warning("calendar_event_not_found", event_id=event_id)
            return None
        raise


def get_event_start(event):
    """Extract start datetime, handling both timed and all-day events.
    All-day events return midnight UTC. Returns datetime object."""
    start_dt = event['start'].get('dateTime')
    if start_dt:
        return datetime.fromisoformat(start_dt.replace('Z', '+00:00'))
    date_str = event['start']['date']
    return datetime.fromisoformat(f"{date_str}T00:00:00+00:00")


def get_event_end(event):
    """Extract end datetime, handling both timed and all-day events."""
    end_dt = event['end'].get('dateTime')
    if end_dt:
        return datetime.fromisoformat(end_dt.replace('Z', '+00:00'))
    date_str = event['end']['date']
    return datetime.fromisoformat(f"{date_str}T00:00:00+00:00")


def get_event_duration_minutes(event):
    """Calculate event duration in minutes."""
    start = get_event_start(event)
    end = get_event_end(event)
    return int((end - start).total_seconds() / 60)


def format_event_time(event):
    """Format event start time for display. Returns e.g. '2:00 PM' or 'All day'."""
    start_dt = event['start'].get('dateTime')
    if not start_dt:
        return 'All day'
    dt = datetime.fromisoformat(start_dt.replace('Z', '+00:00'))
    return dt.astimezone().strftime('%-I:%M %p')
