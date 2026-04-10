"""Calendar page with weekly grid view."""
import streamlit as st
from datetime import datetime, timedelta, timezone
from local_agent.calendar.client import (
    fetch_week_events, get_event_start, get_event_end,
    format_event_time, get_event_duration_minutes
)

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
    offset = st.session_state.get('_cal_week_offset', 0)
    adjusted_start = week_start + timedelta(weeks=offset)
    adjusted_friday = adjusted_start + timedelta(days=4)

    # Row 1: centered date
    date_label = f"{adjusted_start.strftime('%b %d')} - {adjusted_friday.strftime('%b %d, %Y')}"
    st.markdown(
        f"<div style='text-align: center; font-weight: 600; font-size: 1.1rem;'>{date_label}</div>",
        unsafe_allow_html=True
    )

    # Row 2: prev / today / next (today column always same width, button hidden when on current week)
    nav_prev, nav_today, nav_next = st.columns([1, 1, 1], vertical_alignment="center")
    with nav_prev:
        if st.button(":material/chevron_left: Prev", key="prev_week", use_container_width=True):
            st.session_state['_cal_week_offset'] = offset - 1
            st.rerun()
    with nav_today:
        if offset != 0:
            if st.button(":material/today: Today", key="today_btn", use_container_width=True, type="primary"):
                st.session_state['_cal_week_offset'] = 0
                st.rerun()
    with nav_next:
        if st.button("Next :material/chevron_right:", key="next_week", use_container_width=True):
            st.session_state['_cal_week_offset'] = offset + 1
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

        now_utc = datetime.now(timezone.utc)
        past_meetings = []

        for day in days:
            day_events = event_grid.get(day, {}).get(hour, [])
            events_html = ''
            for ev in day_events:
                summary = ev.get('summary', 'No title')
                html_link = ev.get('htmlLink', '')
                duration = get_event_duration_minutes(ev)
                dur_str = f"{duration}min" if duration > 0 else ""

                # Check if past
                try:
                    ev_start = get_event_start(ev)
                    is_past = ev_start < now_utc
                except Exception:
                    is_past = False

                if is_past:
                    past_meetings.append((summary, format_event_time(ev), ev_start))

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

    # Past meetings with AI summary buttons
    if past_meetings:
        # Deduplicate by title+time
        seen = set()
        unique_past = []
        for title, time_str, start_dt in past_meetings:
            key = f"{title}:{time_str}"
            if key not in seen:
                seen.add(key)
                unique_past.append((title, time_str, start_dt))

        # Sort by start time descending (most recent first)
        unique_past.sort(key=lambda x: x[2], reverse=True)

        st.markdown("")
        st.markdown("**Past Meetings** — click ✨ for an AI summary")
        for idx, (title, time_str, _) in enumerate(unique_past):
            col_title, col_btn = st.columns([20, 1], vertical_alignment="center")
            with col_title:
                st.markdown(
                    f"<div style='display:flex;align-items:center;gap:0.75rem;padding:0.15rem 0;opacity:0.6;'>"
                    f"<span style='min-width:5rem;font-size:0.9em;'>{time_str}</span>"
                    f"<span style='flex:1;'>{title}</span>"
                    f"</div>",
                    unsafe_allow_html=True
                )
            with col_btn:
                if st.button("✨", key=f"ai_summary_cal_{idx}", help=f"Get AI summary of {title}"):
                    _navigate_to_chat_meeting(title, time_str)

    # External link
    st.markdown("")
    st.link_button(":material/open_in_new: Go to Google Calendar", "https://calendar.google.com", type="tertiary")


def _navigate_to_chat_meeting(summary: str, time_str: str):
    """Navigate to chat with a meeting summary prompt and context pill."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    question = f"Summarize this meeting for me: {summary}"
    st.session_state["_meeting_context"] = {
        "title": summary,
        "time": time_str,
    }
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state["_pending_query"] = question
    st.switch_page(st.session_state["_page_chat"])
