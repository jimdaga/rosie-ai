"""Dashboard page for Rosie — KubeOpenCode-inspired layout."""
import streamlit as st
from datetime import datetime
import humanize

_PRIORITY_LABELS = {"high": "H · High", "medium": "M · Medium", "low": "L · Low"}

from local_agent.storage.models import (
    get_sync_state, get_todo_counts,
    list_todos as db_list_todos,
    create_todo as db_create_todo,
    get_suggestion_count,
)
from local_agent.calendar.client import (
    fetch_today_events, fetch_upcoming_events,
    format_event_time, get_event_duration_minutes, get_event_start
)
from local_agent.auth.oauth import check_calendar_scope

SUGGESTED_QUESTIONS = [
    "Team discussions this week",
    "Recent emails about deadlines",
    "Action items from meetings",
]


def home_page():
    from local_agent.resources import get_vector_store, get_services
    vector_store = get_vector_store()
    conn = get_services()[0]

    # --- Header row ---
    st.title("Dashboard")
    st.caption("Overview of your knowledge base and tasks")

    # --- Stat cards row ---
    todo_counts = get_todo_counts(conn)
    sync_state = get_sync_state(conn)
    chunk_count = vector_store.count()

    if sync_state['last_synced_at']:
        last_sync = datetime.fromtimestamp(sync_state['last_synced_at'])
        sync_display = humanize.naturaltime(last_sync)
    else:
        sync_display = "Never"

    # Compute next meeting display
    calendar_service = st.session_state.get('_calendar_service')
    calendar_available = st.session_state.get('calendar_available', False)
    next_meeting_display = "—"
    if calendar_available and calendar_service:
        try:
            from datetime import timezone
            upcoming = fetch_upcoming_events(calendar_service, days_ahead=1, max_results=5)
            # Filter to only timed events (not all-day)
            timed = [e for e in upcoming if 'dateTime' in e.get('start', {})]
            if timed:
                event_start = get_event_start(timed[0])
                now_utc = datetime.now(timezone.utc)
                delta = event_start - now_utc
                if delta.total_seconds() > 0:
                    total_min = int(delta.total_seconds() / 60)
                    if total_min < 60:
                        next_meeting_display = f"{total_min}min"
                    else:
                        hours = total_min // 60
                        mins = total_min % 60
                        next_meeting_display = f"{hours}h {mins}m"
                else:
                    next_meeting_display = "Now"
            else:
                next_meeting_display = "All done"
        except Exception:
            next_meeting_display = "—"

    s1, s2, s3, s4, s5 = st.columns(5, gap="medium")
    for col, label, value in [
        (s1, "INDEXED CHUNKS", str(chunk_count)),
        (s2, "LAST SYNCED", sync_display),
        (s3, "PENDING TASKS", str(todo_counts['pending'])),
        (s4, "COMPLETED", str(todo_counts['done'])),
        (s5, "NEXT MEETING", next_meeting_display),
    ]:
        with col:
            with st.container(border=True):
                st.caption(label)
                st.markdown(f"<span style='font-size:var(--text-display);font-weight:600;color:var(--text-color);'>{value}</span>",
                            unsafe_allow_html=True)

    st.write("")

    # --- Row 1: Full-width Quick Ask ---
    with st.container(border=True):
        _qa_l, _qa_r = st.columns([4, 1], vertical_alignment="center")
        with _qa_l:
            st.markdown("**Quick Ask**")
        with _qa_r:
            if st.button("Full chat →", key="nav_chat", type="tertiary"):
                st.switch_page(st.session_state["_page_chat"])

        quick_q = st.text_input(
            "Ask a question",
            label_visibility="collapsed",
            placeholder="Ask about your team's work...",
            key="dashboard_quick_ask",
        )
        if quick_q:
            _navigate_to_chat(quick_q)

        # Suggested questions as compact chips
        chip_cols = st.columns(len(SUGGESTED_QUESTIONS))
        for i, q in enumerate(SUGGESTED_QUESTIONS):
            with chip_cols[i]:
                if st.button(f":material/chat: {q}", key=f"suggest_{i}", use_container_width=True):
                    _navigate_to_chat(q)

    st.write("")

    # --- Row 2: Calendar (2/3 width) + Tasks (1/3 width) ---
    col_cal, col_tasks = st.columns([2, 1], gap="medium")

    with col_cal:
        _render_calendar_tile(conn)

    with col_tasks:
        with st.container(border=True):
            _rt_l, _rt_r = st.columns([3, 2], vertical_alignment="center")
            with _rt_l:
                try:
                    pending_count = get_suggestion_count(conn, status='pending')
                except Exception:
                    pending_count = 0
                if pending_count > 0:
                    st.markdown(f"<strong>Recent Tasks</strong> &nbsp;<span style='background:var(--primary-blue);color:white;padding:2px 8px;border-radius:12px;font-size:var(--text-label);'>{pending_count} new</span>", unsafe_allow_html=True)
                else:
                    st.markdown("**Recent Tasks**")
            with _rt_r:
                if st.button("View all →", key="nav_tasks", type="tertiary"):
                    st.session_state.selected_task_id = None
                    st.switch_page(st.session_state["_page_tasks"])

            pending_todos = db_list_todos(conn, status="pending")[:5]
            if pending_todos:
                for todo in pending_todos:
                    priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
                    color = priority_colors.get(todo['priority'], 'gray')
                    source_icon = "🤖 " if todo['source'] == 'ai' else ""
                    label = f":{color}[**{todo['priority'][0].upper()}**] &nbsp; {source_icon}{todo['title']}"
                    if st.button(label, key=f"task_{todo['id']}", use_container_width=True, type="tertiary"):
                        st.session_state.selected_task_id = todo['id']
                        st.switch_page(st.session_state["_page_tasks"])
            else:
                st.markdown(
                    "<div class='empty-state'>No tasks yet</div>",
                    unsafe_allow_html=True,
                )

            # New Task: popover form avoids rerun/widget-key race
            _, btn_center, _ = st.columns([1, 2, 1])
            with btn_center:
                with st.popover(":material/add: New Task", use_container_width=True):
                    new_task = st.text_input("Task title", label_visibility="collapsed", placeholder="Enter task title...", key="home_new_task_input")
                    new_priority = st.selectbox("Priority", ["high", "medium", "low"], index=1, key="home_new_task_priority", label_visibility="collapsed", format_func=lambda p: _PRIORITY_LABELS[p])
                    new_notes = st.text_area("Notes", label_visibility="collapsed", placeholder="Notes (optional)...", key="home_new_task_notes", height=68)
                    if st.button("Add", key="home_add_task_submit", type="primary", use_container_width=True) and new_task:
                        new_id = db_create_todo(conn, title=new_task, source="user", priority=new_priority)
                        if new_notes.strip():
                            from local_agent.storage.models import add_note
                            add_note(conn, new_id, new_notes.strip(), author="user")
                        st.rerun()



