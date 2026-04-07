"""Tasks page with enhanced detail view and notes."""
import streamlit as st
from datetime import datetime
import humanize
from local_agent.storage.models import (
    get_todo_counts, list_todos as db_list_todos,
    create_todo as db_create_todo, update_todo_status, delete_todo,
    add_note, list_notes, update_todo, get_todo_by_id, get_source_url,
    clear_event_link
)
from local_agent.calendar.client import fetch_upcoming_events, get_event_by_id, format_event_time

# Compact task list styling: tighter rows, left-aligned priority badges
_TASK_LIST_CSS = """
<style>
/* Tighten spacing between task rows */
div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
    margin-bottom: 0px;
}
div[data-testid="stVerticalBlock"] > div:has(> div > button[kind]) {
    margin-bottom: -8px;
}
/* Detail column visual separator */
div[data-testid="stColumn"]:last-child {
    border-left: 2px solid rgba(128, 128, 128, 0.25);
    padding-left: 1.5rem !important;
}
/* Left-align task buttons and remove border for clean row look */
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid^="stBaseButton"] {
    display: flex !important;
    justify-content: flex-start !important;
    text-align: left !important;
    padding-left: 0.75rem !important;
    border: none !important;
    background: transparent !important;
    border-radius: 0.5rem !important;
}
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid^="stBaseButton"] > div {
    justify-content: flex-start !important;
}
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid^="stBaseButton"]:hover {
    background: rgba(128, 128, 128, 0.15) !important;
}
div[data-testid="stColumn"]:first-child div[role="tabpanel"] button[data-testid="stBaseButton-primary"] {
    background: rgba(128, 128, 128, 0.2) !important;
}
</style>
"""


def tasks_page():
    """Render enhanced tasks page with side-panel layout, filter tabs, detail view, and notes."""
    from local_agent.resources import get_services
    conn = get_services()[0]

    st.markdown(_TASK_LIST_CSS, unsafe_allow_html=True)

    # Initialize session state — default to no selection
    if "selected_task_id" not in st.session_state:
        st.session_state.selected_task_id = None

    # Side-panel layout: list left (40%), detail right (60%)
    list_col, detail_col = st.columns([0.4, 0.6], gap="medium")

    # LEFT COLUMN: Task list with filter tabs
    with list_col:
        st.title("Tasks")

        # Filter tabs
        tab_pending, tab_completed, tab_all = st.tabs(["Pending", "Completed", "All"])

        with tab_pending:
            pending_todos = db_list_todos(conn, status="pending")
            _render_task_list(pending_todos, conn, "pending")

        with tab_completed:
            completed_todos = db_list_todos(conn, status="done")
            _render_task_list(completed_todos, conn, "completed")

        with tab_all:
            all_todos = db_list_todos(conn)
            _render_task_list(all_todos, conn, "all")

        # Quick add at bottom
        st.divider()
        with st.form("add_task_form", clear_on_submit=True, border=False):
            new_task = st.text_input(
                "Title", label_visibility="collapsed",
                placeholder="Task title...",
            )
            new_priority = st.selectbox("Priority", ["high", "medium", "low"], index=1, label_visibility="collapsed")
            new_notes = st.text_area("Notes", label_visibility="collapsed", placeholder="Notes (optional)...", height=68)
            submitted = st.form_submit_button("Add", use_container_width=True)
            if submitted and new_task:
                new_id = db_create_todo(conn, title=new_task, source="user", priority=new_priority)
                if new_notes.strip():
                    add_note(conn, new_id, new_notes.strip(), author="user")
                st.rerun()

    # RIGHT COLUMN: Detail panel
    with detail_col:
        if st.session_state.selected_task_id is None:
            st.info("Select a task to view details")
        else:
            task = get_todo_by_id(conn, st.session_state.selected_task_id)
            if task is None:
                st.session_state.selected_task_id = None
                st.info("Task no longer exists. Please select another task.")
            else:
                _render_detail_panel(conn, task)


def _render_task_list(todos: list[dict], conn, filter_name: str):
    """Render task list for a given filter."""
    if not todos:
        if filter_name == "pending":
            st.info("No pending tasks yet.")
        elif filter_name == "completed":
            st.info("No completed tasks yet.")
        else:
            st.info("No tasks yet.")
        return

    for todo in todos:
        priority_colors = {"high": "red", "medium": "orange", "low": "gray"}
        color = priority_colors.get(todo['priority'], 'gray')
        priority_letter = todo['priority'][0].upper()
        robot_emoji = " :robot_face:" if todo['source'] == 'ai' else ""

        # Colored priority badge + task title (matches dashboard style)
        if todo['status'] == 'done':
            label = f":{color}[**{priority_letter}**] &nbsp; ~~{todo['title']}~~{robot_emoji}"
        else:
            label = f":{color}[**{priority_letter}**] &nbsp; {todo['title']}{robot_emoji}"

        is_selected = st.session_state.selected_task_id == todo['id']
        button_type = "primary" if is_selected else "secondary"

        if st.button(label, key=f"task_{filter_name}_{todo['id']}", use_container_width=True, type=button_type):
            st.session_state.selected_task_id = todo['id']
            st.rerun()


