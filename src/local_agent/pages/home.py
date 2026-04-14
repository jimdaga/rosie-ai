"""Dashboard page for Rosie."""
import streamlit as st
from datetime import datetime, timezone

_PRIORITY_LABELS = {"high": "H · High", "medium": "M · Medium", "low": "L · Low"}

from local_agent.storage.models import (
    get_todo_counts,
    list_todos as db_list_todos,
    create_todo as db_create_todo,
    add_note,
    get_suggestion_count,
)


@st.dialog("New Task")
def _new_task_dialog():
    """Modal dialog for creating a new task."""
    from datetime import date
    from local_agent.resources import get_services
    conn = get_services()[0]

    new_task = st.text_input("Title", placeholder="What needs to be done?", key="home_dialog_task_title")
    new_desc = st.text_area("Description (optional)", placeholder="Add details...", key="home_dialog_task_desc", height=80)
    _pri_col, _due_col = st.columns(2)
    with _pri_col:
        new_priority = st.selectbox(
            "Priority", ["high", "medium", "low"], index=1,
            format_func=lambda p: _PRIORITY_LABELS[p], key="home_dialog_task_priority"
        )
    with _due_col:
        new_due = st.date_input("Due date", value=None, key="home_dialog_task_due", min_value=date.today())
    new_notes = st.text_area("Notes (optional)", placeholder="Add a note...", key="home_dialog_task_notes", height=68)

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Create", type="primary", use_container_width=True) and new_task:
            due_ts = int(datetime.combine(new_due, datetime.min.time()).timestamp()) if new_due else None
            desc = new_desc.strip() if new_desc else None
            new_id = db_create_todo(conn, title=new_task, source="user", priority=new_priority, due_date=due_ts, description=desc)
            if new_notes.strip():
                add_note(conn, new_id, new_notes.strip(), author="user")
            st.rerun()
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.rerun()
from local_agent.calendar.client import (
    fetch_today_events, fetch_upcoming_events,
    format_event_time, get_event_duration_minutes, get_event_start
)

from local_agent.config import get_quick_prompts