def _render_calendar_tile(conn):
    """Render the calendar tile on homepage showing today's events."""
    from datetime import timezone
    calendar_service = st.session_state.get('_calendar_service')
    calendar_available = st.session_state.get('calendar_available', False)

    with st.container(border=True):
        _cal_l, _cal_r = st.columns([3, 2], vertical_alignment="center")
        with _cal_l:
            st.markdown("**Today's Events**")
        with _cal_r:
            if st.button("View all →", key="nav_calendar", type="tertiary"):
                st.switch_page(st.session_state.get("_page_calendar"))

        if not calendar_available:
            st.info("Calendar features require re-authentication. Click Re-authorize in Settings to enable calendar integration.")
            return

        # Fetch ALL of today's events (including past)
        try:
            events = fetch_today_events(calendar_service, max_results=15, include_past=True)
        except Exception as e:
            _show_calendar_error(e)
            return

        if events:
            now = datetime.now(timezone.utc)  # UTC is correct for comparing with event start times
            # Deduplicate: all-day events by summary, timed events by ID
            seen = set()
            unique_events = []
            for event in events:
                is_all_day = 'date' in event.get('start', {})
                if is_all_day:
                    key = f"allday:{event.get('summary', '')}"
                else:
                    key = event.get('id', '')
                if key not in seen:
                    seen.add(key)
                    unique_events.append(event)
            for idx, event in enumerate(unique_events):
                summary = event.get('summary', 'No title')
                time_str = format_event_time(event)
                duration = get_event_duration_minutes(event)
                html_link = event.get('htmlLink', '')

                # Check if event is in the past
                try:
                    event_start = get_event_start(event)
                    is_past = event_start < now and time_str != "All day"
                except Exception:
                    is_past = False

                css_class = "past-event" if is_past else ""
                time_weight = "" if is_past else "font-weight:600;"
                dur_str = f"<span style='font-size:0.85em;color:var(--text-secondary);'>{duration}min</span>" if duration > 0 and time_str != "All day" else ""
                title_html = f"<a href='{html_link}' target='_blank' rel='noopener noreferrer'>{summary}</a>" if html_link else summary

                if is_past:
                    # Past event: row with AI summary button
                    row_l, row_r = st.columns([20, 1], vertical_alignment="center")
                    with row_l:
                        st.markdown(
                            f"<div class='{css_class}' style='display:flex;align-items:center;gap:1rem;padding:0.25rem 0;'>"
                            f"<span style='min-width:5rem;{time_weight}'>{time_str}</span>"
                            f"<span style='flex:1;'>{title_html}</span>"
                            f"<span style='min-width:3rem;text-align:right;'>{dur_str}</span>"
                            f"</div>",
                            unsafe_allow_html=True
                        )
                    with row_r:
                        if st.button("✨", key=f"ai_summary_home_{idx}", help=f"Get AI summary of {summary}"):
                            _navigate_to_chat_meeting(summary, time_str)
                else:
                    st.markdown(
                        f"<div style='display:flex;align-items:center;gap:1rem;padding:0.25rem 0;'>"
                        f"<span style='min-width:5rem;{time_weight}'>{time_str}</span>"
                        f"<span style='flex:1;'>{title_html}</span>"
                        f"<span style='min-width:3rem;text-align:right;'>{dur_str}</span>"
                        f"</div>",
                        unsafe_allow_html=True
                    )
        else:
            st.markdown(
                "<div class='empty-state'>No upcoming events</div>",
                unsafe_allow_html=True
            )


