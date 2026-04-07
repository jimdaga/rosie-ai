"""Calendar page with weekly grid view."""
import streamlit as st
from datetime import datetime, timedelta
from local_agent.calendar.client import (
    fetch_week_events, get_event_start, get_event_end,
    format_event_time, get_event_duration_minutes
)

# CSS for weekly calendar grid — dark mode aware
_CALENDAR_CSS = """
<style>
.calendar-grid {
    display: grid;
    grid-template-columns: 60px repeat(5, 1fr);
    gap: 1px;
    background-color: rgba(128, 128, 128, 0.3);
    border: 1px solid rgba(128, 128, 128, 0.3);
    border-radius: 4px;
    overflow: hidden;
}
.time-slot {
    background: var(--background-color, #1a1a2e);
    padding: 8px 4px;
    font-size: 0.8em;
    color: rgba(128, 128, 128, 0.8);
    text-align: right;
    min-height: 60px;
    border-right: 2px solid rgba(128, 128, 128, 0.3);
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
    background: var(--background-color, #1a1a2e);
    padding: 2px;
    min-height: 60px;
    position: relative;
    vertical-align: top;
}
.event-block {
    background: rgba(66, 133, 244, 0.15);
    border-left: 3px solid #4285f4;
    padding: 4px 6px;
    margin: 2px;
    font-size: 0.82em;
    border-radius: 2px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}
.event-block a {
    color: #8ab4f8;
    text-decoration: none;
}
.event-block a:hover {
    text-decoration: underline;
}
.event-block small {
    color: rgba(128, 128, 128, 0.8);
    font-size: 0.85em;
}
.corner-cell {
    background: var(--background-color, #1a1a2e);
    border-right: 2px solid rgba(128, 128, 128, 0.3);
}
@media (max-width: 768px) {
    .calendar-grid {
        grid-template-columns: 50px repeat(5, 1fr);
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

    # Determine current week (Monday start, weekdays only)
    today = datetime.now().date()
    week_start = today - timedelta(days=today.weekday())  # Monday

    # Week navigation
    nav_col1, nav_col2, nav_col3, nav_col4 = st.columns([1, 1, 3, 1], vertical_alignment="center")
    with nav_col1:
        if st.button(":material/chevron_left: Prev", key="prev_week", use_container_width=True):
            st.session_state['_cal_week_offset'] = st.session_state.get('_cal_week_offset', 0) - 1
            st.rerun()
    with nav_col2:
        offset = st.session_state.get('_cal_week_offset', 0)
        if offset != 0:
            if st.button("Today", key="today_btn", use_container_width=True):
                st.session_state['_cal_week_offset'] = 0
                st.rerun()
    with nav_col3:
        offset = st.session_state.get('_cal_week_offset', 0)
        adjusted_start = week_start + timedelta(weeks=offset)
        adjusted_friday = adjusted_start + timedelta(days=4)
        st.markdown(
            f"<div style='text-align: center; font-weight: 600;'>"
            f"{adjusted_start.strftime('%b %d')} - {adjusted_friday.strftime('%b %d, %Y')}</div>",
            unsafe_allow_html=True
        )
    with nav_col4:
        if st.button("Next :material/chevron_right:", key="next_week", use_container_width=True):
            st.session_state['_cal_week_offset'] = st.session_state.get('_cal_week_offset', 0) + 1
            st.rerun()

    # Compute displayed days (Mon-Fri only)
    offset = st.session_state.get('_cal_week_offset', 0)
    adjusted_start = week_start + timedelta(weeks=offset)
    days = [(adjusted_start + timedelta(days=i)) for i in range(5)]  # Mon-Fri

    # Fetch events for the displayed week (including past days)
    try:
        events = fetch_week_events(calendar_service, days[0], days[-1])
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

    # Separate all-day vs timed events, build grid lookup
    all_day_events = {day: [] for day in days}
    event_grid = {}
    for day in days:
        event_grid[day] = {}
        for hour in range(8, 18):
            event_grid[day][hour] = []

    for event in events:
        try:
            is_all_day = 'date' in event.get('start', {})
            start = get_event_start(event)
            start_date = start.date()
            if start_date not in event_grid:
                continue
            if is_all_day:
                all_day_events[start_date].append(event)
            else:
                start_hour = start.hour if start.hour >= 8 else 8
                if start_hour in event_grid[start_date]:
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

    # All-day row
    grid_html += '<div class="time-slot">All day</div>'
    for day in days:
        day_all_day = all_day_events.get(day, [])
        events_html = ''
        for ev in day_all_day:
            summary = ev.get('summary', 'No title')
            html_link = ev.get('htmlLink', '')
            if html_link:
                events_html += (
                    f'<div class="event-block">'
                    f'<a href="{html_link}" target="_blank" rel="noopener noreferrer">{summary}</a></div>'
                )
            else:
                events_html += f'<div class="event-block">{summary}</div>'
        grid_html += f'<div class="event-cell">{events_html}</div>'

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
            "No events this week<br/>Your calendar is clear.</div>",
            unsafe_allow_html=True
        )

    # External link
    st.markdown("")
    if st.button(":material/open_in_new: Go to Google Calendar", key="open_gcal", type="tertiary"):
        st.markdown(
            "<script>window.open('https://calendar.google.com', '_blank')</script>",
            unsafe_allow_html=True
        )