def _render_detail_panel(conn, task: dict):
    """Render detail panel with task info, editable form, and notes."""
    st.subheader("Task Details")

    # Source provenance
    if task['source'] == 'user':
        created_date = datetime.fromtimestamp(task['created_at'])
        st.caption(f":material/person: User-created on {humanize.naturaldate(created_date)}")
    else:  # AI-extracted
        source_url = get_source_url(task)
        if source_url:
            st.markdown(
                f"<a href='{source_url}' target='_blank' rel='noopener noreferrer'>"
                f":robot_face: AI-extracted from source</a>",
                unsafe_allow_html=True
            )
        else:
            st.caption(":robot_face: AI-extracted (source unavailable)")

    # Creation timestamp
    created_dt = datetime.fromtimestamp(task['created_at'])
    st.caption(f"Created: {created_dt.strftime('%Y-%m-%d %H:%M')}")

    st.divider()

    # Editable form
    with st.form("edit_task_form"):
        new_title = st.text_input("Title", value=task['title'])
        priority_options = ["high", "medium", "low"]
        current_idx = priority_options.index(task['priority'])
        new_priority = st.selectbox("Priority", priority_options, index=current_idx)

        if st.form_submit_button("Save Changes", use_container_width=True) and new_title:
            update_todo(conn, task['id'], title=new_title, priority=new_priority)
            st.rerun()

    # Action buttons — styled distinctly
    col_action1, col_action2 = st.columns(2)
    with col_action1:
        if task['status'] == 'pending':
            if st.button(":material/check_circle: Mark Complete", key="complete_btn", use_container_width=True, type="primary"):
                update_todo_status(conn, task['id'], "done")
                st.rerun()
        else:
            if st.button(":material/undo: Reopen", key="reopen_btn", use_container_width=True, type="primary"):
                update_todo_status(conn, task['id'], "pending")
                st.rerun()
    with col_action2:
        # Delete with confirmation via popover
        with st.popover(":material/delete: Delete Task", use_container_width=True):
            st.warning(f"Delete **{task['title']}**? This cannot be undone.")
            if st.button("Yes, delete", key="confirm_delete_btn", type="primary", use_container_width=True):
                delete_todo(conn, task['id'])
                st.session_state.selected_task_id = None
                st.rerun()

    # Notes section
    st.divider()
    st.subheader("Notes")

    notes = list_notes(conn, task['id'])

    if notes:
        for note in notes:
            timestamp = datetime.fromtimestamp(note['created_at'])
            author_label = "You" if note['author'] == 'user' else "Rosie"

            with st.container(border=True):
                st.caption(f"{author_label} - {humanize.naturaltime(timestamp)}")
                st.write(note['content'])
    else:
        st.info("No notes yet. Add one below.")

    # Add note — form with Enter submit, no visible button needed
    with st.form("add_note_form", clear_on_submit=True):
        note_content = st.text_area("Add a note", label_visibility="collapsed", placeholder="Type your note...")
        submitted = st.form_submit_button("Add Note", type="primary")
        if submitted and note_content:
            add_note(conn, task['id'], note_content, author="user")
            st.rerun()

    # --- Linked Event section ---
    st.divider()
    st.subheader("Linked Event")

    calendar_service = st.session_state.get('_calendar_service')
    calendar_available = st.session_state.get('calendar_available', False)

    if not calendar_available:
        st.caption("Calendar not connected. Go to Settings to authorize.")
    elif task.get('event_id'):
        # Show linked event info
        linked_event = None
        try:
            linked_event = get_event_by_id(calendar_service, task['event_id'])
        except Exception:
            pass

        if linked_event:
            event_summary = linked_event.get('summary', 'Unknown event')
            event_time = format_event_time(linked_event)
            event_url = linked_event.get('htmlLink', '')

            if event_url:
                st.markdown(
                    f":material/calendar_month: Linked event: "
                    f"<a href='{event_url}' target='_blank' rel='noopener noreferrer'>"
                    f"{event_summary}</a> -- {event_time}",
                    unsafe_allow_html=True
                )
            else:
                st.write(f":material/calendar_month: Linked event: {event_summary} -- {event_time}")

            # Show attendees if available
            attendees = linked_event.get('attendees', [])
            if attendees:
                attendee_emails = [a.get('email', '') for a in attendees[:5]]
                st.caption(f"Attendees: {', '.join(attendee_emails)}")

            # Unlink button with confirmation popover
            with st.popover("Unlink event", use_container_width=True):
                st.warning("Unlink event from task? This will remove the meeting context but won't delete the task.")
                if st.button("Yes, unlink", key="confirm_unlink_btn", type="primary", use_container_width=True):
                    clear_event_link(conn, task['id'])
                    st.rerun()
        else:
            # Event was deleted or not found
            st.caption(f"Linked event (ID: {task['event_id']}) no longer exists.")
            if st.button("Remove stale link", key="remove_stale_link"):
                clear_event_link(conn, task['id'])
                st.rerun()
    else:
        # No event linked — show linking UI
        if st.button(":material/link: Link to event", key="show_link_dropdown"):
            st.session_state['_show_event_link'] = True

        if st.session_state.get('_show_event_link', False):
            try:
                upcoming = fetch_upcoming_events(calendar_service, days_ahead=7, max_results=20)
                if upcoming:
                    # Build options: "Time - Title (event_id)"
                    event_options = {}
                    for ev in upcoming:
                        time_str = format_event_time(ev)
                        summary = ev.get('summary', 'No title')
                        label = f"{time_str} - {summary}"
                        event_options[label] = ev.get('id')

                    selected_label = st.selectbox(
                        "Select an event",
                        options=list(event_options.keys()),
                        key="event_link_select",
                        label_visibility="collapsed",
                        placeholder="Choose an upcoming event..."
                    )

                    if selected_label and st.button("Link", key="confirm_link_btn", type="primary"):
                        selected_event_id = event_options[selected_label]
                        update_todo(conn, task['id'], event_id=selected_event_id)
                        st.session_state['_show_event_link'] = False
                        st.rerun()
                else:
                    st.caption("No upcoming events in the next 7 days.")
            except Exception as e:
                st.warning(f"Could not load events: {e}")