def home_page():
    from local_agent.resources import get_vector_store, get_services, get_mcp_client
    vector_store = get_vector_store()
    conn, _calendar_service = get_services()

    st.title("Dashboard")
    st.caption(datetime.now().strftime("%A, %B %d, %Y"))

    # --- Stat cards ---
    todo_counts = get_todo_counts(conn)

    # Next meeting
    calendar_service = st.session_state.get('_calendar_service')
    calendar_available = st.session_state.get('calendar_available', False)
    next_meeting_display = "—"
    next_meeting_name = ""
    if calendar_available and calendar_service:
        try:
            upcoming = fetch_upcoming_events(calendar_service, days_ahead=1, max_results=5)
            timed = [e for e in upcoming if 'dateTime' in e.get('start', {})]
            if timed:
                next_meeting_name = timed[0].get('summary', '')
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

    # MCP server count
    try:
        mcp_client, _loop = get_mcp_client(conn, vector_store)
        mcp_count = len(mcp_client.connected_servers)
        mcp_display = f"{mcp_count}"
    except Exception:
        mcp_display = "—"

    # Stat cards with secondary info (ROSA-style)
    stats = [
        ("IN PROGRESS", str(todo_counts['in_progress']), "var(--primary-blue)", ""),
        ("PENDING", str(todo_counts['pending']), "#9575CD", ""),
        ("NEXT MEETING", next_meeting_display, "#fbbc04", next_meeting_name),
        ("MCP SERVERS", mcp_display, "var(--success-green)", "connected"),
    ]

    cols = st.columns(len(stats), gap="medium")
    for col, (label, value, color, secondary) in zip(cols, stats):
        with col:
            with st.container(border=True):
                st.markdown(
                    f"<div style='font-size:0.7rem;text-transform:uppercase;letter-spacing:0.05em;opacity:0.5;margin-bottom:0.25rem;'>{label}</div>"
                    f"<div style='font-size:1.75rem;font-weight:600;color:{color};line-height:1.2;'>{value}</div>"
                    f"<div style='font-size:0.75rem;opacity:0.4;margin-top:0.15rem;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;'>{secondary or '&nbsp;'}</div>",
                    unsafe_allow_html=True,
                )

    # CSS-only colored top borders for stat cards (survives Streamlit reruns)
    # Targets the first 4-column row's bordered containers by column position
    _stat_row = '[data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"]:nth-child(4):last-child)'
    # Target only the inner bordered stVerticalBlock (not the outer wrapper)
    _bordered = '[data-testid="stLayoutWrapper"] > [data-testid="stVerticalBlock"]'
    _shadow = "0 2px 6px rgba(0,0,0,0.18), 0 1px 2px rgba(0,0,0,0.12)"
    _hover_shadow = "0 4px 12px rgba(0,0,0,0.25), 0 2px 4px rgba(0,0,0,0.15)"
    st.html(f"""<style>
    /* Stat card accent bars + shadow */
    {_stat_row} > [data-testid="stColumn"]:nth-child(1) {_bordered} {{
        box-shadow: inset 0 3px 0 0 var(--primary-blue), {_shadow} !important;
    }}
    {_stat_row} > [data-testid="stColumn"]:nth-child(2) {_bordered} {{
        box-shadow: inset 0 3px 0 0 #9575CD, {_shadow} !important;
    }}
    {_stat_row} > [data-testid="stColumn"]:nth-child(3) {_bordered} {{
        box-shadow: inset 0 3px 0 0 #fbbc04, {_shadow} !important;
    }}
    {_stat_row} > [data-testid="stColumn"]:nth-child(4) {_bordered} {{
        box-shadow: inset 0 3px 0 0 var(--success-green), {_shadow} !important;
    }}

    /* Hover lift for stat cards */
    {_stat_row} > [data-testid="stColumn"] {_bordered}:hover {{
        transform: translateY(-1px);
    }}

    /* Quick Ask accent + shadow */
    {_bordered}:has([data-testid="stTextInput"]) {{
        box-shadow: inset 0 3px 0 0 var(--accent-teal), {_shadow} !important;
    }}

    /* Schedule tile accent + shadow */
    {_bordered}:has(a[href*="google.com/calendar"]) {{
        box-shadow: inset 0 3px 0 0 var(--accent-teal), {_shadow} !important;
    }}

    /* Tasks tile accent + shadow */
    {_bordered}:has([data-testid="stBaseButton-primary"]) {{
        box-shadow: inset 0 3px 0 0 var(--accent-teal), {_shadow} !important;
    }}

    /* Hover lift for content tiles */
    {_bordered}:has([data-testid="stTextInput"]):hover,
    {_bordered}:has(a[href*="google.com/calendar"]):hover,
    {_bordered}:has([data-testid="stBaseButton-primary"]):hover {{
        box-shadow: inset 0 3px 0 0 var(--accent-teal), {_hover_shadow} !important;
        transform: translateY(-1px);
    }}
    </style>""")

    # --- Quick Ask section ---
    st.markdown("<div class='section-divider'>Quick Ask</div>", unsafe_allow_html=True)

    with st.container(border=True):
        _qa_l, _qa_r = st.columns([4, 1], vertical_alignment="center")
        with _qa_l:
            quick_q = st.text_input(
                "Ask a question",
                label_visibility="collapsed",
                placeholder="Ask Rosie about your emails, meetings, or tasks...",
                key="dashboard_quick_ask",
            )
        with _qa_r:
            if st.button("Full chat →", key="nav_chat", type="tertiary"):
                st.switch_page(st.session_state["_page_chat"])

        if quick_q:
            _navigate_to_chat(quick_q)

        quick_prompts = get_quick_prompts()
        if quick_prompts:
            for row_start in range(0, len(quick_prompts), 3):
                row = quick_prompts[row_start:row_start + 3]
                chip_cols = st.columns(3)
                for j, prompt in enumerate(row):
                    with chip_cols[j]:
                        label = prompt.get("summary") or prompt["text"]
                        if st.button(f":material/chat: {label}", key=f"suggest_{row_start + j}", use_container_width=True):
                            _navigate_to_chat(prompt['text'])

    # --- Calendar + Tasks section ---
    st.markdown("<div class='section-divider'>Today</div>", unsafe_allow_html=True)

    col_cal, col_tasks = st.columns([3, 2], gap="medium")

    with col_cal:
        _render_calendar_tile()

    with col_tasks:
        _render_tasks_tile(conn)


