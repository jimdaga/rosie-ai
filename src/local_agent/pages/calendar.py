"""Calendar page with weekly grid view."""
import streamlit as st
from datetime import datetime, timedelta
from local_agent.calendar.client import (
    fetch_upcoming_events, get_event_start, get_event_end,
    format_event_time, get_event_duration_minutes
)

# CSS for weekly calendar grid
_CALENDAR_CSS = """
<style>
.calendar-grid {
    display: grid;
    grid-template-columns: 60px repeat(7, 1fr);
    gap: 1px;
    background-color: #e0e0e0;
    border: 1px solid #ccc;
    border-radius: 4px;
    overflow: hidden;
}
.time-slot {
    background: #f9f9f9;
    padding: 8px 4px;
    font-size: 0.8em;
    color: #666;
    text-align: right;
    min-height: 60px;
    border-right: 2px solid #ccc;
}
.day-header {
    background: #4285f4;
    color: white;
    padding: 12px 8px;
    font-weight: bold;
    text-align: center;
    font-size: 0.9em;
}
.day-header.today {
    background: #1a73e8;
    border-bottom: 3px solid #fbbc04;
}
.event-cell {
    background: white;
    padding: 2px;
    min-height: 60px;
    position: relative;
    vertical-align: top;
}
.event-block {
    background: #e3f2fd;
    border-left: 3px solid #1976d2;
    padding: 4px 6px;
    margin: 2px;
    font-size: 0.82em;
    border-radius: 2px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.event-block a {
    color: #1565c0;
    text-decoration: none;
}
.event-block a:hover {
    text-decoration: underline;
}
.event-block small {
    color: #666;
    font-size: 0.85em;
}
.corner-cell {
    background: #f9f9f9;
    border-right: 2px solid #ccc;
}
@media (max-width: 768px) {
    .calendar-grid {
        grid-template-columns: 50px repeat(7, 1fr);
    }
    .event-block { font-size: 0.75em; padding: 2px 4px; }
    .day-header { padding: 8px 4px; font-size: 0.8em; }
}
</style>
"""


def calendar_page():
    """Render weekly calendar grid view."""
    calendar_service = st.session_state.get('_calendar_service')
    calendar_available = st.session_state.get('calendar_available', False)

    st.title("Calendar")
    st.caption("Your weekly schedule")

    if not calendar_available:
        st.info("Calendar features require re-authentication. Go to Settings to re-authorize with calendar permissions.")
        return

    # Determine current week (Monday start)
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())  # Monday
    days = [(week_start + timedelta(days=i)) for i in range(7)]

    # Week navigation
    nav_col1, nav_col2, nav_col3 = st.columns([1, 3, 1])
    with nav_col1:
        if st.button(":material/chevron_left: Prev", key="prev_week"):
            st.session_state['_cal_week_offset'] = st.session_state.get('_cal_week_offset', 0) - 1
            st.rerun()
    with nav_col2:
        offset = st.session_state.get('_cal_week_offset', 0)
        adjusted_start = week_start + timedelta(weeks=offset)
        adjusted_days = [(adjusted_start + timedelta(days=i)) for i in range(7)]
        st.markdown(f"**{adjusted_start.strftime('%b %d')} - {adjusted_days[-1].strftime('%b %d, %Y')}**",
                    help="Week view")
    with nav_col3:
        if st.button("Next :material/chevron_right:", key="next_week"):
            st.session_state['_cal_week_offset'] = st.session_state.get('_cal_week_offset', 0) + 1
            st.rerun()

    # Use adjusted days for rendering
    offset = st.session_state.get('_cal_week_offset', 0)
    if offset != 0:
        adjusted_start = week_start + timedelta(weeks=offset)
        days = [(adjusted_start + timedelta(days=i)) for i in range(7)]

    # Fetch events for the displayed week
    try:
        # Fetch events covering the full week
        from datetime import timezone
        week_end = days[-1] + timedelta(days=1)
        all_events = fetch_upcoming_events(calendar_service, days_ahead=7 + abs(offset) * 7, max_results=250)
        # Filter to just the displayed week
        events = []
        for e in all_events:
            try:
                start = get_event_start(e).date()
                if days[0] <= start <= days[-1]:
                    events.append(e)
            except (KeyError, ValueError):
                continue
    except Exception as e:
        msg = str(e)
        if "accessNotConfigured" in msg or "has not been used in project" in msg:
            st.warning("Google Calendar API is not enabled for this project. Enable it in the [Google Cloud Console](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) and try again.")
        elif "403" in msg or "forbidden" in msg.lower():
            st.warning("Calendar access denied. Check your Google Cloud project permissions.")
        elif "401" in msg or "invalid_grant" in msg.lower():
            st.warning("Calendar authentication expired. Re-authorize in Settings to reconnect.")
        else:
            st.warning(f"Could not load calendar events. {type(e).__name__}: {e.args[0] if e.args else e}")
        return

    # Build event lookup: day -> hour -> list of events
    event_grid = {}
    for day in days:
        event_grid[day] = {}
        for hour in range(8, 18):
            event_grid[day][hour] = []

    for event in events:
        try:
            start = get_event_start(event)
            start_date = start.date()
            start_hour = start.hour if start.hour >= 8 else 8
            if start_date in event_grid and start_hour in event_grid[start_date]:
                event_grid[start_date][start_hour].append(event)
        except (KeyError, ValueError):
            continue

    # Render grid with custom HTML
    st.markdown(_CALENDAR_CSS, unsafe_allow_html=True)

    grid_html = '<div class="calendar-grid">'

    # Corner cell + day headers
    grid_html += '<div class="corner-cell"></div>'
    for day in days:
        is_today = day == today
        cls = 'day-header today' if is_today else 'day-header'
        grid_html += f'<div class="{cls}">{day.strftime("%a %m/%d")}</div>'

    # Time rows (8am - 5pm)
    for hour in range(8, 18):
        hour_label = f"{hour}:00" if hour <= 12 else f"{hour-12}:00p"
        if hour == 12:
            hour_label = "12:00p"
        elif hour < 12:
            hour_label = f"{hour}:00a"
        grid_html += f'<div class="time-slot">{hour_label}</div>'

        for day in days:
            day_events = event_grid.get(day, {}).get(hour, [])
            events_html = ''
            for ev in day_events:
                summary = ev.get('summary', 'No title')
                html_link = ev.get('htmlLink', '')
                duration = get_event_duration_minutes(ev)
                dur_str = f"{duration}min" if duration > 0 else ""

                if html_link:
                    events_html += (
                        f'<div class="event-block">'
                        f'<a href="{html_link}" target="_blank" rel="noopener noreferrer">{summary}</a>'
                        f'<br/><small>{dur_str}</small></div>'
                    )
                else:
                    events_html += (
                        f'<div class="event-block">{summary}'
                        f'<br/><small>{dur_str}</small></div>'
                    )

            grid_html += f'<div class="event-cell">{events_html}</div>'

    grid_html += '</div>'
    st.markdown(grid_html, unsafe_allow_html=True)

    # Empty state
    if not events:
        st.markdown(
            "<div style='text-align:center; padding:2rem; opacity:0.6;'>"
            "No events this week<br/>Your calendar is clear for the next 7 days.</div>",
            unsafe_allow_html=True
        )

    # External link
    st.markdown("")
    if st.button(":material/open_in_new: Go to Google Calendar", key="open_gcal", type="tertiary"):
        st.markdown(
            "<script>window.open('https://calendar.google.com', '_blank')</script>",
            unsafe_allow_html=True
        )