def _show_calendar_error(e: Exception):
    """Show a user-friendly error for calendar API failures."""
    msg = str(e)
    if "accessNotConfigured" in msg or "has not been used in project" in msg:
        st.warning("Google Calendar API is not enabled for this project. Enable it in the [Google Cloud Console](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com) and try again.")
    elif "403" in msg or "forbidden" in msg.lower():
        st.warning("Calendar access denied. Check your Google Cloud project permissions.")
    elif "401" in msg or "invalid_grant" in msg.lower():
        st.warning("Calendar authentication expired. Re-authorize in Settings to reconnect.")
    else:
        st.warning(f"Could not load calendar events. {type(e).__name__}: {e.args[0] if e.args else e}")


def _navigate_to_chat(question: str):
    """Store question in session state and navigate to chat page."""
    if "messages" not in st.session_state:
        st.session_state.messages = []
    st.session_state.messages.append({"role": "user", "content": question})
    st.session_state["_pending_query"] = question
    st.switch_page(st.session_state["_page_chat"])


def _navigate_to_chat_meeting(summary: str, time_str: str, date_str: str = ""):
    """Navigate to chat with a meeting summary prompt and context pill."""
    if not date_str:
        date_str = datetime.now().strftime("%B %d, %Y")
    question = f"Summarize this meeting for me: {summary} on {date_str}"
    st.session_state["_meeting_context"] = {
        "title": summary,
        "time": time_str,
    }
    _navigate_to_chat(question)