def _render_calendar_tile():
    """Render today's schedule tile."""
    calendar_service = st.session_state.get('_calendar_service')
    calendar_available = st.session_state.get('calendar_available', False)

    with st.container(border=True):
        _cal_l, _cal_r = st.columns([3, 2], vertical_alignment="center")
        with _cal_l:
            st.markdown("**Schedule**")
        with _cal_r:
            if st.button("Full calendar →", key="nav_calendar", type="tertiary"):
                st.switch_page(st.session_state.get("_page_calendar"))

        if not calendar_available:
            st.info("Calendar features require re-authentication. Click Re-authorize in Settings to enable.")
            return

        try:
            events = fetch_today_events(calendar_service, max_results=15, include_past=True)
        except Exception as e:
            _show_calendar_error(e)
            return

        if events:
            now = datetime.now(timezone.utc)
            # Deduplicate
            seen = set()
            unique_events = []
            for event in events:
                is_all_day = 'date' in event.get('start', {})
                key = f"allday:{event.get('summary', '')}" if is_all_day else event.get('id', '')
                if key not in seen:
                    seen.add(key)
                    unique_events.append(event)

            for idx, event in enumerate(unique_events):
                summary = event.get('summary', 'No title')
                time_str = format_event_time(event)
                duration = get_event_duration_minutes(event)
                html_link = event.get('htmlLink', '')

                try:
                    event_start = get_event_start(event)
                    is_past = event_start < now and time_str != "All day"
                except Exception:
                    is_past = False

                opacity = "opacity:0.45;" if is_past else ""
                time_weight = "" if is_past else "font-weight:600;"
                dur_str = f"<span style='font-size:0.8em;opacity:0.5;'>{duration}min</span>" if duration > 0 and time_str != "All day" else ""
                title_html = f"<a href='{html_link}' target='_blank' rel='noopener noreferrer'>{summary}</a>" if html_link else summary

                if is_past:
                    row_l, row_r = st.columns([20, 1], vertical_alignment="center")
                    with row_l:
                        st.markdown(
                            f"<div style='display:flex;align-items:center;gap:0.75rem;padding:0.35rem 0;"
                            f"border-bottom:1px solid rgba(128,128,128,0.1);{opacity}'>"
                            f"<span style='min-width:5rem;font-size:0.85rem;{time_weight}'>{time_str}</span>"
                            f"<span style='flex:1;'>{title_html}</span>"
                            f"<span style='min-width:3rem;text-align:right;'>{dur_str}</span>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )
                    with row_r:
                        if st.button("✨", key=f"ai_summary_home_{idx}", help=f"Get AI summary of {summary}"):
                            _navigate_to_chat_meeting(summary, time_str)
                else:
                    st.markdown(
                        f"<div style='display:flex;align-items:center;gap:0.75rem;padding:0.35rem 0;"
                        f"border-bottom:1px solid rgba(128,128,128,0.1);'>"
                        f"<span style='min-width:5rem;font-size:0.85rem;{time_weight}'>{time_str}</span>"
                        f"<span style='flex:1;'>{title_html}</span>"
                        f"<span style='min-width:3rem;text-align:right;'>{dur_str}</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
        else:
            st.markdown("<div class='empty-state'>No events today</div>", unsafe_allow_html=True)


def _render_task_button(todo, prefix):
    """Render a single task button in the dashboard tile."""
    priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
    color = priority_colors.get(todo['priority'], 'gray')
    source_icon = ":material/smart_toy: " if todo['source'] == 'ai' else ""
    label = f":{color}[**{todo['priority'][0].upper()}**] &nbsp; {source_icon}{todo['title']}"
    if st.button(label, key=f"task_{prefix}_{todo['id']}", use_container_width=True, type="tertiary"):
        st.session_state.selected_task_id = todo['id']
        st.switch_page(st.session_state["_page_tasks"])


def _render_tasks_tile(conn):
    """Render the tasks tile."""
    with st.container(border=True):
        _rt_l, _rt_r = st.columns([3, 2], vertical_alignment="center")
        with _rt_l:
            try:
                pending_count = get_suggestion_count(conn, status='pending')
            except Exception:
                pending_count = 0
            if pending_count > 0:
                st.markdown(
                    f"<strong>Tasks</strong> &nbsp;"
                    f"<span style='background:var(--primary-blue);color:white;padding:2px 8px;"
                    f"border-radius:12px;font-size:var(--text-label);'>{pending_count} new</span>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown("**Tasks**")
        with _rt_r:
            if st.button("View all →", key="nav_tasks", type="tertiary"):
                st.session_state.selected_task_id = None
                st.switch_page(st.session_state["_page_tasks"])

        in_progress_todos = db_list_todos(conn, status="in_progress")[:5]
        pending_todos = db_list_todos(conn, status="pending")[:5]

        if not in_progress_todos and not pending_todos:
            st.markdown("<div class='empty-state'>No tasks yet</div>", unsafe_allow_html=True)
        else:
            if in_progress_todos:
                st.markdown("<div class='section-divider'>In Progress</div>", unsafe_allow_html=True)
                for todo in in_progress_todos:
                    _render_task_button(todo, "ip")

            if pending_todos:
                st.markdown("<div class='section-divider'>Pending</div>", unsafe_allow_html=True)
                for todo in pending_todos:
                    _render_task_button(todo, "pend")

        # New Task button → modal dialog
        _, btn_center, _ = st.columns([1, 2, 1])
        with btn_center:
            if st.button(":material/add: New Task", key="home_open_new_task", use_container_width=True, type="primary"):
                _new_task_dialog()


def _show_calendar_error(e: Exception):
    """Show a user-friendly error for calendar API failures."""
    msg = str(e)
    if "accessNotConfigured" in msg or "has not been used in project" in msg:
        st.warning("Google Calendar API is not enabled. Enable it in the [Google Cloud Console](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com).")
    elif "403" in msg or "forbidden" in msg.lower():
        st.warning("Calendar access denied. Check your Google Cloud project permissions.")
    elif "401" in msg or "invalid_grant" in msg.lower():
        st.warning("Calendar authentication expired. Re-authorize in Settings.")
    else:
        st.warning(f"Could not load calendar events. {type(e).__name__}: {e.args[0] if e.args else e}")


def _navigate_to_chat(question: str):
    """Store question in session state and navigate to chat page as a new conversation."""
    st.session_state.messages = [{"role": "user", "content": question}]
    st.session_state["_pending_query"] = question
    st.session_state["_quick_ask"] = True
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
